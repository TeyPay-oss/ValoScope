"""Gegner-Scouting: Auffälligkeiten eines Spielers aus seinen letzten Matches.

Grundlage sind dieselben Ereignisse wie bei der eigenen Todes-Analyse (deaths.extract_events).
Verglichen wird mit allen anderen Spielern aus denselben Matches – also ungefähr auf seinem Rang.
Hinweise erscheinen nur bei deutlichen Abweichungen und genug Daten.
"""
from __future__ import annotations

from collections import Counter
from statistics import median

from .deaths import extract_events
from .i18n import nf, tr

OPERATOR = "a03b24d3-4319-996d-0f8c-94bbfba1dfc7"
SCOUT_QUEUES = {"competitive", "unrated", "premier", "swiftplay"}
CLOSE_M, FAR_M = 10, 20


def _empty():
    return {"rounds": 0, "kills": 0, "deaths": 0, "fk": 0, "fd": 0, "hs": 0, "shots": 0,
            "close_w": 0, "close_l": 0, "far_w": 0, "far_l": 0}


def _dist_key(dist, won):
    if dist < CLOSE_M:
        return "close_w" if won else "close_l"
    if dist >= FAR_M:
        return "far_w" if won else "far_l"
    return None


def _add(acc, ev, rounds):
    acc["rounds"] += rounds
    acc["kills"] += len(ev["kills"])
    acc["deaths"] += len(ev["deaths"])
    acc["fk"] += sum(1 for k in ev["kills"] if k["first"])
    acc["fd"] += sum(1 for d in ev["deaths"] if d["first"])
    acc["hs"] += ev["dealt"]["headshots"]
    acc["shots"] += sum(ev["dealt"].values())
    for won, events in ((True, ev["kills"]), (False, ev["deaths"])):
        for e in events:
            key = _dist_key(e["dist"], won) if e["dist"] is not None else None
            if key:
                acc[key] += 1


