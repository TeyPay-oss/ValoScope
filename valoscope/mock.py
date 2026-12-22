"""Demo-Modus: simuliert Riot Client + Valorant-Server mit realistischen Fake-Daten.
Damit lässt sich die App ohne laufendes Spiel testen (python main.py --demo)."""
from __future__ import annotations

import json
import math
import os
import random
import time

from .content import Content

AGENTS = [("Jett", "#9fd8f0"), ("Reyna", "#b45ad6"), ("Raze", "#ff9a3c"), ("Phoenix", "#ff7b3a"),
          ("Sage", "#61e0c2"), ("Sova", "#5f9cd8"), ("Omen", "#6a6fd6"), ("Killjoy", "#f1d34b"),
          ("Cypher", "#d8d2c4"), ("Viper", "#4fc46a"), ("Brimstone", "#d9852f"), ("Skye", "#7fd37a"),
          ("Fade", "#6b7a99"), ("Gekko", "#b6f06b"), ("Clove", "#d48cf0"), ("Neon", "#3fb7ff"),
          ("Chamber", "#c7a65a"), ("Breach", "#e07a3c"), ("Astra", "#8f5ae6"), ("Iso", "#7b6cf2")]
MAPS = ["Ascent", "Bind", "Haven", "Split", "Lotus", "Sunset", "Icebox", "Pearl", "Abyss"]
SKINS = ["Prime", "Reaver", "Elderflame", "RGX 11z Pro", "Kuronami", "Glitchpop", "Ion",
         "Champions 2025", "Oni", "Sentinels of Light", "Araxys", "Gaia's Vengeance"]
NAMES = ["Kalli", "noctis", "TTV Brummbär", "Sprayer3000", "lemonade", "Hagelschauer", "vexx",
         "Mausi", "OneTapOtto", "ZeroCool", "Bratwurst", "Fynn", "smokeymcsmoke", "Lurker",
         "Aimlabs Andy", "Pixel", "Kaffeetasse", "darkwing", "Ruhrpott", "Sinah", "Matti",
         "rotkehlchen", "Snek", "Krümel", "Nova", "Wolkenkratzer", "Turbo", "Jule", "Elias", "Kiwi",
         "Sigma", "Panzerknacker", "Lavendel", "Basti", "Ronja", "Neo", "Fuchsi", "Hamsterrad"]
ME = "me000000-0000-0000-0000-000000000000"
FRIEND = "fr000000-0000-0000-0000-000000000001"
FRIEND2 = "fr000000-0000-0000-0000-000000000002"
ACTS = [f"act0000{i}-0000-0000-0000-000000000000" for i in range(6)]
WEAPON_VANDAL = "vandal00-0000-0000-0000-000000000000"
WEAPONS = [("Vandal", 34), ("Phantom", 26), ("Spectre", 8), ("Operator", 6), ("Sheriff", 6), ("Ghost", 4),
           ("Odin", 2), ("Classic", 2), ("Marshal", 2)]
WEAPON_IDS = {n: (WEAPON_VANDAL if n == "Vandal" else f"{n.lower():0<8}-0000-0000-0000-000000000000"[:36])
              for n, _ in WEAPONS}
SKIN_SOCKET = "bcef87d6-209b-46c6-8b19-fbe40bd95abc"


ROLES = {"Jett": "duelist", "Reyna": "duelist", "Raze": "duelist", "Phoenix": "duelist", "Neon": "duelist",
         "Iso": "duelist", "Sage": "sentinel", "Killjoy": "sentinel", "Cypher": "sentinel", "Chamber": "sentinel",
         "Sova": "initiator", "Skye": "initiator", "Fade": "initiator", "Gekko": "initiator", "Breach": "initiator",
         "Omen": "controller", "Viper": "controller", "Brimstone": "controller", "Clove": "controller",
         "Astra": "controller"}


