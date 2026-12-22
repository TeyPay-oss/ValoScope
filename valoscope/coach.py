"""Agenten-Coach: Was sagen deine Daten auf einem Agenten aus, und was fällt auf?

Vergleichsmaßstab sind keine erfundenen Richtwerte, sondern
  1) andere Spieler, die denselben Agenten in DEINEN Lobbys gespielt haben (≈ dein Rang),
  2) du selbst auf allen anderen Agenten.
Hinweise entstehen nur, wenn die Abweichung deutlich ist und genug Daten da sind.
Alle Texte laufen über i18n.tr(), die Schlüssel sind die deutschen Vorlagen.
"""
from __future__ import annotations

from collections import defaultdict

from .analysis import parse_match
from .sides import overpeek, pushed, rotations
from .deaths import extract_events
from .i18n import nf, role_name, tr

MIN_BENCH_MATCHES = 4

ROLE_FOCUS = {
    "duelist": "Als Duellant ist dein Job, Platz zu schaffen: erste Duelle gewinnen und Lücken für dein Team öffnen.",
    "initiator": "Als Initiator bereitest du Kämpfe vor: Infos sammeln, Gegner flashen oder aufdecken und Kills für dein Team ermöglichen.",
    "controller": "Als Controller steuerst du die Runde mit Smokes: Sicht nehmen, Timings setzen und möglichst lange leben.",
    "sentinel": "Als Wächter sicherst du Bereiche und die Flanke ab: Fallen stellen, Infos geben und nicht früh sterben.",
}


def _empty():
    return defaultdict(float)


def _add(acc, p, md_player, rounds):
    for k in ("kills", "deaths", "assists", "score", "damage", "hs", "bs", "ls", "fk", "fd", "kast", "multi3", "won"):
        acc[k] += p[k]
    acc["rounds"] += rounds
    acc["matches"] += 1
    casts = (md_player.get("stats") or {}).get("abilityCasts") or {}
    acc["util"] += sum(casts.get(k) or 0 for k in ("grenadeCasts", "ability1Casts", "ability2Casts"))
    acc["ult"] += casts.get("ultimateCasts") or 0
    acc["has_casts"] += 1 if casts else 0


def metrics(a) -> dict:
    r = max(a["rounds"], 1)
    shots = a["hs"] + a["bs"] + a["ls"]
    duels = a["fk"] + a["fd"]
    return {
        "matches": int(a["matches"]), "rounds": int(a["rounds"]),
        "wr": round(100 * a["won"] / a["matches"]) if a["matches"] else None,
        "acs": round(a["score"] / r), "adr": round(a["damage"] / r, 1),
        "kd": round(a["kills"] / a["deaths"], 2) if a["deaths"] else float(a["kills"]),
        "kpr": round(a["kills"] / r, 2), "dpr": round(a["deaths"] / r, 2), "apr": round(a["assists"] / r, 2),
        "hs_pct": round(100 * a["hs"] / shots, 1) if shots else None,
        "kast_pct": round(100 * a["kast"] / r),
        "fk_pr": round(a["fk"] / r, 3), "fd_pr": round(a["fd"] / r, 3),
        "entry_pct": round(100 * a["fk"] / duels) if duels else None,
        "util_pr": round(a["util"] / r, 2) if a["has_casts"] else None,
        "ult_pm": round(a["ult"] / a["matches"], 1) if a["has_casts"] else None,
    }


# (Schlüssel, Name, Nachkommastellen, Einheit, höher ist besser?, Schwelle relativ/absolut)
COMPARE = [
    ("acs", "ACS", 0, "", True, ("rel", 0.12)),
    ("kd", "K/D", 2, "", True, ("rel", 0.15)),
    ("adr", "ADR", 0, "", True, ("rel", 0.12)),
    ("hs_pct", "Headshot-Quote", 1, " %", True, ("abs", 3.0)),
    ("kast_pct", "KAST", 0, " %", True, ("abs", 5.0)),
    ("apr", "Assists pro Runde", 2, "", True, ("rel", 0.2)),
    ("fk_pr", "First Kills pro Runde", 2, "", True, ("rel", 0.25)),
    ("fd_pr", "First Deaths pro Runde", 2, "", False, ("rel", 0.25)),
    ("util_pr", "Fähigkeiten pro Runde", 2, "", True, ("rel", 0.2)),
    ("ult_pm", "Ultimates pro Match", 1, "", True, ("rel", 0.25)),
]