def profile(matches: list[dict], puuid: str, map_id: str, agent_id: str, content, lang: str = "de") -> dict:
    """Scouting-Profil eines Spielers aus seinen Matches (Riot-Match-Details)."""
    def T(key, **kw):
        return tr(lang, key, **kw)

    def N(x, dec=0):
        return nf(lang, x, dec)

    me, base = _empty(), _empty()
    times, ops, agents, agent_kd = [], 0, Counter(), {}
    map_events, map_matches = [], 0
    used = 0
    for md in matches:
        players = [p["subject"] for p in md.get("players", [])]
        if puuid not in players:
            continue
        used += 1
        rounds = len(md.get("roundResults") or [])
        mine = next(p for p in md["players"] if p["subject"] == puuid)
        agent = (mine.get("characterId") or "").lower()
        agents[agent] += 1
        for sub in players:
            ev = extract_events(md, sub)
            _add(me if sub == puuid else base, ev, rounds)
            if sub != puuid:
                continue
            a = agent_kd.setdefault(agent, [0, 0])
            a[0] += len(ev["kills"])
            a[1] += len(ev["deaths"])
            ops += sum(1 for k in ev["kills"] if k["dtype"] == "Weapon" and k["item"] == OPERATOR)
            times += [k["time_s"] for k in ev["kills"]] + [d["time_s"] for d in ev["deaths"]]
            if (md.get("matchInfo") or {}).get("mapId", "").lower() == (map_id or "").lower() and map_id:
                map_matches += 1
                for k in ev["kills"]:
                    if k["x"] is not None:
                        map_events.append({"t": "k", "side": k["side"], "x": k["x"], "y": k["y"], "s": k["time_s"]})
                for d in ev["deaths"]:
                    if d["x"] is not None:
                        map_events.append({"t": "d", "side": d["side"], "x": d["x"], "y": d["y"], "s": d["time_s"]})
    if not used or not me["rounds"]:
        return {"n": 0, "tips": []}

    fk, fd = me["fk"] / me["rounds"], me["fd"] / me["rounds"]
    b_fk = base["fk"] / max(1, base["rounds"])   # Schnitt pro Spieler und Runde
    b_fd = base["fd"] / max(1, base["rounds"])
    hs = 100 * me["hs"] / me["shots"] if me["shots"] else None
    b_hs = 100 * base["hs"] / base["shots"] if base["shots"] else None
    kd = me["kills"] / max(1, me["deaths"])
    b_kd = base["kills"] / max(1, base["deaths"])

    tips = []

    def tip(kind, tag, title, text, hint=""):
        tips.append({"kind": kind, "tag": tag, "title": title, "text": text, "hint": hint})

    # Eröffnungsduelle
    if me["fd"] >= 4 and fd >= 1.5 * b_fd:
        tip("weak", T("Stirbt zuerst"), T("Stirbt oft als Erster"),
            T("In {p} % seiner Runden ist er der erste Tote (Schnitt {b} %).", p=N(100 * fd), b=N(100 * b_fd)),
            T("Winkel halten und auf seinen frühen Peek warten."))
    if me["fk"] >= 4 and fk >= 1.5 * b_fk:
        tip("strong", T("Entry"), T("Holt oft den ersten Kill"),
            T("In {p} % seiner Runden macht er den ersten Kill (Schnitt {b} %).", p=N(100 * fk), b=N(100 * b_fk)),
            T("Nicht allein trocken peeken, auf Trades spielen."))
    # Kopftreffer
    if hs is not None and b_hs is not None and me["shots"] >= 150:
        if hs >= b_hs + 8:
            tip("strong", T("HS {p} %", p=N(hs)), T("Sehr hohe Kopftreffer-Quote"),
                T("{p} % seiner Treffer sind Kopftreffer (Schnitt {b} %).", p=N(hs), b=N(b_hs)),
                T("Lange, gerade Duelle meiden; mit Utility oder aus unerwarteten Winkeln kommen."))
        elif hs <= b_hs - 6:
            tip("weak", T("Wenig HS"), T("Trifft selten den Kopf"),
                T("Nur {p} % seiner Treffer sind Kopftreffer (Schnitt {b} %).", p=N(hs), b=N(b_hs)),
                T("Direkte Duelle sind gegen ihn eher fair – Sprays und lange Fights helfen ihm wenig."))
    # Distanz
    cw, cl, fw, fl = me["close_w"], me["close_l"], me["far_w"], me["far_l"]
    if cw + cl >= 8 and fw + fl >= 8:
        wr_c, wr_f = 100 * cw / (cw + cl), 100 * fw / (fw + fl)
        if wr_f - wr_c >= 20:
            tip("weak", T("Schwach nah"), T("Verliert Nahkämpfe"),
                T("Unter {c} m gewinnt er {a} % seiner Duelle, ab {f} m {b} %.", c=CLOSE_M, f=FAR_M,
                  a=N(wr_c), b=N(wr_f)),
                T("Nah ranspielen: enge Ecken, Pushes, Duelle auf kurze Distanz."))
        elif wr_c - wr_f >= 20:
            tip("weak", T("Schwach weit"), T("Verliert auf Distanz"),
                T("Ab {f} m gewinnt er nur {b} % seiner Duelle, unter {c} m {a} %.", c=CLOSE_M, f=FAR_M,
                  a=N(wr_c), b=N(wr_f)),
                T("Auf Distanz halten und lange Sichtlinien spielen."))
    # Operator
    if ops >= 5 and me["kills"] and ops / me["kills"] >= 0.25:
        tip("strong", T("Operator"), T("Spielt viel Operator"),
            T("{p} % seiner Kills macht er mit dem Operator.", p=N(100 * ops / me["kills"])),
            T("Lange Sichtlinien nur mit Smoke oder Flash nehmen, nicht trocken peeken."))
    # Timing
    if len(times) >= 25:
        early = sum(1 for x in times if x < 20) / len(times)
        late = sum(1 for x in times if x >= 60) / len(times)
        if early >= 0.4:
            tip("info", T("Früh aktiv"), T("Sucht früh den Kampf"),
                T("{p} % seiner Kills und Tode fallen in den ersten 20 Sekunden einer Runde.", p=N(100 * early)),
                T("Mit frühem Druck auf deiner Seite rechnen."))
        elif late >= 0.4:
            tip("info", T("Spät / Lurk"), T("Spielt spät"),
                T("{p} % seiner Kills und Tode fallen erst nach 60 Sekunden.", p=N(100 * late)),
                T("Flanken und den Rücken absichern, auch spät in der Runde."))
    # Agent
    agent_id = (agent_id or "").lower()
    if agent_id:
        name = content.agent(agent_id)["name"]
        on = agent_kd.get(agent_id)
        if not agents.get(agent_id) and used >= 4:
            tip("weak", T("Neu auf {a}", a=name), T("Selten auf diesem Agenten"),
                T("{a} hat er in seinen letzten {n} Matches nicht gespielt.", a=name, n=used),
                T("Vermutlich nicht sein sicherster Agent."))
        elif on and agents[agent_id] >= 3:
            kd_a = on[0] / max(1, on[1])
            if kd_a >= kd + 0.3:
                tip("strong", T("Main {a}", a=name), T("Stark auf diesem Agenten"),
                    T("Auf {a} hat er eine K/D von {x}, sonst {y}.", a=name, x=N(kd_a, 2), y=N(kd, 2)))
    # Form
    if me["kills"] + me["deaths"] >= 60:
        if kd >= max(1.3, b_kd + 0.3):
            tip("strong", T("Starke Form"), T("Gute Form"),
                T("K/D {x} in den letzten {n} Matches (Lobby-Schnitt {b}).", x=N(kd, 2), n=used, b=N(b_kd, 2)))
        elif kd <= min(0.75, b_kd - 0.25):
            tip("weak", T("Schwache Form"), T("Schwache Form"),
                T("K/D {x} in den letzten {n} Matches (Lobby-Schnitt {b}).", x=N(kd, 2), n=used, b=N(b_kd, 2)))
    order = {"strong": 0, "weak": 1, "info": 2}
    tips.sort(key=lambda t: order[t["kind"]])
    return {"n": used, "rounds": me["rounds"], "kd": round(kd, 2), "lobby_kd": round(b_kd, 2), "hs": round(hs) if hs is not None else None,
            "fk": round(100 * fk), "fd": round(100 * fd), "tips": tips,
            "map_events": map_events[:400], "map_matches": map_matches,
            "median_t": round(median(times), 1) if times else None}


