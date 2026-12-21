"""Clutches: Runden, in denen ein Spieler als Letzter seines Teams gegen mindestens einen Gegner übrig war.

Gewonnen heißt: Das Team hat die Runde geholt, egal ob durch Kills, Defuse, Explosion oder Zeit.
Gezählt werden die Gegner in dem Moment, in dem der letzte Mitspieler stirbt (1v1 bis 1v5)."""
from __future__ import annotations

from collections import defaultdict

VERSION = 1
RESPAWN = {"deathmatch", "hurm", "ggteam", "onefa", "snowball", "skirmish2v2"}     # Modi ohne "letzter Überlebender"
SPIKE_MS = 45_000


def _round_end(rnd: dict) -> float:
    """Zeitpunkt, ab dem die Runde entschieden war. Kills danach zählen nicht mehr."""
    code = (rnd.get("roundResultCode") or rnd.get("roundResult") or "").lower()
    if "defuse" in code and rnd.get("defuseRoundTime"):
        return rnd["defuseRoundTime"]
    if "deton" in code and rnd.get("plantRoundTime"):
        return rnd["plantRoundTime"] + SPIKE_MS
    return float("inf")


def clutches(md: dict) -> dict[str, list[dict]]:
    """subject -> [{round (ab 1), vs, won, kills}]"""
    queue = ((md.get("matchInfo") or {}).get("queueID") or "").lower()
    team = {p["subject"]: p.get("teamId") for p in md.get("players", []) if not p.get("isObserver")}
    members = defaultdict(set)
    for s, tid in team.items():
        members[tid].add(s)
    out = defaultdict(list)
    if queue in RESPAWN or len(members) != 2:
        return {}
    for i, rnd in enumerate(md.get("roundResults") or []):
        if "surrender" in (rnd.get("roundResult") or "").lower() or not rnd.get("winningTeam"):
            continue
        end = _round_end(rnd)
        kills = sorted((k for ps in rnd.get("playerStats") or [] for k in ps.get("kills") or [] if k.get("victim") in team),
                       key=lambda k: k.get("roundTime", 0))
        alive = {tid: set(m) for tid, m in members.items()}
        died, found = {}, {}
        j = 0
        while j < len(kills):
            now = kills[j].get("roundTime", 0)
            if now >= end:
                break
            # Wiederbelebt (Sage, Clove …): Riot führt in playerLocations alle Lebenden auf
            for loc in kills[j].get("playerLocations") or []:
                s = loc.get("subject")
                if s in died and now - died[s] > 1500:
                    alive[team[s]].add(s)
                    del died[s]
            while j < len(kills) and kills[j].get("roundTime", 0) == now:       # gleichzeitige Tode zusammen
                k = kills[j]
                alive[team[k["victim"]]].discard(k["victim"])
                died[k["victim"]] = now
                s = found.get(k.get("killer"))
                if s and team.get(k["killer"]) != team[k["victim"]]:
                    s["kills"] += 1
                j += 1
            for tid, left in alive.items():
                foes = sum(len(a) for x, a in alive.items() if x != tid)
                if len(left) == 1 and len(members[tid]) > 1 and foes:
                    s = next(iter(left))
                    found.setdefault(s, {"round": rnd.get("roundNum", i) + 1, "vs": foes, "kills": 0,
                                         "won": rnd["winningTeam"] == tid})
        for s, c in found.items():
            out[s].append(c)
    return dict(out)


def summary(rows: list[dict]) -> dict:
    """rows: [{match_id, map, start_ms, list: [...]}], neueste zuerst."""
    by = {n: {"vs": n, "n": 0, "won": 0} for n in range(1, 6)}
    recent = []
    for r in rows:
        for c in r["list"]:
            b = by[min(max(c["vs"], 1), 5)]
            b["n"] += 1
            b["won"] += 1 if c["won"] else 0
        recent += [dict(c, match_id=r["match_id"], map=r["map"], start_ms=r["start_ms"]) for c in reversed(r["list"]) if c["won"]]
    n, won = sum(b["n"] for b in by.values()), sum(b["won"] for b in by.values())
    return {"n": n, "won": won, "rate": round(100 * won / n) if n else None, "by": list(by.values()),
            "matches": len(rows), "recent": recent[:4]}