def _diff(me, ref, mode):
    if me is None or ref is None:
        return None
    if mode[0] == "abs":
        return (me - ref) / mode[1]
    return ((me - ref) / abs(ref)) / mode[1] if ref else None


def build(raws: list, me: str, agent_id: str, content, lang: str = "de", lead=None) -> dict:
    T = lambda key, **kw: tr(lang, key, **kw)  # noqa: E731
    N = lambda x, d=0: nf(lang, x, d)          # noqa: E731
    agent_id = agent_id.lower()
    mine, bench, other_agents = _empty(), _empty(), _empty()
    my_matches = []
    per_map = defaultdict(_empty)
    events = {"deaths": [], "kills": []}
    rots = []
    played = defaultdict(int)
    for md in raws:
        parsed = parse_match(md)
        mdp = {p["subject"]: p for p in md.get("players", [])}
        m = parsed["match"]
        for p in parsed["players"]:
            rounds = p["rounds"] or m["rounds"]
            if p["puuid"] == me:
                played[p["agent"]] += 1
                if p["agent"] == agent_id:
                    _add(mine, p, mdp.get(p["puuid"], {}), rounds)
                    _add(per_map[m["map_id"]], p, mdp.get(p["puuid"], {}), rounds)
                    my_matches.append((m["start_ms"], p, rounds))
                    ev = extract_events(md, me, lead)
                    events["deaths"] += ev["deaths"]
                    events["kills"] += ev["kills"]
                    rots += rotations(md, me, content.map(m["map_id"]).get("sites"), lead)
                else:
                    _add(other_agents, p, mdp.get(p["puuid"], {}), rounds)
            elif p["agent"] == agent_id:
                _add(bench, p, mdp.get(p["puuid"], {}), rounds)

    agent = content.agent(agent_id)
    role = agent.get("role", "")
    agents_played = sorted(({"id": a, "agent": content.agent(a), "n": n} for a, n in played.items()),
                           key=lambda x: -x["n"])
    if not mine["matches"]:
        return {"empty": True, "agents": agents_played}

    m_me, m_bench, m_other = metrics(mine), metrics(bench), metrics(other_agents)
    use_bench = bench["matches"] >= MIN_BENCH_MATCHES
    ref, ref_label = (m_bench, T("andere {agent}-Spieler in deinen Lobbys", agent=agent["name"])) if use_bench \
        else (m_other, T("du auf anderen Agenten"))
    if not use_bench and not other_agents["matches"]:
        ref = None

    insights = []

    def add(kind, title, text, key=None, weight=1.0, side=""):
        insights.append({"kind": kind, "title": title, "text": text, "key": key, "weight": weight, "side": side})

    def where(items):
        """Die letzten Fälle zum Nachschauen (raws sind neu → alt sortiert). [[match:runde|Text]] macht die Oberfläche zum Knopf."""
        return " " + T("Zum Nachschauen: {list}.", list=", ".join(
            f"[[{i['match_id']}:{i['round']}|" + T("{map} Runde {r}", map=content.map(i["map_id"])["name"], r=i["round"]) + "]]" for i in items[:3]))

    side_deaths = {s: [d for d in events["deaths"] if d["side"] == s] for s in ("attack", "defense")}

    def by_side(pred):
        """Anteil je Seite; betont die Seite, auf der es deutlich häufiger passiert (je mindestens 8 Tode)."""
        r = {s: sum(1 for d in ds if pred(d)) / len(ds) if len(ds) >= 8 else None for s, ds in side_deaths.items()}
        a, d = r["attack"], r["defense"]
        if a is None or d is None or max(a, d) < 0.08 or abs(a - d) < 0.1 or max(a, d) < 1.4 * min(a, d):
            return "", ""
        side = "attack" if a > d else "defense"
        text = T("Vor allem im Angriff: {a} % gegenüber {b} % in der Verteidigung.", a=N(a * 100), b=N(d * 100)) if side == "attack" \
            else T("Vor allem in der Verteidigung: {a} % gegenüber {b} % im Angriff.", a=N(d * 100), b=N(a * 100))
        return side, " " + text

    # ---------------------------------------------------------- 1) Kennzahlen-Vergleich
    comparison = []
    for key, name, dec, unit, higher, mode in COMPARE:
        a, b = m_me.get(key), (ref or {}).get(key)
        d = _diff(a, b, mode)
        if d is not None and not higher:
            d = -d
        comparison.append({"key": key, "name": T(name), "me": a, "ref": b, "score": d, "higher_better": higher,
                           "dec": dec, "unit": unit, "other": m_other.get(key) if use_bench else None})

    # ---------------------------------------------------------- 2) Rollenspezifisch
    fk, fd = mine["fk"], mine["fd"]
    if role == "duelist":
        if fk + fd >= 6:
            if fd > fk * 1.15:
                add("weak", T("Deine Eröffnungsduelle gehen eher verloren"),
                    T("Du hattest {fk} First Kills, bist aber {fd}× als Erster gestorben. Als Duellant ist das der wichtigste Hebel. "
                      "Geh mit deiner Movement-Fähigkeit oder einer Flash rein statt trocken zu peeken, und sorg dafür, dass ein "
                      "Mitspieler nah genug zum Traden ist.", fk=int(fk), fd=int(fd)), "fd_pr", 2.0)
            elif fk > fd * 1.3:
                add("strong", T("Du gewinnst deine Eröffnungsduelle"),
                    T("{fk} First Kills stehen {fd} First Deaths gegenüber. Das ist genau, was ein Duellant liefern soll. "
                      "Du kannst diese Stärke nutzen, indem du öfter den ersten Kontakt suchst.", fk=int(fk), fd=int(fd)), "fk_pr", 1.6)
    elif role in ("sentinel", "controller"):
        if ref and m_me["fd_pr"] > ref["fd_pr"] * 1.25 and mine["fd"] >= 3:
            tip = T("Als Controller fehlen deinem Team dann die Smokes für den Rest der Runde. Spiel aus sicheren Positionen und lass die Duellanten zuerst rein.") \
                if role == "controller" else \
                T("Als Wächter bist du am wertvollsten, solange du lebst und deine Fallen Infos liefern. Vermeide frühe aggressive Peeks.")
            add("weak", T("Du stirbst oft als Erster der Runde"),
                T("Mit {me} First Deaths pro Runde liegst du über dem Vergleich ({ref}).", me=N(m_me["fd_pr"], 2), ref=N(ref["fd_pr"], 2))
                + " " + tip, "fd_pr", 1.8)
    elif role == "initiator":
        if ref and m_me["apr"] < ref["apr"] * 0.8:
            add("weak", T("Wenig Assists für einen Initiator"),
                T("Du kommst auf {me} Assists pro Runde, der Vergleich auf {ref}. Initiatoren sollen Kills vorbereiten. "
                  "Setz Flashes und Aufklärung kurz bevor dein Team peekt, nicht danach.", me=N(m_me["apr"], 2), ref=N(ref["apr"], 2)),
                "apr", 1.6)
        elif ref and m_me["apr"] > ref["apr"] * 1.2:
            add("strong", T("Du bereitest viele Kills vor"),
                T("{me} Assists pro Runde, mehr als der Vergleich ({ref}). Deine Utility kommt beim Team an.",
                  me=N(m_me["apr"], 2), ref=N(ref["apr"], 2)), "apr", 1.3)

    # Erste Tode nach Seite: an den Hinweis hängen, der schon da ist
    fd_side, fd_text = by_side(lambda d: d["first"])
    for i in insights:
        if i["key"] == "fd_pr" and i["kind"] == "weak" and fd_text:
            i["side"], i["text"] = fd_side, i["text"] + fd_text + " " + (
                T("In der Verteidigung musst du den ersten Kampf nicht suchen: Lass den Gegner zu dir kommen.") if fd_side == "defense"
                else T("Im Angriff erst nach einer Flash oder Aufklärung hineingehen, mit einem Mitspieler direkt dahinter."))

    # ---------------------------------------------------------- 2b) Vorstöße als Verteidiger, Peeks nach dem Plant
    push_d = [d for d in side_deaths["defense"] if pushed(d)]
    push_k = [k for k in events["kills"] if pushed(k)]
    nd = len(side_deaths["defense"])
    if nd >= 6 and len(push_d) >= 3 and len(push_d) / nd >= 0.15 and len(push_k) < len(push_d):
        ahead = sum(1 for d in push_d if d["own"] >= d["foe"])
        text = T("{n} deiner {d} Tode in der Verteidigung passierten vor dem Plant in der Hälfte der Angreifer, bei {k} Kills dort. "
                 "Der Angreifer muss zu dir kommen, die Zeit läuft für dich. Halte den Spot und stoß nur mit Flash, Info oder "
                 "Mitspieler vor.", n=len(push_d), d=nd, k=len(push_k))
        if ahead / len(push_d) >= 0.6:
            text += " " + T("{n}× wart ihr dabei nicht einmal in Unterzahl.", n=ahead)
        add("weak", T("Unnötige Vorstöße als Verteidiger"), text + where(push_d), None, 1.9, "defense")
    elif len(push_k) >= 5 and len(push_k) >= 1.5 * max(len(push_d), 1):
        add("strong", T("Deine Vorstöße als Verteidiger lohnen sich"),
            T("{k} Kills in der Hälfte der Angreifer stehen {n} Tode gegenüber. Wechsle die Stellen, damit es unberechenbar bleibt.",
              k=len(push_k), n=len(push_d)), None, 1.1, "defense")
    over = [d for d in side_deaths["attack"] if overpeek(d)]
    na = len(side_deaths["attack"])
    if na >= 6 and len(over) >= 3 and len(over) / na >= 0.15:
        add("weak", T("Nach dem Plant zu viel riskiert"),
            T("{n} deiner {d} Tode im Angriff passierten nach dem Plant, ohne Unterzahl und ohne Trade. Nach dem Plant läuft die Zeit "
              "für euch: Bleib in Deckung, halte den Spike im Blick und zwing den Gegner zum Peek.", n=len(over), d=na) + where(over),
            None, 1.5, "attack")

    # ---------------------------------------------------------- 2c) Overrotating
    left = [r for r in rots if r["left"]]
    if len(rots) >= 5 and len(left) >= 3 and len(left) / len(rots) >= 0.25:
        text = T("In {n} von {d} Verteidigungsrunden, in denen du zuerst am später gepflanzten Spot standest, warst du beim Plant "
                 "schon weg. {e}× war der Spot dann leer, gewonnen habt ihr {w} dieser Runden. Rotier erst, wenn der Spike "
                 "gesehen oder klar angesagt wurde. Ein paar Schüsse oder Fähigkeiten am anderen Spot können ein Fake sein.",
                 n=len(left), d=len(rots), e=sum(1 for r in left if r["empty"]), w=sum(1 for r in left if r["won"]))
        if role == "sentinel":
            text += " " + T("Als Wächter bist du meist der Letzte, der geht.")
        add("weak", T("Du rotierst zu früh"), text + where(left), None, 1.7, "defense")
    elif len(rots) >= 8 and len(left) / len(rots) <= 0.1:
        add("strong", T("Du hältst deinen Spot"),
            T("In {n} von {d} Runden warst du beim Plant noch an dem Spot, an dem du angefangen hast.", n=len(rots) - len(left), d=len(rots)),
            None, 0.7, "defense")

    # ---------------------------------------------------------- 3) Utility
    if ref and m_me.get("util_pr") is not None and ref.get("util_pr"):
        if m_me["util_pr"] < ref["util_pr"] * 0.8:
            add("weak", T("Du nutzt deine Fähigkeiten seltener"),
                T("{me} Fähigkeiten pro Runde gegenüber {ref}. Ungenutzte Utility ist verschenkter Vorteil. "
                  "Kauf sie jede Runde voll und überleg dir vor dem Peek, welche du einsetzt.",
                  me=N(m_me["util_pr"], 2), ref=N(ref["util_pr"], 2)), "util_pr", 1.4)
        elif m_me["util_pr"] > ref["util_pr"] * 1.2:
            add("strong", T("Du setzt viel Utility ein"),
                T("{me} Fähigkeiten pro Runde, mehr als der Vergleich ({ref}).", me=N(m_me["util_pr"], 2), ref=N(ref["util_pr"], 2)),
                "util_pr", 0.8)

    # ---------------------------------------------------------- 4) Aiming
    if ref and m_me["hs_pct"] is not None and ref.get("hs_pct") is not None:
        d = m_me["hs_pct"] - ref["hs_pct"]
        if d <= -3:
            add("weak", T("Niedrigere Headshot-Quote"),
                T("{me} % deiner Treffer gehen an den Kopf, im Vergleich {ref} %. "
                  "Achte auf Fadenkreuz-Höhe beim Laufen und darauf, nicht beim Schießen zu laufen.",
                  me=N(m_me["hs_pct"], 1), ref=N(ref["hs_pct"], 1)), "hs_pct", 1.2)
        elif d >= 3:
            add("strong", T("Starkes Aim"),
                T("Deine Headshot-Quote ({me} %) liegt über dem Vergleich ({ref} %).", me=N(m_me["hs_pct"], 1), ref=N(ref["hs_pct"], 1)),
                "hs_pct", 1.0)

    # ---------------------------------------------------------- 5) Tode
    deaths = events["deaths"]
    if len(deaths) >= 8:
        traded = sum(1 for d in deaths if d.get("traded")) / len(deaths)
        early = sum(1 for d in deaths if d["time_s"] < 20) / len(deaths)
        long_range = [d for d in deaths if d["dist"] is not None and d["dist"] > 25 and d["dtype"] == "Weapon"]
        ops = [d for d in deaths if d["dtype"] == "Weapon" and content.weapons.get(d["item"], "").lower() == "operator"]
        t_side, t_text = by_side(lambda d: not d.get("traded"))
        e_side, e_text = by_side(lambda d: d["time_s"] < 20)
        l_side, l_text = by_side(lambda d: d["dist"] is not None and d["dist"] > 25 and d["dtype"] == "Weapon")
        o_side, o_text = by_side(lambda d: d["dtype"] == "Weapon" and content.weapons.get(d["item"], "").lower() == "operator")
        early_def = side_deaths["defense"] and sum(1 for d in side_deaths["defense"] if d["time_s"] < 20) / len(side_deaths["defense"])
        if traded < 0.15:
            add("weak", T("Deine Tode werden selten getradet"),
                T("Nur {p} % deiner Tode rächt ein Mitspieler innerhalb von 5 Sekunden. Du stehst oft allein. "
                  "Spiel näher an deinem Team oder sag deine Position an, bevor du peekst.", p=N(traded * 100)) + t_text, None, 1.2, t_side)
        if early > 0.35 or len(side_deaths["defense"]) >= 8 and early_def > 0.35:
            if early <= 0.35:
                early, e_side = early_def, "defense"
                e_text = ""
            tip = T("In der Verteidigung kommt der Gegner zu dir. Frühe Tode dort sind meist vermeidbar.") if e_side == "defense" else T("Für einen Duellanten ist das teilweise normal, aber nur mit Utility davor.") if role == "duelist" \
                else T("Das kostet dein Team früh einen Spieler. Prüf, ob du zu früh in offene Winkel läufst.")
            add("weak", T("Viele frühe Tode"),
                (T("{p} % deiner Tode in der Verteidigung passieren in den ersten 20 Sekunden der Runde.", p=N(early * 100))
                 if e_side == "defense" and not e_text else
                 T("{p} % deiner Tode passieren in den ersten 20 Sekunden der Runde.", p=N(early * 100))) + e_text + " " + tip,
                None, 1.1 if role != "duelist" or e_side == "defense" else 0.6, e_side)
        if len(long_range) / len(deaths) > 0.3:
            add("info", T("Du verlierst viele Duelle auf Distanz"),
                T("{p} % deiner Waffen-Tode passieren über 25 m. Lange Winkel lieber mit Utility nehmen oder "
                  "Engagements auf kürzere Distanz erzwingen.", p=N(len(long_range) / len(deaths) * 100)) + l_text, None, 0.9, l_side)
        if len(ops) / len(deaths) > 0.15:
            add("info", T("Der Operator erwischt dich oft"),
                T("{n} deiner {total} Tode kamen vom Operator. Peek bekannte Op-Winkel nicht trocken, sondern mit Smoke, "
                  "Flash oder Jiggle-Peek.", n=len(ops), total=len(deaths)) + o_text, None, 0.9, o_side)

    # ---------------------------------------------------------- 6) Angriff / Verteidigung
    att = [e for e in events["kills"] if e["side"] == "attack"], [e for e in deaths if e["side"] == "attack"]
    dfn = [e for e in events["kills"] if e["side"] == "defense"], [e for e in deaths if e["side"] == "defense"]
    if len(att[1]) >= 5 and len(dfn[1]) >= 5:
        kd_a, kd_d = len(att[0]) / len(att[1]), len(dfn[0]) / len(dfn[1])
        if abs(kd_a - kd_d) >= 0.35:
            better_attack = kd_a > kd_d
            add("info", T("Deutlich stärker im Angriff") if better_attack else T("Deutlich stärker in der Verteidigung"),
                T("K/D im Angriff {a}, in der Verteidigung {d}.", a=N(kd_a, 2), d=N(kd_d, 2)) + " "
                + (T("Schau dir deine Verteidigungsrunden im Bereich „Tode“ an. Oft sind es dieselben Positionen, an denen es schiefgeht.")
                   if better_attack else
                   T("Schau dir deine Angriffsrunden im Bereich „Tode“ an. Oft sind es dieselben Positionen, an denen es schiefgeht.")),
                None, 0.9)

    # ---------------------------------------------------------- 7) Maps
    maps = []
    for mid, acc in per_map.items():
        maps.append({"name": content.map(mid)["name"], **metrics(acc)})
    maps.sort(key=lambda x: -x["matches"])
    good = [x for x in maps if x["matches"] >= 2]
    if len(good) >= 2:
        best = max(good, key=lambda x: (x["wr"], x["acs"]))
        worst = min(good, key=lambda x: (x["wr"], x["acs"]))
        if best["wr"] - worst["wr"] >= 25:
            add("info", T("{agent} läuft auf {best} viel besser als auf {worst}", agent=agent["name"], best=best["name"], worst=worst["name"]),
                T("{bwr} % Siege auf {best} ({bn} Spiele), {wwr} % auf {worst} ({wn} Spiele). Eventuell passt auf {worst} ein anderer Agent besser.",
                  bwr=best["wr"], best=best["name"], bn=best["matches"], wwr=worst["wr"], worst=worst["name"], wn=worst["matches"]),
                None, 0.8)

    # ---------------------------------------------------------- 8) Trend
    my_matches.sort(key=lambda x: x[0])
    trend = [{"start_ms": t, "acs": round(p["score"] / max(r, 1)), "won": bool(p["won"]),
              "kd": round(p["kills"] / p["deaths"], 2) if p["deaths"] else float(p["kills"])} for t, p, r in my_matches]
    if len(trend) >= 8:
        half = len(trend) // 2
        old = sum(x["acs"] for x in trend[:half]) / half
        new = sum(x["acs"] for x in trend[half:]) / (len(trend) - half)
        if new > old * 1.1:
            add("strong", T("Du wirst besser auf diesem Agenten"),
                T("Dein ACS ist von Ø {old} in den älteren auf Ø {new} in den neueren Matches gestiegen.", old=N(old), new=N(new)), "acs", 1.0)
        elif new < old * 0.9:
            add("weak", T("Deine Form auf diesem Agenten sinkt"),
                T("Ø {old} ACS in den älteren, Ø {new} in den neueren Matches. Vielleicht hilft eine kurze Pause vom Agenten "
                  "oder ein Blick auf die letzten Runden im Bereich „Tode“.", old=N(old), new=N(new)), "acs", 1.0)

    # ---------------------------------------------------------- 9) allgemeine Stärken/Schwächen
    covered = {i["key"] for i in insights if i["key"]}
    for c in comparison:
        if c["key"] in covered or c["score"] is None or c["key"] in ("fk_pr", "fd_pr", "apr", "util_pr", "ult_pm"):
            continue
        vals = dict(me=N(c["me"], c["dec"]) + c["unit"], ref=N(c["ref"], c["dec"]) + c["unit"])
        if c["score"] >= 1:
            add("strong", T("{name} über dem Vergleich", name=c["name"]), T("Du: {me}, Vergleich: {ref}.", **vals),
                c["key"], 0.6 + min(c["score"], 3) * 0.1)
        elif c["score"] <= -1:
            add("weak", T("{name} unter dem Vergleich", name=c["name"]), T("Du: {me}, Vergleich: {ref}.", **vals),
                c["key"], 0.6 + min(-c["score"], 3) * 0.1)

    insights.sort(key=lambda i: -i["weight"])
    note = None
    if mine["matches"] < 5:
        note = T("Erst {n} Matches auf {agent}. Die Hinweise sind noch wenig belastbar.", n=int(mine["matches"]), agent=agent["name"])
    elif not use_bench:
        note = T("Zu wenige andere {agent}-Spieler in deinen Lobbys ({n}). Verglichen wird deshalb mit dir auf anderen Agenten.",
                 agent=agent["name"], n=int(bench["matches"]))

    return {
        "empty": False, "agent": agent, "agent_id": agent_id, "role": role, "role_name": role_name(lang, role),
        "role_focus": T(ROLE_FOCUS[role]) if role in ROLE_FOCUS else "", "agents": agents_played,
        "me": m_me, "ref": ref, "ref_label": ref_label, "use_bench": use_bench, "bench_matches": int(bench["matches"]),
        "other": m_other, "comparison": comparison,
        "strengths": [i for i in insights if i["kind"] == "strong"][:4],
        "weaknesses": [i for i in insights if i["kind"] == "weak"][:5],
        "notes": [i for i in insights if i["kind"] == "info"][:4],
        "maps": maps, "trend": trend, "note": note,
    }