def demo_content(cache_dir: str) -> Content:
    c = Content(cache_dir)
    for i, (n, col) in enumerate(AGENTS):
        c.agents[f"agent{i:03d}-0000-0000-0000-000000000000"] = {"name": n, "icon": None, "color": col,
                                                                 "role": ROLES.get(n, "")}
    for m in MAPS:
        c.maps[f"/game/maps/{m.lower()}/{m.lower()}"] = {"name": m, "splash": None, "icon": None}
    for n, uid in WEAPON_IDS.items():
        c.weapons[uid] = n
    for m in MAPS:  # Fake-Koordinaten-Umrechnung für die Todes-Karte
        c.maps[f"/game/maps/{m.lower()}/{m.lower()}"].update(xm=1 / 12000, ym=1 / 12000, xa=0.5, ya=0.5, minimap=None)
    for i, s in enumerate(SKINS):
        c.skins[f"skin{i:04d}-0000-0000-0000-000000000000"] = {"name": f"{s} Vandal", "icon": None}
    c.load_tiers()  # echte Rang-Bilder, falls valorant-api.com erreichbar ist
    _real_assets(c, cache_dir)
    return c


def _real_assets(c: Content, cache_dir: str) -> None:
    """Falls valorant-api.com erreichbar ist: echte Agenten- und Map-Bilder über den Namen zuordnen.
    Die Koordinaten der Demo bleiben erfunden, nur die Bilder sind echt."""
    try:
        real = Content(cache_dir)
        real.load("de-DE")
    except Exception:
        return
    by_name = {a["name"]: a for a in real.agents.values()}
    for a in c.agents.values():
        r = by_name.get(a["name"])
        if r:
            a.update(icon=r["icon"], code=r.get("code"), abilities=r.get("abilities", {}))
    maps = {m["name"]: m for m in real.maps.values()}
    for m in c.maps.values():
        r = maps.get(m["name"])
        if r:
            m.update(splash=r["splash"], icon=r["icon"], minimap=r["minimap"])


