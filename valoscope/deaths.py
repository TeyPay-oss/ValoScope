"""Todes-Analyse: Wie, womit, wann und wo du stirbst (und zum Vergleich: wie du tötest)."""
from __future__ import annotations

import math
from collections import Counter, defaultdict

from .i18n import tr
from .sides import pushed

TRADE_WINDOW_MS = 5000
ABILITY_SLOTS = {"ability1": "Q", "ability2": "E", "grenadeability": "C", "ultimate": "Ulti", "passive": "Passiv"}
# Grenzen + Beschriftung (übersetzt über tr)
DIST_BUCKETS = [(0, 5, "unter 5 m"), (5, 10, "5–10 m"), (10, 15, "10–15 m"), (15, 20, "15–20 m"),
                (20, 30, "20–30 m"), (30, 9999, "über 30 m")]
TIME_BUCKETS = [(0, 15, "0–15 s"), (15, 30, "15–30 s"), (30, 45, "30–45 s"), (45, 60, "45–60 s"),
                (60, 90, "60–90 s"), (90, 9999, "nach 90 s")]


def attacking_team(round_num: int) -> str:
    """Rot greift in der ersten Halbzeit an, danach Wechsel; in der Verlängerung jede Runde."""
    if round_num < 12:
        return "Red"
    if round_num < 24:
        return "Blue"
    return "Red" if (round_num - 24) % 2 == 0 else "Blue"


def _bucket(value, buckets):
    for lo, hi, label in buckets:
        if lo <= value < hi:
            return label
    return buckets[-1][2]


def _loc(kill: dict, subject: str):
    for pl in kill.get("playerLocations") or []:
        if pl.get("subject") == subject:
            return pl.get("location")
    return None


def extract_events(md: dict, me: str, lead=None, only: str = "") -> dict:
    """Alle eigenen Tode und Kills eines Matches als Ereignisliste.

    lead(map, x, y): Map-Hälfte (siehe sides.py). only: "attack" oder "defense" nimmt nur diese Runden."""
    players = {p["subject"]: p for p in md.get("players", [])}
    if me not in players:
        return {"deaths": [], "kills": [], "recv": Counter(), "dealt": Counter()}
    my_team = players[me].get("teamId")
    map_id = (md.get("matchInfo") or {}).get("mapId", "")
    match_id = (md.get("matchInfo") or {}).get("matchId", "")
    deaths, kills = [], []
    recv, dealt = Counter(), Counter()
    for i, rnd in enumerate(md.get("roundResults") or []):
        n = rnd.get("roundNum", i)
        side = "attack" if attacking_team(n) == my_team else "defense"
        if only and side != only:
            continue
        plant = rnd.get("plantRoundTime") or None
        dmg = defaultdict(lambda: Counter())  # (angreifer, opfer) -> Treffer
        all_kills = []
        for ps in rnd.get("playerStats") or []:
            for d in ps.get("damage") or []:
                key = (ps["subject"], d.get("receiver"))
                for k in ("headshots", "bodyshots", "legshots", "damage"):
                    dmg[key][k] += d.get(k, 0)
                if d.get("receiver") == me and players.get(ps["subject"], {}).get("teamId") != my_team:
                    for k in ("headshots", "bodyshots", "legshots"):
                        recv[k] += d.get(k, 0)
                if ps["subject"] == me and players.get(d.get("receiver"), {}).get("teamId") != my_team:
                    for k in ("headshots", "bodyshots", "legshots"):
                        dealt[k] += d.get(k, 0)
            all_kills.extend(ps.get("kills") or [])
        all_kills.sort(key=lambda k: k.get("roundTime", 0))
        died_at = {k.get("victim"): k.get("roundTime", 0) for k in all_kills}
        alive = Counter(p.get("teamId") == my_team for p in players.values())
        for idx, k in enumerate(all_kills):
            killer, victim = k.get("killer"), k.get("victim")
            own, foe = alive[True], alive[False]
            alive[players.get(victim, {}).get("teamId") == my_team] -= 1
            if me not in (killer, victim):
                continue
            other = killer if victim == me else victim
            fin = k.get("finishingDamage") or {}
            dtype = fin.get("damageType", "")
            item = (fin.get("damageItem") or "").lower()
            hits = dmg[(killer, victim)]
            kloc, vloc = _loc(k, killer), k.get("victimLocation")
            dist = None
            if kloc and vloc:
                dist = math.hypot(kloc["x"] - vloc["x"], kloc["y"] - vloc["y"]) / 100  # cm -> m
            ev = {
                "match_id": match_id, "map_id": map_id, "round": n + 1, "side": side,
                "time_s": round(k.get("roundTime", 0) / 1000, 1),
                "other": other, "other_agent": (players.get(other, {}).get("characterId") or "").lower(),
                "dtype": dtype, "item": item, "secondary": bool(fin.get("isSecondaryFireMode")),
                "hs": hits["headshots"], "bs": hits["bodyshots"], "ls": hits["legshots"],
                "first": idx == 0, "dist": round(dist, 1) if dist is not None else None,
                "x": (vloc or {}).get("x") if victim == me else (kloc or {}).get("x"),
                "y": (vloc or {}).get("y") if victim == me else (kloc or {}).get("y"),
                "own": own, "foe": foe, "planted": bool(plant and k.get("roundTime", 0) > plant),
                "vx": (vloc or {}).get("x"), "vy": (vloc or {}).get("y"),
            }
            ev["lead"] = lead(map_id, ev["x"], ev["y"]) if lead else None
            if victim == me:
                # getradet: dein Mörder stirbt innerhalb von 5 s durch einen Mitspieler
                t = died_at.get(killer)
                ev["traded"] = t is not None and 0 <= t - k.get("roundTime", 0) <= TRADE_WINDOW_MS
                deaths.append(ev)
            elif players.get(victim, {}).get("teamId") != my_team:
                kills.append(ev)
    return {"deaths": deaths, "kills": kills, "recv": recv, "dealt": dealt}


