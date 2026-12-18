"""Wertet Match-Details aus: mehr als VRY zeigt (ADR, ACS, KAST, First Kills, Multi-Kills …)."""
from __future__ import annotations

from collections import defaultdict

TRADE_WINDOW_MS = 5000


def parse_match(md: dict) -> dict:
    """Gibt {'match': {...}, 'players': [{...}, ...]} zurück."""
    info = md.get("matchInfo", {})
    players = [p for p in md.get("players", []) if not p.get("isObserver")]
    teams = {t["teamId"]: t for t in md.get("teams", []) or []}
    rounds = md.get("roundResults", []) or []
    n_rounds = len(rounds) or max((p.get("stats", {}).get("roundsPlayed", 0) for p in players), default=0)
    team_of = {p["subject"]: p.get("teamId") for p in players}

    acc = defaultdict(lambda: defaultdict(int))
    for rnd in rounds:
        kills = []
        for ps in rnd.get("playerStats", []) or []:
            sub = ps["subject"]
            for d in ps.get("damage", []) or []:
                if d.get("receiver") == sub:
                    continue
                acc[sub]["damage"] += d.get("damage", 0)
                acc[sub]["hs"] += d.get("headshots", 0)
                acc[sub]["bs"] += d.get("bodyshots", 0)
                acc[sub]["ls"] += d.get("legshots", 0)
            kills.extend(ps.get("kills", []) or [])
        kills.sort(key=lambda k: k.get("roundTime", k.get("timeSinceRoundStartMillis", 0)))
        # Multi-Kills
        per_killer = defaultdict(int)
        for k in kills:
            if team_of.get(k.get("killer")) != team_of.get(k.get("victim")):
                per_killer[k.get("killer")] += 1
        for sub, n in per_killer.items():
            if n >= 3:
                acc[sub]["multi3"] += 1
            if n >= 5:
                acc[sub]["aces"] += 1
        # First Kill / First Death
        if kills:
            acc[kills[0].get("killer")]["fk"] += 1
            acc[kills[0].get("victim")]["fd"] += 1
        # KAST
        dead_at = {k["victim"]: k.get("roundTime", 0) for k in kills}
        killed_by = {k["victim"]: k.get("killer") for k in kills}
        killers = {k.get("killer") for k in kills}
        assisters = {a for k in kills for a in (k.get("assistants") or [])}
        for sub in team_of:
            if sub in killers or sub in assisters or sub not in dead_at:
                acc[sub]["kast"] += 1
                continue
            # getradet: eigener Mörder stirbt kurz danach
            killer = killed_by.get(sub)
            if killer in dead_at and 0 <= dead_at[killer] - dead_at[sub] <= TRADE_WINDOW_MS:
                acc[sub]["kast"] += 1
        if rnd.get("bombPlanter"):
            acc[rnd["bombPlanter"]]["plants"] += 1
        if rnd.get("bombDefuser"):
            acc[rnd["bombDefuser"]]["defuses"] += 1

    out_players = []
    for p in players:
        sub = p["subject"]
        st = p.get("stats") or {}
        a = acc[sub]
        team = teams.get(p.get("teamId"), {})
        out_players.append({
            "puuid": sub,
            "name": f"{p.get('gameName', '')}#{p.get('tagLine', '')}" if p.get("gameName") else "",
            "team": p.get("teamId"),
            "party": p.get("partyId", ""),
            "agent": (p.get("characterId") or "").lower(),
            "tier": p.get("competitiveTier", 0),
            "kills": st.get("kills", 0),
            "deaths": st.get("deaths", 0),
            "assists": st.get("assists", 0),
            "score": st.get("score", 0),
            "rounds": st.get("roundsPlayed") or n_rounds,
            "damage": a["damage"],
            "hs": a["hs"], "bs": a["bs"], "ls": a["ls"],
            "fk": a["fk"], "fd": a["fd"], "kast": a["kast"],
            "multi3": a["multi3"], "aces": a["aces"],
            "plants": a["plants"], "defuses": a["defuses"],
            "won": 1 if team.get("won") else 0,
        })

    team_scores = {tid: t.get("roundsWon", 0) for tid, t in teams.items()}
    return {
        "match": {
            "match_id": info.get("matchId"),
            "map_id": info.get("mapId", ""),
            "queue": info.get("queueID") or info.get("queueId") or "",
            "start_ms": info.get("gameStartMillis", 0),
            "length_ms": info.get("gameLengthMillis", 0),
            "season": info.get("seasonId", ""),
            "ranked": 1 if info.get("isRanked") else 0,
            "rounds": n_rounds,
            "score_red": team_scores.get("Red", 0),
            "score_blue": team_scores.get("Blue", 0),
            "completed": 1 if info.get("isCompleted", True) else 0,
        },
        "players": out_players,
    }


def derived(row: dict) -> dict:
    """Kennzahlen aus einer (aggregierten) Spielerzeile."""
    rounds = max(row.get("rounds", 0), 1)
    shots = row.get("hs", 0) + row.get("bs", 0) + row.get("ls", 0)
    deaths = row.get("deaths", 0)
    return {
        "kd": round(row.get("kills", 0) / deaths, 2) if deaths else float(row.get("kills", 0)),
        "hs_pct": round(100 * row.get("hs", 0) / shots, 1) if shots else None,
        "adr": round(row.get("damage", 0) / rounds, 1),
        "acs": round(row.get("score", 0) / rounds),
        "kast_pct": round(100 * row.get("kast", 0) / rounds) if row.get("kast") is not None else None,
    }