class MockClient:
    def __init__(self, log=print, seed=7):
        self.log = log
        self.rng = random.Random(seed)
        self.puuid = ""
        self.lockfile = None
        self.connected_flag = False
        self.agent_ids = [f"agent{i:03d}-0000-0000-0000-000000000000" for i in range(len(AGENTS))]
        self.skin_ids = [f"skin{i:04d}-0000-0000-0000-000000000000" for i in range(len(SKINS))]
        # Spielerpool
        self.pool = {ME: "Demo#EUW", FRIEND: "Nova#0815", FRIEND2: "Rook#4242"}
        for i, n in enumerate(NAMES):
            self.pool[f"pl{i:06d}-0000-0000-0000-000000000000"] = f"{n}#{self.rng.randint(1000, 9999)}"
        self.skill = {p: self.rng.uniform(0.75, 1.3) for p in self.pool}
        self.skill[ME] = 1.12
        self.tier = {p: max(3, min(27, int(9 + (self.skill[p] - 0.75) * 26 + self.rng.randint(-2, 2))))
                     for p in self.pool}
        self.tier[ME] = 17
        self.level = {p: self.rng.randint(20, 480) for p in self.pool}
        self.matches: dict[str, dict] = {}
        self.history: list[dict] = []
        self.comp_updates: dict[str, list] = {}
        self._build_history()
        self._build_live()

    # ------------------------------------------------------------ Interface
    @property
    def connected(self):
        return self.connected_flag

    def connect(self):
        self.connected_flag = True
        self.lockfile = object()
        self.puuid = ME

    def content(self):
        seasons = [{"ID": "ep000000", "Name": "Season 2026", "Type": "episode",
                    "StartTime": "2026-01-01T00:00:00Z", "EndTime": "2027-01-01T00:00:00Z", "IsActive": True}]
        for i, a in enumerate(ACTS):
            seasons.append({"ID": a, "Name": f"Act {i + 1}", "Type": "act",
                            "StartTime": f"2026-{2 * i + 1:02d}-01T00:00:00Z",
                            "EndTime": f"2026-{2 * i + 3:02d}-01T00:00:00Z" if i < 5 else "2027-01-01T00:00:00Z",
                            "IsActive": i == 5})
        return {"Seasons": seasons}

    def game_state(self):
        # zum Testen der Menü-Ansicht: VALOSCOPE_DEMO_STATE=MENUS
        return os.environ.get("VALOSCOPE_DEMO_STATE", "INGAME"), {}

    def party_ids(self):
        return {ME: "partyA", FRIEND: "partyA", self.live_players[7]: "partyB",
                self.live_players[8]: "partyB"}

    def own_party(self):
        return {"Members": [{"Subject": ME}, {"Subject": FRIEND}]}

    def names(self, puuids):
        return {p: self.pool[p] for p in puuids if p in self.pool}

    def mmr(self, puuid):
        t = self.tier.get(puuid, 10)
        r = random.Random(puuid)
        seasons = {}
        for i, a in enumerate(ACTS):
            tier = t if i == 5 else max(3, min(27, t + r.randint(-3, 1) - (5 - i) // 3))
            games = r.randint(5, 80) if i == 5 else r.randint(0, 60)
            if not games:
                continue
            wins = int(games * r.uniform(0.4, 0.62))
            seasons[a] = {"CompetitiveTier": tier, "RankedRating": r.randint(0, 99),
                          "LeaderboardRank": r.randint(1, 900) if tier >= 24 else 0,
                          "NumberOfGames": games, "NumberOfWinsWithPlacements": wins,
                          "WinsByTier": {str(x): 1 for x in range(max(3, tier - 2), tier + r.randint(1, 3))}}
        time.sleep(0.05)
        return {"QueueSkills": {"competitive": {"SeasonalInfoBySeasonID": seasons}},
                "LatestCompetitiveUpdate": {"SeasonID": ACTS[-1]}}

    def competitive_updates(self, puuid, start=0, end=10):
        if puuid not in self.comp_updates:
            r = random.Random(puuid + "cu")
            self.comp_updates[puuid] = [self._fake_match_for(puuid, r, k) for k in range(10)]
        return {"Matches": self.comp_updates[puuid][start:end]}

    def match_history(self, puuid, start=0, end=20):
        if puuid != ME:  # andere Spieler: ihre eigenen (simulierten) Matches
            r = random.Random(puuid + "hist")
            ups = [self._fake_match_for(puuid, r, k) for k in range(start, min(end, 10))]
            return {"History": [{"MatchID": u["MatchID"], "QueueID": "competitive"} for u in ups]}
        return {"History": [{"MatchID": h["matchInfo"]["matchId"], "QueueID": h["matchInfo"]["queueID"]}
                            for h in self.history[start:end]]}

    def match_details(self, match_id):
        time.sleep(0.02)
        return self.matches.get(match_id)

    def pregame_match(self):
        if os.environ.get("VALOSCOPE_DEMO_STATE") != "PREGAME":
            return None
        team = []
        for i, p in enumerate(self.live_match["Players"][:5]):
            locked = p["Subject"] != ME and i % 2 == 0
            team.append(dict(p, CharacterID=self.agent_ids[6] if i == 0 and p["Subject"] != ME else p["CharacterID"],
                             CharacterSelectionState="locked" if locked else ""))
        return {"ID": "pre00000-0000-0000-0000-000000000000", "MapID": self.live_match["MapID"], "QueueID": "competitive",
                "GamePodID": self.live_match["GamePodID"], "AllyTeam": {"TeamID": "Blue", "Players": team}}

    def coregame_match(self):
        return self.live_match

    def coregame_loadouts(self, match_id):
        return {"Loadouts": [{"Loadout": {"Subject": p, "Items": {WEAPON_VANDAL: {"Sockets": {
            SKIN_SOCKET: {"Item": {"ID": self.rng.choice(self.skin_ids)}}}}}}}
            for p in self.live_players if self.rng.random() < 0.85]}

    # ------------------------------------------------------------ Generierung
    def _pick_players(self, r, include, exclude=()):
        others = [p for p in self.pool if p not in include and p not in exclude]
        r.shuffle(others)
        return list(include) + others[: 10 - len(include)]

    def _make_match(self, match_id, players, map_name, queue, start_ms, r, party=None):
        teams = {p: ("Blue" if i < 5 else "Red") for i, p in enumerate(players)}
        agents = {}
        for side in ("Blue", "Red"):
            for p, a in zip([p for p in players if teams[p] == side], r.sample(self.agent_ids, 5)):
                agents[p] = a
        if ME in agents:  # der Demo-Spieler hat einen festen Agentenpool
            main = self.agent_ids[r.choices([0, 6, 5, 7], [45, 25, 18, 12])[0]]  # Jett, Omen, Sova, Killjoy
            mate = next((p for p in agents if teams[p] == teams[ME] and agents[p] == main and p != ME), None)
            if mate:
                agents[mate] = agents[ME]
            agents[ME] = main
        mr = random.Random(map_name)
        map_spots = [(mr.uniform(-4200, 4200), mr.uniform(-4200, 4200)) for _ in range(6)]
        wins = {"Blue": 0, "Red": 0}
        rounds, stats = [], {p: {"kills": 0, "deaths": 0, "assists": 0, "score": 0} for p in players}
        n = 0
        while True:
            if max(wins.values()) >= 13 and (abs(wins["Blue"] - wins["Red"]) >= 2 or n >= 26):
                break
            alive = {p: True for p in players}
            weapon = "Vandal"
            spots = map_spots
            t, kills, dmg = 0, [], {p: [] for p in players}
            for _ in range(12):
                blue = [p for p in players if alive[p] and teams[p] == "Blue"]
                red = [p for p in players if alive[p] and teams[p] == "Red"]
                if not blue or not red:
                    break
                cand = blue + red
                weights = [self.skill[p] ** 3 for p in cand]
                killer = r.choices(cand, weights)[0]
                victim = r.choice(red if teams[killer] == "Blue" else blue)
                t += r.randint(1500, 14000)
                mates = [p for p in players if teams[p] == teams[killer] and p != killer and alive[p]]
                assists = r.sample(mates, min(len(mates), r.choice([0, 0, 1, 1, 2])))
                cx, cy = r.choice(spots)
                vx, vy = cx + r.gauss(0, 500), cy + r.gauss(0, 500)
                dist = abs(r.gauss(14, 9)) * 100 if weapon != "Operator" else abs(r.gauss(28, 10)) * 100
                ang = r.uniform(0, 6.28)
                if r.random() < 0.07:
                    fin = {"damageType": "Ability", "damageItem": r.choice(["Ultimate", "GrenadeAbility", "Ability1"])}
                else:
                    weapon = r.choices([w for w, _ in WEAPONS], [g for _, g in WEAPONS])[0]
                    fin = {"damageType": "Weapon", "damageItem": WEAPON_IDS[weapon].upper()}
                kills.append({"killer": killer, "victim": victim, "roundTime": t, "assistants": assists,
                              "finishingDamage": fin, "victimLocation": {"x": int(vx), "y": int(vy)},
                              "playerLocations": [{"subject": killer, "location": {
                                  "x": int(vx + dist * __import__("math").cos(ang)),
                                  "y": int(vy + dist * __import__("math").sin(ang))}}]})
                alive[victim] = False
                # Demo-Spieler: starkes Spiel, aber Luft bei den Kopftreffern (zeigt Aufgaben und Entwicklung)
                hs = r.choices([0, 1, 2], [5, 4, 0.5] if killer == ME else [3, 5, 1 + self.skill[killer]])[0]
                one_tap = hs and r.random() < 0.3
                dmg[killer].append({"receiver": victim, "damage": r.randint(95, 150), "headshots": hs,
                                    "bodyshots": 0 if one_tap else r.randint(1, 3),
                                    "legshots": 0 if one_tap else r.choice([0, 0, 1])})
                for a in assists:
                    dmg[a].append({"receiver": victim, "damage": r.randint(15, 55), "headshots": 0,
                                   "bodyshots": 1, "legshots": 0})
            blue_alive = sum(alive[p] for p in players if teams[p] == "Blue")
            red_alive = sum(alive[p] for p in players if teams[p] == "Red")
            winner = "Blue" if (blue_alive, r.random()) > (red_alive, r.random()) else "Red"
            wins[winner] += 1
            for k in kills:
                stats[k["killer"]]["kills"] += 1
                stats[k["victim"]]["deaths"] += 1
                for a in k["assistants"]:
                    stats[a]["assists"] += 1
            pstats = []
            for p in players:
                rd = sum(d["damage"] for d in dmg[p])
                stats[p]["score"] += rd + 150 * sum(1 for k in kills if k["killer"] == p) + r.randint(0, 40)
                pstats.append({"subject": p, "kills": [k for k in kills if k["killer"] == p],
                               "damage": dmg[p]})
            atk = r.choice(players)
            rounds.append({"roundNum": n, "winningTeam": winner, "playerStats": pstats,
                           "roundResultCode": r.choice(["Elimination", "Elimination", "Detonate", "Defuse"]),
                           "bombPlanter": atk if r.random() < 0.5 else None})
            n += 1
        party = party or set()
        return {
            "matchInfo": {"matchId": match_id, "mapId": f"/Game/Maps/{map_name}/{map_name}",
                          "queueID": queue, "gameStartMillis": start_ms,
                          "gameLengthMillis": n * 105000, "seasonId": ACTS[-1],
                          "isRanked": queue == "competitive", "isCompleted": True},
            "players": [{"subject": p, "gameName": self.pool[p].split("#")[0],
                         "tagLine": self.pool[p].split("#")[1], "teamId": teams[p],
                         "partyId": "partyA" if p in party else f"solo-{p[:6]}",
                         "characterId": agents[p], "competitiveTier": self.tier[p],
                         "stats": dict(stats[p], roundsPlayed=n, abilityCasts={
                             "grenadeCasts": int(n * r.uniform(0.3, 1.1)), "ability1Casts": int(n * r.uniform(0.3, 1.0)),
                             "ability2Casts": int(n * r.uniform(0.2, 0.9)), "ultimateCasts": r.randint(1, 4)})}
                        for p in players],
            "teams": [{"teamId": s, "won": wins[s] > wins["Red" if s == "Blue" else "Blue"],
                       "roundsWon": wins[s], "roundsPlayed": n} for s in ("Blue", "Red")],
            "roundResults": rounds,
        }

    def _build_history(self):
        r = self.rng
        t = int(time.time() * 1000) - 3600_000
        rr_abs = self.tier[ME] * 100 + 40
        updates = []
        for i in range(45):
            mid = f"hist{i:04d}-0000-0000-0000-000000000000"
            queue = r.choices(["competitive", "unrated", "swiftplay", "deathmatch"], [6, 2, 1, 0])[0]
            party = r.choices([[ME], [ME, FRIEND], [ME, FRIEND2], [ME, FRIEND, FRIEND2]], [5, 4, 2, 2])[0]
            players = self._pick_players(r, party, exclude=(FRIEND, FRIEND2))
            m = self._make_match(mid, players, r.choice(MAPS), queue, t, r,
                                 party=set(party) if len(party) > 1 else None)
            self.matches[mid] = m
            self.history.append(m)
            if queue == "competitive":
                won = next(x for x in m["players"] if x["subject"] == ME)["teamId"]
                won = next(tm for tm in m["teams"] if tm["teamId"] == won)["won"]
                earned = r.randint(14, 26) if won else -r.randint(10, 22)
                updates.append((mid, t, m["matchInfo"]["mapId"], earned))
            t -= r.randint(1, 30) * 3600_000
        # RR-Verlauf rückwärts aufbauen
        out = []
        for mid, start, map_id, earned in updates:
            after = rr_abs
            before = after - earned
            out.append({"MatchID": mid, "MatchStartTime": start, "MapID": map_id, "SeasonID": ACTS[-1],
                        "TierAfterUpdate": after // 100, "TierBeforeUpdate": before // 100,
                        "RankedRatingAfterUpdate": after % 100, "RankedRatingBeforeUpdate": before % 100,
                        "RankedRatingEarned": earned, "AFKPenalty": 0})
            rr_abs = before
        self.comp_updates[ME] = out

    def _fake_match_for(self, puuid, r, k):
        mid = f"form{abs(hash(puuid)) % 10**6:06d}{k:02d}-0000-0000-0000-000000000000"
        if mid not in self.matches:
            players = self._pick_players(r, [puuid], exclude=(ME, FRIEND, FRIEND2))
            self.matches[mid] = self._make_match(mid, players, r.choice(MAPS), "competitive",
                                                 int(time.time() * 1000) - (k + 1) * 7200_000, r)
        m = self.matches[mid]
        team = next(x for x in m["players"] if x["subject"] == puuid)["teamId"]
        won = next(tm for tm in m["teams"] if tm["teamId"] == team)["won"]
        return {"MatchID": mid, "RankedRatingEarned": r.randint(12, 25) if won else -r.randint(8, 20),
                "AFKPenalty": 0, "MatchStartTime": m["matchInfo"]["gameStartMillis"]}

    def _build_live(self):
        r = random.Random(99)
        players = self._pick_players(r, [ME, FRIEND])
        self.live_players = players
        hidden = players[6]
        agents = r.sample(self.agent_ids, 5) + r.sample(self.agent_ids, 5)
        self.live_match = {
            "MatchID": "live0000-0000-0000-0000-000000000000",
            "MapID": "/Game/Maps/Lotus/Lotus",
            "GamePodID": "aresriot.aws-euc1-prod.eu-gp-frankfurt-1",
            "MatchmakingData": {"QueueID": "competitive"},
            "Players": [{"Subject": p, "TeamID": "Blue" if i < 5 else "Red", "CharacterID": agents[i],
                         "PlayerIdentity": {"AccountLevel": self.level[p], "Incognito": p == hidden,
                                            "HideAccountLevel": i == 3}}
                        for i, p in enumerate(players)],
        }


# ============================================================================ Demo-Replays (Utility)
def demo_replay_index(db) -> dict:
    """Im Demo-Modus hat etwa jedes dritte Match eine (simulierte) Replay-Datei."""
    rows = db.q("SELECT m.match_id, m.start_ms FROM match_players mp JOIN matches m USING(match_id)"
                " WHERE mp.puuid=? ORDER BY m.start_ms DESC", (ME,))
    out = {}
    for i, r in enumerate(rows):
        if i < 4 or random.Random(r["match_id"]).random() < 0.35:
            out[r["match_id"]] = {"match_id": r["match_id"], "path": "", "mtime": 0,
                                  "recorded_at": str(r["start_ms"])}
    return out


_DEMO_UTIL = {  # Codename -> [(Kategorie, Name, Dauer s, Anzahl pro Runde (min, max), Zeitpunkt)]
    "Wraith": [("smoke", "4 Smoke", 15, (1, 2), "early"), ("flash", "Q NearsightMissile", 2, (0, 1), "fight")],
    "Sarge": [("smoke", "4 Smoke", 19, (1, 3), "early"), ("damage", "Q Molotov", 7, (0, 1), "late")],
    "Pandemic": [("smoke", "E SmokeOrb", 17, (1, 1), "early"), ("damage", "Q Snakebite", 6, (0, 1), "late")],
    "Smonk": [("smoke", "NewSmoke", 15, (1, 2), "early")],
    "Rift": [("smoke", "4 Smoke", 15, (1, 2), "early"), ("flash", "Q Stun", 2, (0, 1), "fight")],
    "Wushu": [("smoke", "4 SmokeZone", 4.5, (0, 2), "fight")],
    "Hunter": [("recon", "Q SonarBolt", 3, (1, 2), "early"), ("recon", "E Drone", 7, (0, 1), "early"),
               ("damage", "4 ExplosiveBolt", 4, (0, 1), "late")],
    "BountyHunter": [("recon", "4 WolfHound", 3, (1, 2), "fight"), ("recon", "E Divebomb", 2, (0, 1), "early")],
    "Guide": [("flash", "Q Flash", 2, (1, 2), "fight"), ("recon", "4 Dog", 4, (0, 1), "early")],
    "AggroBot": [("flash", "E Dizzy", 2, (0, 1), "fight"), ("flash", "Wingman", 5, (0, 1), "fight"),
                 ("damage", "C MoshPit", 5, (0, 1), "late")],
    "Breach": [("flash", "Q Flash", 2, (1, 2), "fight"), ("flash", "E Fissure", 2, (0, 1), "fight")],
    "Phoenix": [("flash", "E Flare", 2, (1, 2), "fight"), ("wall", "Q FlameWall", 8, (0, 1), "early")],
    "Vampire": [("flash", "4 Leer", 2, (1, 1), "fight")],
    "Clay": [("damage", "4 PaintShells", 3, (0, 1), "fight"), ("move", "Q Satchel", 1, (0, 1), "fight")],
    "Sprinter": [("flash", "E Relay", 2, (0, 1), "fight")],
    "Sequoia": [("wall", "Q Wall", 6, (0, 1), "fight")],
    "Thorne": [("wall", "E Wall", 40, (0, 1), "early"), ("slow", "4 SlowField", 7, (0, 1), "late")],
    "Killjoy": [("trap", "Q Alarmbot", 60, (1, 1), "setup"), ("trap", "E Turret", 60, (1, 1), "setup"),
                ("damage", "4 BeeSwarm", 5, (0, 1), "late")],
    "Gumshoe": [("trap", "Tripwire", 60, (1, 2), "setup"), ("recon", "Camera", 60, (1, 1), "setup")],
    "Deadeye": [("trap", "E Trap", 50, (1, 1), "setup")],
}


def demo_replay(md: dict, me: str, codes: dict) -> dict:
    """Erzeugt Replay-ähnliche Utility-Daten passend zu einem Demo-Match."""
    r = random.Random(md["matchInfo"]["matchId"] + "util")
    players = {p["subject"]: p for p in md["players"]}
    starts, deaths, util = [], [], []
    # Fähigkeiten-Objekt je Spieler im Spawn seines Teams (wie im echten Replay) -> Spiegel-Picks auflösbar
    abilities, ab_of = [], {}
    for sub, p in players.items():
        ab_of[sub] = len(abilities)
        abilities.append({"id": len(abilities), "code": codes.get((p.get("characterId") or "").lower(), ""),
                          "t": 0.1, "x": -5000 if p["teamId"] == "Red" else 5000, "y": r.uniform(-300, 300)})
    t0 = 0.0
    for rnd in md["roundResults"]:
        n = rnd["roundNum"]
        starts.append(round(t0, 2))
        kills = sorted((k for ps in rnd["playerStats"] for k in ps["kills"]), key=lambda k: k["roundTime"])
        for k in kills:
            deaths.append(round(t0 + 30 + k["roundTime"] / 1000, 2))
        last = kills[-1]["roundTime"] / 1000 if kills else 60
        for sub, p in players.items():
            code = codes.get((p.get("characterId") or "").lower())
            team = p["teamId"]
            for cat, name, dur, (lo, hi), when in _DEMO_UTIL.get(code, []):
                skill = 0.65 if sub == me else 0.5
                for _ in range(r.randint(lo, hi)):
                    # Position: zwischen Schütze und Opfer eines Duells dieser Runde (gut) oder näher am eigenen Team
                    if kills:
                        k = r.choice(kills[:3])
                        kp = (k["playerLocations"][0]["location"]["x"], k["playerLocations"][0]["location"]["y"])
                        vp = (k["victimLocation"]["x"], k["victimLocation"]["y"])
                        killer_team = players.get(k["killer"], {}).get("teamId")
                        ally, enemy = (kp, vp) if killer_team == team else (vp, kp)
                        f = r.uniform(0.35, 0.7) if r.random() < skill else r.uniform(0.0, 0.25)
                        x = ally[0] + (enemy[0] - ally[0]) * f + r.gauss(0, 650)
                        y = ally[1] + (enemy[1] - ally[1]) * f + r.gauss(0, 650)
                        krt = k["roundTime"] / 1000
                    else:
                        x, y, krt = r.uniform(-4000, 4000), r.uniform(-4000, 4000), 30
                    if when == "setup":
                        rt = r.uniform(-8, 3)
                    elif when == "early":
                        rt = max(1.0, krt - r.uniform(3, 18)) if r.random() < skill + 0.15 else krt + r.uniform(1, 12)
                    elif when == "fight":
                        rt = max(0.5, krt - r.uniform(0.5, 3.5))
                    else:
                        rt = min(last + 8, krt + r.uniform(2, 25))
                    t = t0 + 30 + rt
                    util.append({"t": round(t, 2), "end": round(t + dur * r.uniform(0.9, 1.05), 2), "code": code,
                                 "cat": cat, "name": name, "obj": name, "x": round(x, 1), "y": round(y, 1), "z": 0,
                                 "ab": ab_of[sub]})
                    if cat == "smoke" and r.random() < 0.6:     # Demo: erfundene Bewertung der Kanten
                        d = (1 if team == "Red" else -1) * r.uniform(110, 260)
                        e = {"edge": "bulge", "fix": [x + d, y], "shift": round(abs(d))} if r.random() < 0.45 else {"edge": "flush"}
                        util[-1]["edge"] = [e, e]
        for u in util:      # Demo: manche Fallen lösen aus
            if u["cat"] == "trap" and u["t"] >= t0 and r.random() < 0.3:
                u["hits"] = [round(u["t"] + r.uniform(4, 40), 2)]
        t0 += 30 + last + r.uniform(6, 12)
    util.sort(key=lambda u: u["t"])
    return {"v": 3, "match_id": md["matchInfo"]["matchId"], "recorded_at": "", "map": md["matchInfo"]["mapId"],
            "length": round(t0, 1), "round_starts": starts, "deaths": deaths, "plants": [], "players": {},
            "abilities": abilities, "util": util, "spawns": [(-5000, 0), (5000, 0)]}


def demo_playback(md: dict) -> dict:
    """Demo: erfundene Positionen aller Spieler zu jedem Kill, dazu Plants (echte Matches haben das von Riot)."""
    md = json.loads(json.dumps(md))
    r = random.Random(md["matchInfo"]["matchId"] + "play")
    team = {p["subject"]: p["teamId"] for p in md["players"]}
    casts = md["_casts"] = []
    for rnd in md["roundResults"]:
        kills = sorted((k for ps in rnd["playerStats"] for k in ps["kills"]), key=lambda k: k["roundTime"])
        alive, pos = set(team), {s: [r.uniform(-1500, 1500), (-3000 if t == "Red" else 3000) + r.uniform(-700, 700)] for s, t in team.items()}
        first = kills[0]["roundTime"] / 1000 if kills else 20
        for s in r.sample(sorted(team), 6):
            casts.append({"round": rnd["roundNum"], "rt": round(r.uniform(0, first), 2), "owner": s,
                          "x": int(pos[s][0] * .8), "y": int(pos[s][1] * .8)})
        for k in kills:
            v = k["victimLocation"]
            known = {pl["subject"]: pl["location"] for pl in k["playerLocations"]}
            alive.discard(k["victim"])
            for s in alive:
                f = r.uniform(.15, .45)
                pos[s] = [known[s]["x"], known[s]["y"]] if s in known else [pos[s][0] + (v["x"] - pos[s][0]) * f, pos[s][1] + (v["y"] - pos[s][1]) * f]
            k["playerLocations"] = [{"subject": s, "location": {"x": int(pos[s][0]), "y": int(pos[s][1])},
                                     "viewRadians": math.atan2(v["y"] - pos[s][1], v["x"] - pos[s][0]) % 6.283} for s in alive]
        code = rnd.get("roundResultCode")
        if code in ("Detonate", "Defuse") and len(kills) > 3:
            v = kills[2]["victimLocation"]
            rnd.update(plantRoundTime=kills[2]["roundTime"] + 900, plantLocation={"x": v["x"] + 200, "y": v["y"]}, plantSite=r.choice("AB"),
                       bombPlanter=kills[2]["killer"], plantPlayerLocations=kills[2]["playerLocations"])
            if code == "Defuse":
                rnd.update(defuseRoundTime=max(kills[-1]["roundTime"] + 7000, rnd["plantRoundTime"] + 9000), bombDefuser=kills[-1]["killer"],
                           defusePlayerLocations=kills[-1]["playerLocations"])
        else:
            rnd["roundResultCode"] = "Elimination"
    return md
