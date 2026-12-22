"""2D-Wiedergabe eines Matches auf der Minimap.

Grundlage sind die Match-Daten von Riot: Bei jedem Kill, beim Plant und beim Defuse stehen darin die Positionen aller
lebenden Spieler. Dazwischen sind sie unbekannt; die Oberfläche zeigt das auch so. Liegt ein ausgewertetes Replay vor,
kommen Smokes und Fähigkeiten mit Ort und Dauer dazu, außerdem die Abwurforte: Dort stand der Spieler in dem Moment. Die Laufwege im Replay sind von Riot verschleiert und bleiben es.
"""
from __future__ import annotations

SPIKE_S = 45.0
ROUND_S = 100.0
REVIVE_S = 1.5      # erst so lange nach dem Tod gilt ein Spieler in einer späteren Liste als wiederbelebt


def _pt(t, loc, view=None):
    return [round(t, 2), round(loc["x"]), round(loc["y"]), None if view is None else round(view, 2)]


def _points(where, t, idx):
    for pl in where or []:
        i = idx.get(pl.get("subject"))
        if i is not None and pl.get("location"):
            yield i, _pt(t, pl["location"], pl.get("viewRadians"))


def rounds(md: dict, util: list[dict], weapon, attacker, casts=()) -> list[dict]:
    """util: bewertete Fähigkeiten (utility.evaluate). weapon(kill) -> Name. attacker(n) -> Team im Angriff."""
    subs = [p["subject"] for p in md.get("players", [])]
    team = {p["subject"]: p.get("teamId") for p in md.get("players", [])}
    idx = {s: i for i, s in enumerate(subs)}
    by_round: dict[int, list] = {}
    for u in util:
        by_round.setdefault(u["round"], []).append(u)
    thrown: dict[int, list] = {}
    for c in casts:
        if c["owner"] in idx:
            thrown.setdefault(c["round"], []).append(c)
    out = []
    for i, rnd in enumerate(md.get("roundResults") or []):
        n = rnd.get("roundNum", i)
        kills = sorted((k for ps in rnd.get("playerStats") or [] for k in ps.get("kills") or [] if k.get("victim") in idx),
                       key=lambda k: k.get("roundTime", 0))
        tracks: list[list] = [[] for _ in subs]
        dead: list[list] = [[] for _ in subs]
        evs = []
        for k in kills:
            t = k.get("roundTime", 0) / 1000
            v, kl = idx[k["victim"]], idx.get(k.get("killer"))
            seen = dict(_points(k.get("playerLocations"), t, idx))
            seen.pop(v, None)
            for p, pt in seen.items():
                if dead[p] and dead[p][-1][1] is None:
                    if t - dead[p][-1][0] < REVIVE_S:
                        continue
                    dead[p][-1][1] = round(t, 2)
                tracks[p].append(pt)
            vl = k.get("victimLocation")
            if vl:
                tracks[v].append(_pt(t, vl))
            dead[v].append([round(t, 2), None])
            evs.append({"k": "kill", "t": round(t, 2), "by": kl, "v": v, "w": weapon(k),
                        "from": seen[kl][1:3] if kl in seen else None, "at": [round(vl["x"]), round(vl["y"])] if vl else None})
        code = (rnd.get("roundResultCode") or rnd.get("roundResult") or "").lower()
        plant = defuse = None
        if rnd.get("plantRoundTime") and rnd.get("plantLocation"):
            plant = rnd["plantRoundTime"] / 1000
            for p, pt in _points(rnd.get("plantPlayerLocations"), plant, idx):
                tracks[p].append(pt)
            loc = rnd["plantLocation"]
            evs.append({"k": "plant", "t": round(plant, 2), "by": idx.get(rnd.get("bombPlanter")), "site": rnd.get("plantSite") or "",
                        "at": [round(loc["x"]), round(loc["y"])]})
            if rnd.get("defuseRoundTime") and "defuse" in code:
                defuse = rnd["defuseRoundTime"] / 1000
                for p, pt in _points(rnd.get("defusePlayerLocations"), defuse, idx):
                    tracks[p].append(pt)
                evs.append({"k": "defuse", "t": round(defuse, 2), "by": idx.get(rnd.get("bombDefuser"))})
            elif "deton" in code:
                evs.append({"k": "boom", "t": round(plant + SPIKE_S, 2)})
        for c in thrown.get(n, []):
            p = idx[c["owner"]]
            gone = any(a <= c["rt"] and (b is None or c["rt"] < b) for a, b in dead[p])      # z. B. Fähigkeiten nach dem Tod
            if not gone and not any(abs(q[0] - c["rt"]) < 0.5 for q in tracks[p]):
                tracks[p].append([c["rt"], c["x"], c["y"], None])
        for tr in tracks:
            tr.sort(key=lambda p: p[0])
        evs.sort(key=lambda e: e["t"])
        last = max([e["t"] for e in evs] or [0])
        if not evs or (not plant and "elim" not in code and "surrender" not in code and code):
            last = max(last, ROUND_S)       # Zeit abgelaufen
        items = []
        for u in by_round.get(n, []):
            it = {k: u[k] for k in ("cat", "name", "code", "slot", "x", "y", "x1", "y1", "x2", "y2", "radius") if u.get(k) is not None}
            it.update(t=u["rt"], dur=u["dur"], by=idx.get(u.get("owner")), ally=bool(u.get("ally")))
            items.append(it)
        out.append({"n": n + 1, "winner": rnd.get("winningTeam"), "attack": attacker(n), "end": round(last + 2, 1),
                    "events": evs, "tracks": tracks, "dead": dead, "util": items, "code": code})
    return out