def team_summary(profiles: list[dict], lang: str = "de", side: str = "enemy") -> list[str]:
    """Kurzfazit über alle gescouteten Spieler einer Seite (Gegner oder eigenes Team)."""
    def T(key, **kw):
        return tr(lang, key, **kw)
    tags = Counter()
    for p in profiles:
        for t in p.get("tips", []):
            tags[t["title"]] += 1
    first_death, entry = tags[T("Stirbt oft als Erster")], tags[T("Holt oft den ersten Kill")]
    op, close, late = tags[T("Spielt viel Operator")], tags[T("Verliert Nahkämpfe")], tags[T("Spielt spät")]
    out = []
    if side == "enemy":
        if first_death >= 2:
            out.append(T("{n} Gegner sterben oft als Erste: früh Winkel halten, sie kommen zu dir.", n=first_death))
        if entry >= 2:
            out.append(T("{n} starke Entry-Spieler: nicht allein peeken, auf Trades spielen.", n=entry))
        if op:
            out.append(T("Operator im Gegnerteam: lange Sichtlinien nur mit Utility nehmen."))
        if close >= 2:
            out.append(T("Mehrere Gegner verlieren Nahkämpfe: enge Ecken und Pushes lohnen sich."))
        if late >= 2:
            out.append(T("Mehrere späte Spieler/Lurker: Flanken absichern."))
    else:
        if first_death >= 2:
            out.append(T("{n} Mitspieler sterben oft als Erste: zusammen spielen und Trades bereithalten.", n=first_death))
        if entry == 1:
            out.append(T("Ein starker Entry-Spieler im Team: direkt hinterher und traden."))
        elif entry:
            out.append(T("{n} starke Entry-Spieler im Team: direkt hinterher und traden.", n=entry))
        if op:
            out.append(T("Operator im eigenen Team: lange Winkel ihm überlassen, du sicherst nah."))
        if close >= 2:
            out.append(T("Mehrere Mitspieler verlieren Nahkämpfe: enge Ecken lieber mit Utility nehmen."))
        if late >= 2:
            out.append(T("Mehrere späte Spieler im Team: einen Lurker einplanen und Infos weitergeben."))
    return out