def weapon_label(ev: dict, content, lang: str = "de") -> tuple[str, str]:
    """(Kategorie-Code, Anzeigename) für die Todesursache. Codes: weapon, ability, spike, melee, other."""
    if ev["dtype"] == "Weapon":
        name = content.weapons.get(ev["item"], tr(lang, "Waffe"))
        return ("melee" if name.lower() in ("melee", "nahkampf", "corps à corps", "ближний бой") else "weapon"), name
    if ev["dtype"] == "Ability":
        agent = content.agent(ev["other_agent"])["name"]
        slot = ABILITY_SLOTS.get(ev["item"])
        return "ability", f"{agent} {tr(lang, slot) if slot else tr(lang, 'Fähigkeit')}"
    if ev["dtype"] == "Bomb":
        return "spike", tr(lang, "Spike-Explosion")
    if ev["dtype"] == "Melee":
        return "melee", tr(lang, "Messer")
    return "other", ev["dtype"] or tr(lang, "Unbekannt")


def summarize(events: dict, content, public_names: dict, rounds_total: int, lang: str = "de") -> dict:
    deaths, kills = events["deaths"], events["kills"]
    nd = len(deaths) or 1
    gun_deaths = [d for d in deaths if d["dtype"] == "Weapon"]
    ng = len(gun_deaths) or 1
    hs_deaths = [d for d in gun_deaths if d["hs"] > 0]
    one_taps = [d for d in gun_deaths if d["hs"] >= 1 and d["bs"] == 0 and d["ls"] == 0]
    gun_kills = [k for k in kills if k["dtype"] == "Weapon"]
    nk = len(gun_kills) or 1

    def pct(a, b):
        return round(100 * a / b, 1) if b else None

    # Todesursachen
    causes = defaultdict(lambda: {"n": 0, "hs": 0, "cat": ""})
    for d in deaths:
        cat, name = weapon_label(d, content, lang)
        c = causes[name]
        c["n"] += 1
        c["cat"] = cat
        c["hs"] += 1 if (d["dtype"] == "Weapon" and d["hs"] > 0) else 0
    causes_l = sorted(({"name": k, **v, "pct": pct(v["n"], len(deaths)),
                        "hs_pct": pct(v["hs"], v["n"]) if v["cat"] == "weapon" else None}
                       for k, v in causes.items()), key=lambda x: -x["n"])[:12]
    my_weapons = Counter(weapon_label(k, content, lang)[1] for k in kills)

    # Distanz & Zeitpunkt
    def hist(items, key, buckets):
        c = Counter(_bucket(i[key], buckets) for i in items if i[key] is not None)
        return [c.get(label, 0) for _, _, label in buckets]

    # Seiten
    sides = {}
    for s in ("attack", "defense"):
        dd = sum(1 for d in deaths if d["side"] == s)
        kk = sum(1 for k in kills if k["side"] == s)
        sides[s] = {"deaths": dd, "kills": kk, "kd": round(kk / dd, 2) if dd else float(kk)}

    # Gegner-Agenten & Erzfeinde (Namen nur, wenn öffentlich gesehen)
    by_agent = Counter(d["other_agent"] for d in deaths)
    killed_agent = Counter(k["other_agent"] for k in kills)
    agents = [{"agent": content.agent(a), "deaths": n, "kills": killed_agent.get(a, 0)}
              for a, n in by_agent.most_common(8)]
    nemesis = Counter(d["other"] for d in deaths if d["other"] in public_names)
    victims = Counter(k["other"] for k in kills)
    nem_l = [{"name": public_names[p], "deaths": n, "kills": victims.get(p, 0)}
             for p, n in nemesis.most_common(6) if n >= 2]

    recv, dealt = events["recv"], events["dealt"]
    rs, ds = sum(recv.values()) or 1, sum(dealt.values()) or 1

    # Karte: Punkte pro Map
    maps = defaultdict(lambda: {"deaths": [], "kills": []})
    for d in deaths:
        if d["vx"] is not None:
            maps[d["map_id"]]["deaths"].append([d["vx"], d["vy"], d["hs"] > 0, pushed(d)])
    for k in kills:  # bei Kills: deine Position beim Schuss
        if k["x"] is not None:
            maps[k["map_id"]]["kills"].append([k["x"], k["y"], k["hs"] > 0])
    map_list = []
    for mid, pts in sorted(maps.items(), key=lambda x: -len(x[1]["deaths"])):
        m = content.map(mid)
        map_list.append({"id": mid, "name": m["name"], "minimap": m.get("minimap"),
                         "xm": m.get("xm"), "ym": m.get("ym"), "xa": m.get("xa"), "ya": m.get("ya"), **pts})

    dists = [d["dist"] for d in gun_deaths if d["dist"] is not None]
    times = [d["time_s"] for d in deaths]
    return {
        "empty": not deaths,
        "deaths": len(deaths), "kills": len(kills),
        "hs_death_pct": pct(len(hs_deaths), len(gun_deaths)),
        "one_tap_pct": pct(len(one_taps), len(gun_deaths)),
        "my_hs_kill_pct": pct(sum(1 for k in gun_kills if k["hs"] > 0), len(gun_kills)),
        "my_one_tap_pct": pct(sum(1 for k in gun_kills if k["hs"] >= 1 and k["bs"] == 0 and k["ls"] == 0), len(gun_kills)),
        "traded_pct": pct(sum(1 for d in deaths if d.get("traded")), len(deaths)),
        "first_death_pct": pct(sum(1 for d in deaths if d["first"]), len(deaths)),
        "first_death_per_round": round(sum(1 for d in deaths if d["first"]) / max(rounds_total, 1), 3),
        "avg_death_time": round(sum(times) / len(times), 1) if times else None,
        "avg_death_dist": round(sum(dists) / len(dists), 1) if dists else None,
        "avg_kill_dist": round(sum(k["dist"] for k in gun_kills if k["dist"]) /
                               max(1, sum(1 for k in gun_kills if k["dist"])), 1) if gun_kills else None,
        "ability_death_pct": pct(sum(1 for d in deaths if d["dtype"] == "Ability"), len(deaths)),
        "hits_received": {k: pct(recv[k], rs) for k in ("headshots", "bodyshots", "legshots")},
        "hits_dealt": {k: pct(dealt[k], ds) for k in ("headshots", "bodyshots", "legshots")},
        "causes": causes_l,
        "my_weapons": [{"name": n, "n": c} for n, c in my_weapons.most_common(6)],
        "dist_labels": [tr(lang, b[2]) for b in DIST_BUCKETS],
        "dist_deaths": hist(gun_deaths, "dist", DIST_BUCKETS),
        "dist_kills": hist(gun_kills, "dist", DIST_BUCKETS),
        "time_labels": [tr(lang, b[2]) for b in TIME_BUCKETS],
        "time_deaths": hist(deaths, "time_s", TIME_BUCKETS),
        "time_kills": hist(kills, "time_s", TIME_BUCKETS),
        "sides": sides,
        "pushes": {"deaths": sum(1 for d in deaths if pushed(d)), "kills": sum(1 for k in kills if pushed(k)),
                   "of": sum(1 for d in deaths if d["side"] == "defense"),
                   "known": any(d.get("lead") is not None for d in deaths)},
        "agents": agents,
        "nemesis": nem_l,
        "maps": map_list,
        "_n": {"gun_deaths": ng, "gun_kills": nk, "deaths": nd},
    }
