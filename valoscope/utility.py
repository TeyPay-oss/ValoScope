"""Utility-Analyse aus Valorant-Replays (.vrf).

1. extract(path)  – liest das Replay einmal komplett und liefert alle Fähigkeiten-Objekte
                    (Smokes, Wände, Flashes, Recon, Molly …) mit Zeit, Position und Lebensdauer.
2. evaluate(...)  – verbindet das mit den Matchdaten der Riot-API (Teams, Kills mit
                    Spielerpositionen) und bewertet die eigene Utility.

Zuordnung Objekt -> Spieler: über den Agent-Codenamen im Objektpfad (/Game/Characters/<Code>/…).
Ein Agent kommt pro Team nur einmal vor; spielen beide Teams denselben Agent, ist die
Zuordnung mehrdeutig und das Objekt wird für die persönliche Auswertung ignoriert.
"""
from __future__ import annotations

import bisect
import math
import re
from collections import Counter, defaultdict
from statistics import median

from .deaths import attacking_team
from .i18n import nf, tr

VERSION = 10  # bei Änderungen an der Extraktion hochzählen -> Cache wird neu aufgebaut

# Codename im Spiel -> Anzeigename (Rückfall, wenn valorant-api.com keinen assetPath liefert)
CODENAMES = {
    "Sarge": "Brimstone", "Wraith": "Omen", "Hunter": "Sova", "Thorne": "Sage", "Vampire": "Reyna",
    "Wushu": "Jett", "Killjoy": "Killjoy", "Clay": "Raze", "Phoenix": "Phoenix", "Breach": "Breach",
    "Gumshoe": "Cypher", "Pandemic": "Viper", "Guide": "Skye", "Stealth": "Yoru", "Rift": "Astra",
    "Grenadier": "KAY/O", "Deadeye": "Chamber", "Sprinter": "Neon", "BountyHunter": "Fade", "Mage": "Harbor",
    "AggroBot": "Gekko", "Cable": "Deadlock", "Sequoia": "Iso", "Smonk": "Clove", "Nox": "Vyse",
    "Cashew": "Tejo", "Terra": "Waylay", "Iris": "Miks",
}

CATEGORIES = ["smoke", "wall", "flash", "recon", "damage", "slow", "heal", "trap", "move", "ult", "other"]
CAT_LABEL = {"smoke": "Smokes", "wall": "Wände", "flash": "Flash / Concuss", "recon": "Aufklärung",
             "damage": "Schaden", "slow": "Verlangsamung", "heal": "Heilung", "trap": "Fallen",
             "move": "Bewegung", "ult": "Ultimate", "other": "Sonstiges"}

PREFIXES = ("GameObject_", "Gameobject_", "Zone_", "Patch_", "Pawn_", "Projectile_", "Intention_")

# Geprüft an echten Replays (Objektname-Teilstück -> Kategorie, None = Hilfsobjekt ohne eigene Nutzung).
# Reihenfolge zählt: das erste passende Teilstück gewinnt, also Spezielles vor Allgemeinem.
KNOWN = [
    # Gekko (AggroBot)
    ("Aggrobot_Reclaim_Orb", None), ("Aggrobot_X_Reclaim", None), ("Projectile_Aggrobot_C_ExplodeyPatch", None),
    ("Aggrobot_Zamboni", None), ("Aggrobot_OrbSpawner", None), ("Patch_Aggrobot_C_ExplodeyPatch", "damage"),
    ("Aggrobot_RollyPolly", "ult"), ("Aggrobot_SeekerNade", "flash"), ("DiscTurret_PowerWave", "flash"),
    # Fade (BountyHunter): Haunt zählt am Auge (LoSReveal), nicht am Projektil beim Werfer
    ("BountyHunter_E_LoSReveal_Source", "recon"), ("BountyHunter_Divebomb", None),
    ("BountyHunter_TetherGrenade", None), ("BountyHunter_Tether_SphereExpansion", "flash"),
    ("BountyHunter_4_WolfHound", "recon"), ("BountyHunter_X_WaveForm", "ult"),
    # Breach
    ("Projectile_Breach_4_FusionBlast", None), ("Breach_4_FusionBlast", "damage"),
    ("Breach_E_SweetSpotFissure", "flash"), ("Breach_Q_ThroughWalls_Flash", "flash"), ("Breach_X_Shockwave", "ult"),
    # Tejo (Cashew): Raketen zählen am Zielmarker, Explosionen sind Teil davon
    ("Cashew_4_SonarPing", None), ("Cashew_E_AirStrikeMortar", None), ("Cashew_E_Explosion", None),
    ("Cashew_E_MapMissileMarker_SecondRocket", None), ("Cashew_E_MapMissileMarker", "damage"),
    ("Projectile_Cashew_Q_ShellShock", None), ("Cashew_Q_ShellShockGrenade", "flash"),
    ("Cashew_X_SegmentManager", "ult"), ("Cashew_X_Segment", None), ("Cashew_4_Spider", "recon"),
    # Raze (Clay)
    ("Clay_Q_Satchel", None), ("Clay_Q_Explosion", "move"), ("Clay_E_Boomba", "damage"),
    ("Clay_4_Projectile_Secondary", None), ("Clay_4_Projectile_Primary", "damage"), ("Clay_X_Rocket", "ult"),
    # Chamber (Deadeye)
    ("Deadeye_E_Teleporter_Tether", "move"), ("Deadeye_4_Trap_Dart", None), ("Deadeye_E_Trap", "trap"),
    ("Deadeye_E_Slow", "slow"), ("Gun_Deadeye", None),
    # Cypher (Gumshoe)
    ("Gumshoe_4_TripWire", "trap"), ("Gumshoe_Q_CageTrap", None), ("Zone_Gumshoe_Q_Cage", "smoke"),
    ("Gumshoe_E_CameraTrackingDart", None), ("GumshoeTrackingDart", "recon"), ("Gumshoe_E_PossessableCamera", "recon"),
    # Sova (Hunter)
    ("Hunter_4_ExplosiveBolt_Explosion", "damage"), ("Projectile_Hunter", None), ("Hunter_E_Drone_RevealDart", None),
    ("Hunter_E_Drone", "recon"), ("Hunter_Q_SonarPing", None), ("Hunter_Q_SonarBolt", "recon"),
    # Skye (Guide): Guiding Light zählt am Wirkort (FlashSource), nicht zusätzlich am Geschoss
    ("Projectile_Guide_E_HawkFlash", None), ("Guide_E_HawkFlash_FlashSource", "flash"),
    ("Guide_Q_PossessableScout", "flash"), ("Guide_4_Heal_AOE", "heal"), ("Guide_X_Pack", "ult"),
    # Cypher-Ultimate
    ("Gumshoe_X_InterrogateHat", "ult"),
    # Miks (Iris)
    ("Iris_E_Smoke", "smoke"), ("Iris_X_SonicWave", "ult"), ("Thumper_ConcussPulse", None),
    ("Projectile_Thumper", None), ("Thumper_Concuss", "flash"), ("Thumper_Heal", "heal"),
    # Killjoy: Nanoswarm zählt bei der Detonation (das liegende Projektil hat nur die Wurfposition)
    ("Killjoy_4_BeeSwarm_Damage", "damage"), ("Killjoy_4_RemoteBees", None), ("Killjoy_X_Shockwave", None),
    ("Killjoy_X_Bomb", "ult"), ("Killjoy_E_Turret", "trap"), ("Killjoy_Q_StealthAlarmbot", "trap"),
    # Harbor (Mage)
    ("Projectile_Mage", None), ("Mage_4_SplashGrenade", "flash"), ("Mage_E_WorldSmoke", "smoke"),
    ("Mage_Q_WallManager", "wall"), ("Mage_X_TidalWave_Chunk", None), ("Mage_X_TidalWave", "ult"),
    # Vyse (Nox)
    ("Projectile_Nox", None), ("Patch_Nox_BarbedWire", None), ("Nox_BarbedWire", "trap"),
    ("Nox_StealthingTrap_Flash", "trap"), ("Nox_WallTrap", "trap"), ("Nox_Wall", "wall"), ("Nox_DisarmPulse", "ult"),
    # Hush (Paprika): Displacement zählt am Sog-Bereich (Wirkort), Flow (PullBlast) ist der Bewegungs-Anker
    ("Paprika_X_ForceModuleProxy", None), ("Paprika_X_ForceProxyManager", None), ("Paprika_X_FullBendPop", None),
    ("Paprika_E_RedirectPullArea", "flash"), ("Projectile_Paprika_E_RedirectPull", None),
    ("Paprika_X_LevitateZone", "ult"), ("Paprika_4_PullBlast", "move"), ("Paprika_Q_RedirectFlash", "flash"),
    # Iso (Sequoia): Orbs gehören zum Passiv
    ("Sequoia_Q_FragileMissile_TrajectoryWarning", None), ("Projectile_Sequoia_Q_FragileMissile", "flash"),
    ("Sequoia_E_Orb", None), ("Sequoia_E_Shield", "other"), ("Sequoia_4_MovingCover", "wall"),
    ("Sequoia_X_LineCapture", "ult"),
    # Neon (Sprinter): Relay Bolt explodiert zweimal (wird unten zusammengefasst), Fast Lane = Wände
    ("Projectile_Sprinter", None), ("Projectile_Neon", None), ("Sprinter_Q_ElectricSphere", "flash"),
    ("Sprinter_4_Tunnel", "wall"),
    # Phoenix
    ("Phoenix_Q_FlameWall_ThroughWall", None), ("Phoenix_Q_FlameWallManager", "wall"), ("Phoenix_X_ResTarget", "ult"),
    ("Projectile_Phoenix_4_Molotov", None), ("Patch_Phoenix_MolotovFire", "damage"), ("Phoenix_E_FlareCurve", "flash"),
    # Brimstone (Sarge)
    ("Sarge_4_SmokeManager", None), ("Projectile_Sarge", None), ("Sarge_4_Smoke", "smoke"),
    ("Sarge_E_SpeedStim", "move"), ("Sarge_X_OrbitalStrike", "ult"), ("Patch_Sarge_Q_Molotov", "damage"),
    # Clove (Smonk): auch Smokes nach dem eigenen Tod (PDS) zählen
    ("Projectile_Smonk", None), ("Smonk_NewSmoke", "smoke"), ("Smonk_Q_DecayExplosion", "damage"),
    # Yoru (Stealth)
    ("Stealth_4_Decoy", "other"), ("Stealth_E_TeleporterMoving", "move"), ("Stealth_E_TeleporterStationary", "move"), ("Stealth_Q_BounceFlash", "flash"),
    # Waylay (Terra)
    ("Projectile_Terra", None), ("Terra_C_TimeSlowGrenade_Explosion", "slow"),
    ("Terra_E_RewindTime_RewindTarget", "move"), ("Terra_X_DelayedBeam", "ult"),
    # Sage (Thorne)
    ("Projectile_Thorne", None), ("Thorne_E_Wall_Segment", None), ("Thorne_E_Wall", "wall"), ("Thorne_4_SlowField", "slow"),
    # Reyna (Vampire)
    ("Projectile_Vampire", None), ("Vampire_4_NearsightAOE_Source", "flash"), ("Vampire_Q_Heal", "heal"),
    # Omen (Wraith): Paranoia hat nur das Projektil
    ("Wraith_Q_NearsightMissile_TrajectoryWarning", None), ("Projectile_Wraith_Q_NearsightMissile", "flash"),
    ("Projectile_Wraith_4_Smoke", None), ("Zone_Wraith_4_Smoke", "smoke"), ("Wraith_X_GlobalTeleport", "ult"),
    # Jett (Wushu)
    ("Projectile_Wushu", None), ("Wushu_4_SmokeZone", "smoke"),
]
# Spiel-Taste der geprüften Objekte (Slot wie bei valorant-api.com: Ability1 = Q, Ability2 = E, Grenade = C,
# Ultimate = X) -> echter, übersetzter Fähigkeitsname. Die internen Buchstaben im Objektnamen passen nicht zur Taste.
SLOTS = {
    "Patch_Aggrobot_C_ExplodeyPatch": "Grenade",
    "Aggrobot_SeekerNade": "Ability1",
    "DiscTurret_PowerWave": "Ability2",
    "Aggrobot_RollyPolly": "Ultimate",
    "BountyHunter_E_LoSReveal_Source": "Ability2",
    "BountyHunter_Tether_SphereExpansion": "Ability1",
    "BountyHunter_4_WolfHound": "Grenade",
    "BountyHunter_X_WaveForm": "Ultimate",
    "Breach_4_FusionBlast": "Grenade",
    "Breach_E_SweetSpotFissure": "Ability2",
    "Breach_Q_ThroughWalls_Flash": "Ability1",
    "Breach_X_Shockwave": "Ultimate",
    "Cashew_E_MapMissileMarker": "Ability2",
    "Cashew_Q_ShellShockGrenade": "Ability1",
    "Cashew_X_SegmentManager": "Ultimate",
    "Cashew_4_Spider": "Grenade",
    "Clay_Q_Explosion": "Ability1",
    "Clay_E_Boomba": "Grenade",
    "Clay_4_Projectile_Primary": "Ability2",
    "Clay_X_Rocket": "Ultimate",
    "Deadeye_E_Teleporter_Tether": "Ability2",
    "Deadeye_E_Trap": "Grenade",
    "Deadeye_E_Slow": "Grenade",
    "Gumshoe_4_TripWire": "Grenade",
    "Zone_Gumshoe_Q_Cage": "Ability1",
    "GumshoeTrackingDart": "Ability2",
    "Gumshoe_E_PossessableCamera": "Ability2",
    "Hunter_4_ExplosiveBolt_Explosion": "Ability1",
    "Hunter_E_Drone": "Grenade",
    "Hunter_Q_SonarBolt": "Ability2",
    "Iris_E_Smoke": "Ability2",
    "Thumper_Concuss": "Grenade",
    "Thumper_Heal": "Grenade",
    "Iris_X_SonicWave": "Ultimate",
    "Guide_E_HawkFlash_FlashSource": "Ability2",
    "Guide_Q_PossessableScout": "Ability1",
    "Guide_4_Heal_AOE": "Grenade",
    "Guide_X_Pack": "Ultimate",
    "Gumshoe_X_InterrogateHat": "Ultimate",
    "Paprika_Q_RedirectFlash": "Ability1",
    "Paprika_E_RedirectPullArea": "Ability2",
    "Paprika_4_PullBlast": "Grenade",
    "Projectile_Sequoia_Q_FragileMissile": "Ability1",
    "Sequoia_E_Shield": "Ability2",
    "Sequoia_4_MovingCover": "Grenade",
    "Sequoia_X_LineCapture": "Ultimate",
    "Sprinter_Q_ElectricSphere": "Ability1",
    "Sprinter_4_Tunnel": "Grenade",
    "Killjoy_4_BeeSwarm_Damage": "Grenade",
    "Killjoy_X_Bomb": "Ultimate",
    "Killjoy_E_Turret": "Ability2",
    "Killjoy_Q_StealthAlarmbot": "Ability1",
    "Mage_Q_WallManager": "Ability1",
    "Mage_E_WorldSmoke": "Ability2",
    "Mage_4_SplashGrenade": "Grenade",
    "Mage_X_TidalWave": "Ultimate",
    "Nox_BarbedWire": "Grenade",
    "Nox_StealthingTrap_Flash": "Ability2",
    "Nox_WallTrap": "Ability1",
    "Nox_Wall": "Ability1",
    "Nox_DisarmPulse": "Ultimate",
    "Paprika_X_LevitateZone": "Ultimate",
    "Phoenix_Q_FlameWallManager": "Grenade",
    "Phoenix_X_ResTarget": "Ultimate",
    "Patch_Phoenix_MolotovFire": "Ability2",
    "Phoenix_E_FlareCurve": "Ability1",
    "Sarge_4_Smoke": "Ability2",
    "Sarge_E_SpeedStim": "Grenade",
    "Sarge_X_OrbitalStrike": "Ultimate",
    "Patch_Sarge_Q_Molotov": "Ability1",
    "Smonk_NewSmoke": "Ability2",
    "Smonk_Q_DecayExplosion": "Ability1",
    "Stealth_4_Decoy": "Grenade",
    "Stealth_E_TeleporterMoving": "Ability2",
    "Stealth_E_TeleporterStationary": "Ability2",
    "Stealth_Q_BounceFlash": "Ability1",
    "Terra_C_TimeSlowGrenade_Explosion": "Grenade",
    "Terra_E_RewindTime_RewindTarget": "Ability2",
    "Terra_X_DelayedBeam": "Ultimate",
    "Thorne_E_Wall": "Grenade",
    "Thorne_4_SlowField": "Ability1",
    "Vampire_4_NearsightAOE_Source": "Grenade",
    "Vampire_Q_Heal": "Ability1",
    "Projectile_Wraith_Q_NearsightMissile": "Ability1",
    "Zone_Wraith_4_Smoke": "Ability2",
    "Wraith_X_GlobalTeleport": "Ultimate",
    "Wushu_4_SmokeZone": "Grenade",
}
KNOWN_CODES = {"AggroBot", "BountyHunter", "Breach", "Cashew", "Clay", "Deadeye", "Guide", "Gumshoe", "Hunter", "Iris",
               "Killjoy", "Mage", "Nox", "Paprika", "Phoenix", "Sarge", "Smonk", "Stealth", "Terra", "Thorne",
               "Vampire", "Wraith", "Wushu", "Sequoia", "Sprinter"}

# Rückfall für Agenten ohne geprüfte Tabelle (Astra, Viper, KAY/O, Deadlock, Veto …)
SKIP = ("Manager_", "Segment", "Reclaim", "TrajectoryWarning", "ForObservers", "SonarPing", "RedirectPullArea",
        "Chunk", "Shockwave", "Secondary", "Spawner", "_Dart_", "Arming", "Proxy")
PROJECTILE_OK = ("Flash", "Flare", "Nearsight", "Rocket")
RULES = [
    ("trap", ("WallTrap", "BarbedWire", "Trap", "Turret", "Alarmbot", "RemoteBees", "Tripwire")),
    ("ult", ("_X_",)),
    ("smoke", ("Smoke", "Cage")),
    ("flash", ("Flash", "Flare", "Nearsight", "Concuss", "Fissure", "Blind", "Stun", "Tether", "Suppress")),
    ("wall", ("Wall",)),
    ("heal", ("Heal",)),
    ("recon", ("Sonar", "Reveal", "Drone", "Recon", "Camera", "Dog", "Spider", "Wolf")),
    ("slow", ("Slow",)),
    ("move", ("Teleport", "Dash", "Rewind", "Decoy", "Stim", "Blink")),
    ("damage", ("Molotov", "Explosive", "Explosion", "Damage", "Grenade", "Snakebite", "Acid", "Mortar")),
]
# Objekte, deren Startposition der Ort des Werfers ist (Projektile, losgeschickte Pawns), nicht der Wirkort
CASTER_POS = ("Projectile_", "Drone", "WolfHound", "SeekerNade", "Boomba", "Spider", "Decoy", "RollyPolly",
              "PossessableScout", "Guide_X_Pack", "Sequoia_E_Shield")
# Kategorien mit Wirkungsprüfung: (Zeitfenster s nach dem Einsatz, Radius in Einheiten); None = Standzeit
RATED = {"flash": (4.0, 2500), "recon": (7.0, 2500), "damage": (6.0, 1200), "slow": (6.0, 1500),
         "trap": (None, 1500)}
SMOKE_RADIUS = {"Gumshoe": 375, "Sarge": 415, "Wraith": 410, "Iris": 400, "Mage": 450, "Smonk": 425, "Wushu": 335,
                "Rift": 475, "Pandemic": 450}
DEFAULT_RADIUS = 420

_CODE_RE = re.compile(r"/Game/Characters/([^/]+)/")


def classify(name: str, code: str = "") -> str | None:
    """Kategorie eines Fähigkeiten-Objekts oder None (kein eigener Einsatz).

    Erst die geprüfte Tabelle, dann Stichworte. Schreibweisen variieren (TripWire/Tripwire) -> ohne Groß/klein."""
    if not name.startswith(PREFIXES):
        return None
    low = name.lower()
    for key, cat in KNOWN:
        if key.lower() in low:
            return cat
    if code in KNOWN_CODES:
        return "other"          # bekannter Agent, aber unbekanntes Objekt: zeigen, nicht falsch einordnen
    if any(k.lower() in low for k in SKIP):
        return None
    if name.startswith("Projectile_") and not any(k.lower() in low for k in PROJECTILE_OK):
        return None
    for cat, keys in RULES:
        if any(k.lower() in low for k in keys):
            return cat
    return "other"


def slot_of(name: str) -> str | None:
    low = name.lower()
    for key, slot in SLOTS.items():
        if key.lower() in low:
            return slot
    return "Ultimate" if "_x_" in low else None


def at_caster(name: str) -> bool:
    return any(k.lower() in name.lower() for k in CASTER_POS)


def pretty(name: str, code: str) -> str:
    """GameObject_Iris_E_Smoke_C -> 'E Smoke' (lesbarer Kurzname für Listen/Tooltips)."""
    n = name
    for p in PREFIXES:
        if n.startswith(p):
            n = n[len(p):]
    n = re.sub(r"_C$", "", n).replace(code + "_", "").replace("_Production", "").replace("NEW", "")
    n = re.sub(r"^(\d)_", r"\1 ", n)
    return n.replace("_", " ").strip()


# ============================================================================ 1. Extraktion
def extract(path: str) -> dict:
    from .replay import ReplayFile
    from .ue_replay import ActorTracker

    rf = ReplayFile(path)
    tracker = ActorTracker(lambda n: n.startswith(("Ability_", "Projectile_")) or n.startswith(PREFIXES),
                           want_props=())
    updates: dict[int, list[float]] = defaultdict(list)

    def on_bunch(act, _d):
        # Fähigkeiten-Objekte der Spieler bekommen beim Einsatz ein Update -> Werfer erkennbar
        if act["archetype"].startswith("Ability_"):
            updates[id(act)].append(tracker.time)
    tracker._read_blocks = on_bunch
    for _s, _e, data in rf.stream_blocks():
        tracker.feed_block(data)
    tracker.finish()
    end_time = tracker.time

    abilities = []   # Fähigkeiten-Objekte je Spieler: entstehen im Spawn seines Teams
    for a in tracker.actors:
        if a["archetype"].startswith("Ability_") and a["loc"]:
            m = _CODE_RE.search(a["path"]) or re.match(r"Ability_([A-Za-z]+)_", a["archetype"])
            code = m.group(1) if m else ""
            abilities.append({"id": len(abilities), "code": code, "t": round(a["t"], 2),
                              "x": round(a["loc"][0]), "y": round(a["loc"][1]),
                              "_upd": updates.get(id(a), [])})

    events = rf.events()
    starts = [e["time_ms"] / 1000 for e in events if e["type"] == "round_start"]
    deaths = [e["time_ms"] / 1000 for e in events if e["type"] == "death"]
    plants = [e["time_ms"] / 1000 for e in events if e["type"] == "plant"]

    raw = []
    projectiles = defaultdict(list)   # Codename -> [(Startzeit, Endzeit)]
    for a in tracker.actors:
        if a["archetype"].startswith("Ability_"):
            continue
        m = _CODE_RE.search(a["path"])
        if not m or not a["loc"]:
            continue
        code = m.group(1)
        if a["archetype"].startswith("Projectile_") and a["closed"] is not None:
            projectiles[code].append((a["t"], a["closed"]))
        cat = classify(a["archetype"], code)
        if cat is None or a["t"] < 1.0:   # vorbereitete Objekte vom Matchstart sind keine Einsätze
            continue
        end = a["closed"] if a["closed"] is not None else end_time
        raw.append({"t": round(a["t"], 2), "end": round(end, 2), "code": code, "cat": cat,
                    "name": pretty(a["archetype"], code), "obj": a["archetype"], "cast": at_caster(a["archetype"]),
                    "slot": slot_of(a["archetype"]),
                    "x": round(a["loc"][0], 1), "y": round(a["loc"][1], 1), "z": round(a["loc"][2], 1)})
    raw.sort(key=lambda u: u["t"])

    # Stolperdrähte bestehen aus zwei Ankern (…_SecondWire): als Linie zusammenführen
    seconds = [u for u in raw if "secondwire" in u["obj"].lower()]
    raw = [u for u in raw if "secondwire" not in u["obj"].lower()]
    for sw in seconds:
        mate = next((u for u in raw if u["code"] == sw["code"] and "wire" in u["obj"].lower()
                     and abs(u["t"] - sw["t"]) < 0.1 and "x2" not in u), None)
        if mate:
            mate["x1"], mate["y1"], mate["x2"], mate["y2"] = mate["x"], mate["y"], sw["x"], sw["y"]
            mate["x"], mate["y"] = round((mate["x"] + sw["x"]) / 2, 1), round((mate["y"] + sw["y"]) / 2, 1)

    # Mehrere Objekte einer Nutzung (Phoenix-Flash links/rechts, Wandsegmente) zusammenfassen
    util = []
    for u in raw:
        dup = None
        for prev in reversed(util[-12:]):
            if u["t"] - prev["t"] > 1.0:
                break
            # Neons Relay Bolt explodiert zweimal kurz nacheinander an verschiedenen Stellen
            reach = 1500 if "ElectricSphere" in u["obj"] else 600
            if prev["obj"] == u["obj"] and \
                    math.hypot(prev["x"] - u["x"], prev["y"] - u["y"]) < reach:
                dup = prev
                break
        if dup:
            dup["end"] = max(dup["end"], u["end"])
        else:
            util.append(u)

    # Werfer-Objekt bestimmen: Update am Fähigkeiten-Objekt desselben Agents im selben Moment
    by_code = defaultdict(list)
    for ab in abilities:
        by_code[ab["code"]].append(ab)
    def caster(code, t):
        best, best_dt = None, 0.25
        for ab in by_code.get(code, []):
            i = bisect.bisect_left(ab["_upd"], t - best_dt)
            for tu in ab["_upd"][i:i + 3]:
                dt = abs(tu - t)
                if dt < best_dt:
                    best, best_dt = ab["id"], dt
        return best

    for u in util:
        u["ab"] = caster(u["code"], u["t"])
        if u["ab"] is None:
            # Effekt entsteht beim Aufschlag eines Projektils -> dessen Abwurfzeit nehmen
            cands = [p for p in projectiles.get(u["code"], []) if abs(p[1] - u["t"]) < 0.3 and p[0] <= u["t"]]
            for start, _end in sorted(cands, key=lambda p: abs(p[1] - u["t"])):
                u["ab"] = caster(u["code"], start)
                if u["ab"] is not None:
                    break
    for ab in abilities:
        del ab["_upd"]

    loadouts = rf.player_characters()
    return {"v": VERSION, "match_id": rf.match_id, "recorded_at": rf.recorded_at.isoformat(), "map": rf.map_id,
            "length": round(end_time, 1), "round_starts": [round(s, 2) for s in starts],
            "deaths": [round(d, 2) for d in deaths], "plants": [round(p, 2) for p in plants],
            "players": loadouts, "abilities": abilities, "util": util}


# ============================================================================ 2. Bewertung
def _seg_hits_circle(p, q, c, r) -> bool:
    px, py = p
    qx, qy = q
    cx, cy = c
    dx, dy = qx - px, qy - py
    ll = dx * dx + dy * dy
    if ll == 0:
        return math.hypot(px - cx, py - cy) < r
    t = max(0.0, min(1.0, ((cx - px) * dx + (cy - py) * dy) / ll))
    return math.hypot(px + t * dx - cx, py + t * dy - cy) < r


def _round_index(starts: list[float], t: float) -> int:
    idx = 0
    for i, s in enumerate(starts):
        if t >= s:
            idx = i
    return idx


def _all_kills(md: dict) -> list[dict]:
    out = []
    for i, rnd in enumerate(md.get("roundResults") or []):
        n = rnd.get("roundNum", i)
        for ps in rnd.get("playerStats") or []:
            for k in ps.get("kills") or []:
                kk = dict(k)
                kk["_round"] = n
                out.append(kk)
    out.sort(key=lambda k: (k["_round"], k.get("roundTime", 0)))
    return out


def _calibrate(rep: dict, kills: list[dict]) -> dict[int, float]:
    """Versatz Replay-Zeit <-> roundTime der Riot-API je Runde (über die Todeszeitpunkte)."""
    starts = rep["round_starts"]
    by_round = defaultdict(list)
    for d in rep["deaths"]:
        by_round[_round_index(starts, d)].append(d)
    k_round = defaultdict(list)
    for k in kills:
        k_round[k["_round"]].append(k.get("roundTime", 0) / 1000)
    offsets = {}
    for r, ds in by_round.items():
        ks = sorted(k_round.get(r, []))
        ds = sorted(ds)
        n = min(len(ds), len(ks))
        if n:
            offsets[r] = median(ds[i] - starts[r] - ks[i] for i in range(n))
    default = median(offsets.values()) if offsets else 30.0
    return defaultdict(lambda: default, offsets)


def evaluate(rep: dict, md: dict, me: str, agent_code_of: dict) -> dict:
    """Bewertet die Utility eines Matches. agent_code_of: characterId (lower) -> Codename."""
    players = {p["subject"]: p for p in md.get("players", [])}
    if me not in players:
        return {}
    my_team = players[me].get("teamId")
    code_owner = defaultdict(list)  # Codename -> [(subject, team)]
    for sub, p in players.items():
        code = agent_code_of.get((p.get("characterId") or "").lower())
        if code:
            code_owner[code].append((sub, p.get("teamId")))
    my_code = agent_code_of.get((players[me].get("characterId") or "").lower())

    kills = _all_kills(md)
    offs = _calibrate(rep, kills)
    starts = rep["round_starts"] or [0.0]
    rounds = md.get("roundResults") or []
    n_rounds = len(rounds)

    # Kills auf die Replay-Zeitachse legen
    snaps = []
    for k in kills:
        r = k["_round"]
        if r >= len(starts):
            continue
        t = starts[r] + offs[r] + k.get("roundTime", 0) / 1000
        locs = {pl["subject"]: (pl["location"]["x"], pl["location"]["y"])
                for pl in k.get("playerLocations") or [] if pl.get("location")}
        vl = k.get("victimLocation")
        if vl:
            locs[k["victim"]] = (vl["x"], vl["y"])
        snaps.append({"t": t, "round": r, "rt": k.get("roundTime", 0) / 1000, "killer": k.get("killer"),
                      "victim": k.get("victim"), "locs": locs})
    first_kill_rt = {}
    for s in snaps:
        first_kill_rt.setdefault(s["round"], s["rt"])
    plant_rt = {}
    for i, rnd in enumerate(rounds):
        if rnd.get("plantRoundTime"):
            plant_rt[rnd.get("roundNum", i)] = rnd["plantRoundTime"] / 1000

    def team_of(sub):
        return players.get(sub, {}).get("teamId")

    # Team eines Fähigkeiten-Objekts: es entsteht im Spawn seines Teams. Vergleich mit Objekten
    # von Agents, die nur ein Team spielt und die im selben Moment entstanden sind.
    abil = {a["id"]: a for a in rep.get("abilities", [])}

    def ability_team(ab_id):
        a = abil.get(ab_id)
        if not a:
            return None
        best, best_d = None, 2500.0
        for b in abil.values():
            owners = code_owner.get(b["code"], [])
            if len(owners) != 1 or abs(b["t"] - a["t"]) > 10:
                continue
            d = math.hypot(a["x"] - b["x"], a["y"] - b["y"])
            if d < best_d:
                best, best_d = owners[0][1], d
        return best

    # Welcher der beiden Spawns gehört in Runde 1 den Angreifern? (für die Bewertung der Smoke-Kanten)
    attack_spawn = None
    if rep.get("spawns"):
        vote = 0
        for a in rep.get("abilities", []):
            owners = code_owner.get(a["code"], [])
            if a["t"] < 30 and len(owners) == 1:
                near = min((0, 1), key=lambda i: math.dist((a["x"], a["y"]), rep["spawns"][i]))
                vote += 1 if (owners[0][1] == attacking_team(0)) == (near == 0) else -1
        attack_spawn = None if not vote else 0 if vote > 0 else 1

    items = []
    mirror_skipped = 0
    for u in rep["util"]:
        owners = code_owner.get(u["code"], [])
        if len(owners) > 1:      # Spiegel-Pick: über das Fähigkeiten-Objekt des Werfers auflösen
            could_be_me = any(o[0] == me for o in owners)
            t = ability_team(u.get("ab"))
            owners = [o for o in owners if o[1] == t] if t else []
            if len(owners) != 1:
                mirror_skipped += could_be_me
                continue
        if len(owners) != 1:
            continue
        owner, team = owners[0]
        r = _round_index(starts, u["t"])
        if r >= n_rounds:
            continue
        rt = u["t"] - starts[r] - offs[r]
        side = "attack" if attacking_team(r) == team else "defense"
        it = {"t": u["t"], "end": u["end"], "round": r, "rt": round(rt, 1), "dur": round(u["end"] - u["t"], 1),
              "code": u["code"], "cat": u["cat"], "name": u["name"], "x": u["x"], "y": u["y"],
              "cast": u.get("cast"), "buy": rt < 0, "slot": u.get("slot"), "x1": u.get("x1"), "y1": u.get("y1"), "x2": u.get("x2"), "y2": u.get("y2"),
              "owner": owner, "mine": owner == me, "ally": team == my_team, "side": side,
              "post_plant": r in plant_rt and rt > plant_rt[r]}
        if u["cat"] == "smoke":
            _rate_smoke(it, snaps, team, team_of, SMOKE_RADIUS.get(u["code"], DEFAULT_RADIUS))
            # Nach dem Plant sind die Laufwege andere, dann ist "eigene Seite" nicht mehr eindeutig
            if u.get("edge") and attack_spawn is not None and not it["post_plant"]:
                e = u["edge"][attack_spawn if side == "attack" else 1 - attack_spawn]
                if e:
                    it.update(edge=e["edge"], fix=e.get("fix"), shift=e.get("shift"))
        elif u["cat"] in RATED:
            window, radius = RATED[u["cat"]]
            if window is None:                    # Fallen: solange sie stehen (höchstens 60 s)
                window = min(60.0, max(3.0, it["dur"]))
            _rate_support(it, snaps, team, team_of, window=window, radius=radius)
        items.append(it)
    return {"items": items, "rounds": n_rounds, "mirror_skipped": mirror_skipped, "my_team": my_team, "my_code": my_code,
            "first_kill_rt": first_kill_rt, "plant_rt": plant_rt, "map": (md.get("matchInfo") or {}).get("mapId"),
            "won": [rnd.get("winningTeam") == my_team for rnd in rounds]}


def _rate_smoke(it, snaps, team, team_of, radius):
    c = (it["x"], it["y"])
    it["radius"] = radius
    active = [s for s in snaps if it["t"] <= s["t"] <= it["end"]]
    nearby = [s for s in snaps if it["t"] - 5 <= s["t"] <= it["end"] + 5 and s["round"] == it["round"]]
    blocked = pairs = 0
    pos = []
    for s in nearby:
        allies = [p for sub, p in s["locs"].items() if team_of(sub) == team]
        enemies = [p for sub, p in s["locs"].items() if team_of(sub) != team]
        if not allies or not enemies:
            continue
        d_a = min(math.hypot(p[0] - c[0], p[1] - c[1]) for p in allies)
        d_e = min(math.hypot(p[0] - c[0], p[1] - c[1]) for p in enemies)
        pos.append(d_a / max(1.0, d_a + d_e))
        if s in active:
            for a in allies:
                for e in enemies:
                    pairs += 1
                    blocked += _seg_hits_circle(a, e, c, radius)
    thru_death = thru_kill = won = lost = 0
    for s in active:
        kl, vl = s["locs"].get(s["killer"]), s["locs"].get(s["victim"])
        if not vl:
            continue
        ally_kill = team_of(s["killer"]) == team
        if kl and _seg_hits_circle(kl, vl, c, radius * 0.9):
            if ally_kill:
                thru_kill += 1
            else:
                thru_death += 1
        if math.hypot(vl[0] - c[0], vl[1] - c[1]) < radius * 3:
            if ally_kill:
                won += 1
            else:
                lost += 1
    it.update({"blocked": blocked, "pairs": pairs, "thru_death": thru_death, "thru_kill": thru_kill,
               "won": won, "lost": lost, "pos": round(sum(pos) / len(pos), 2) if pos else None})
    if it["pos"] is None:
        it["verdict"] = "nocontact"
    elif it["pos"] < 0.33:
        it["verdict"] = "own"
    elif it["pos"] > 0.8:
        it["verdict"] = "deep"
    else:
        it["verdict"] = "between"


def _rate_support(it, snaps, team, team_of, window, radius=2500):
    """Hat das Team kurz nach der Fähigkeit in ihrer Nähe einen Kill gemacht?"""
    c = (it["x"], it["y"])
    conv = lost = 0
    for s in snaps:
        if not (it["t"] <= s["t"] <= it["t"] + window) or s["round"] != it["round"]:
            continue
        vl = s["locs"].get(s["victim"])
        if not vl or math.hypot(vl[0] - c[0], vl[1] - c[1]) > radius:
            continue
        if team_of(s["killer"]) == team:
            conv += 1
        else:
            lost += 1
    it["conv"], it["lost_after"] = conv, lost
    it["verdict"] = "used" if conv else ("traded" if lost else "nocontact")


# ============================================================================ 3. Zusammenfassung
def summarize(evals: list[dict], lang: str = "de") -> dict:
    """Fasst mehrere bewertete Matches zur eigenen Utility zusammen (+ Hinweise)."""
    def T(key, **kw):
        return tr(lang, key, **kw)

    def N(x, dec=0):
        return nf(lang, x, dec)

    mine = [it for ev in evals for it in ev["items"] if it["mine"]]
    rounds = sum(ev["rounds"] for ev in evals)
    by_cat = Counter(it["cat"] for it in mine)
    per_round = {c: round(by_cat[c] / rounds, 2) if rounds else 0 for c in CATEGORIES if by_cat[c]}

    used_rounds = {(i, it["round"]) for i, ev in enumerate(evals) for it in ev["items"] if it["mine"]}
    no_util_rounds = rounds - len(used_rounds)

    smokes = [it for it in mine if it["cat"] == "smoke"]
    verdicts = Counter(it["verdict"] for it in smokes)
    with_contact = [s for s in smokes if s["verdict"] != "nocontact"]
    smoke = None
    if smokes:
        def share(v):
            return round(100 * verdicts[v] / len(with_contact)) if with_contact else 0
        won = sum(s["won"] for s in smokes)
        lost = sum(s["lost"] for s in smokes)
        late = 0
        rounds_with_smoke = defaultdict(list)
        for i, ev in enumerate(evals):
            for it in ev["items"]:
                if it["mine"] and it["cat"] == "smoke":
                    rounds_with_smoke[(i, it["round"])].append(it)
        for (i, r), its in rounds_with_smoke.items():
            fk = evals[i]["first_kill_rt"].get(r)
            first = min(x["rt"] for x in its)
            if fk is not None and first > fk:
                late += 1
        smoke = {"n": len(smokes), "per_round": round(len(smokes) / rounds, 2) if rounds else 0,
                 "between": share("between"), "own": share("own"), "deep": share("deep"),
                 "nocontact": round(100 * verdicts["nocontact"] / len(smokes)),
                 "won": won, "lost": lost, "fight_rate": round(100 * won / (won + lost)) if won + lost else None,
                 "thru_death": sum(s["thru_death"] for s in smokes),
                 "thru_kill": sum(s["thru_kill"] for s in smokes),
                 "blocked": sum(s["blocked"] for s in smokes),
                 "median_rt": round(median(s["rt"] for s in smokes), 1),
                 "late_rounds": late, "smoke_rounds": len(rounds_with_smoke),
                 "post_plant": sum(1 for s in smokes if s["post_plant"]),
                 "flush": sum(1 for s in smokes if s.get("edge") == "flush"),
                 "bulge": sum(1 for s in smokes if s.get("edge") == "bulge"),
                 "median_dur": round(median(s["dur"] for s in smokes), 1)}

    # Wirkung je Kategorie (Kill deines Teams kurz danach in der Nähe)
    impact = {}
    for cat in RATED:
        its = [it for it in mine if it["cat"] == cat]
        if its:
            used = sum(1 for it in its if it.get("verdict") == "used")
            impact[cat] = {"n": len(its), "used": used, "rate": round(100 * used / len(its)),
                           "per_round": round(len(its) / rounds, 2) if rounds else 0,
                           "median_rt": round(median(it["rt"] for it in its), 1)}

    # ---------------------------------------------------------------- Hinweise
    tips = []
    if smoke:
        if with_contact and smoke["own"] >= 30:
            tips.append({"tone": "bad", "title": T("Smokes zu nah am eigenen Team"),
                         "text": T("{p} % deiner Smokes mit Gegnerkontakt lagen näher an deinem Team als am Gegner. "
                                   "So kann der Gegner bis an den Smoke vorrücken und bekommt Raum geschenkt – "
                                   "setz sie weiter in Richtung der gegnerischen Positionen.", p=smoke["own"])})
        elif with_contact and smoke["between"] >= 55:
            tips.append({"tone": "good", "title": T("Smokes trennen die Teams sauber"),
                         "text": T("{p} % deiner Smokes lagen zwischen deinem Team und dem Gegner – "
                                   "genau dort nehmen sie Sichtlinien weg.", p=smoke["between"])})
        doors = smoke["flush"] + smoke["bulge"]
        if smoke["bulge"] >= 2 and smoke["bulge"] / doors >= 0.35:
            shift = median(s["shift"] for s in smokes if s.get("edge") == "bulge")
            tips.append({"tone": "bad", "title": T("Smokes ragen aus dem Durchgang"),
                         "text": T("{n} von {d} Smokes in Durchgängen ragen auf deiner Seite heraus. Der Gegner kann sich im "
                                   "Rauch bewegen und aus verschiedenen Winkeln kommen. Setz sie etwas weiter zum Gegner "
                                   "(meist rund {m} m), sodass der Rand auf deiner Seite bündig mit den Kanten abschließt.",
                                   n=smoke["bulge"], d=doors, m=N(shift / 100, 1))})
        elif doors >= 4 and smoke["flush"] / doors >= 0.75:
            tips.append({"tone": "good", "title": T("Smokes schließen bündig ab"),
                         "text": T("{n} von {d} Smokes in Durchgängen schließen mit den Kanten ab. Der Gegner kommt nur "
                                   "durch die Öffnung, und du kannst vorzielen.", n=smoke["flush"], d=doors)})
        if smoke["thru_death"] >= 2:
            tips.append({"tone": "bad", "title": T("Tode durch eigene Smokes"),
                         "text": T("{n}× hat der Gegner einen Mitspieler durch einen deiner aktiven Smokes hindurch "
                                   "getötet. Entweder wird in den Smoke gespielt oder er steht so, dass der Gegner "
                                   "ihn sicher durchschießen kann.", n=smoke["thru_death"])})
        if smoke["fight_rate"] is not None and smoke["won"] + smoke["lost"] >= 5:
            tone = "good" if smoke["fight_rate"] >= 55 else ("bad" if smoke["fight_rate"] < 45 else "neutral")
            tips.append({"tone": tone, "title": T("Kämpfe an deinen Smokes"),
                         "text": T("Während deine Smokes standen, gingen {w} von {n} Duellen in ihrer Nähe an dein "
                                   "Team ({p} %).", w=smoke["won"], n=smoke["won"] + smoke["lost"], p=smoke["fight_rate"])})
        if smoke["smoke_rounds"] >= 4 and smoke["late_rounds"] / smoke["smoke_rounds"] >= 0.4:
            tips.append({"tone": "bad", "title": T("Smokes kommen oft zu spät"),
                         "text": T("In {a} von {b} Runden lag dein erster Smoke erst nach dem ersten Kill der Runde. "
                                   "Smokes wirken am stärksten, bevor das erste Duell fällt.",
                                   a=smoke["late_rounds"], b=smoke["smoke_rounds"])})
        if smoke["nocontact"] >= 50 and smoke["n"] >= 6:
            tips.append({"tone": "neutral", "title": T("Viele Smokes ohne Gefecht"),
                         "text": T("Bei {p} % deiner Smokes gab es in ihrer Standzeit keinen Kill in der Runde. "
                                   "Das kann gewollt sein (Default, Zeit ziehen), oft sind sie aber zu früh weg.",
                                   p=smoke["nocontact"])})
        if smoke["post_plant"]:
            tips.append({"tone": "good", "title": T("Smokes im Post-Plant"),
                         "text": T("{n} Smokes hast du nach dem Plant gesetzt – gut, um den Defuse zu verzögern.",
                                   n=smoke["post_plant"])})
    im = impact.get("flash")
    if im and im["n"] >= 5:
        tone = "good" if im["rate"] >= 35 else ("bad" if im["rate"] < 20 else "neutral")
        tips.append({"tone": tone, "title": T("Flashes und Concussions"),
                     "text": T("Nach {p} % deiner Flashes und Concussions hat dein Team innerhalb von 4 Sekunden in der "
                               "Nähe einen Kill gemacht ({u} von {n}). Wirf sie, wenn ein Mitspieler direkt nachrücken "
                               "kann – oder peek selbst hinterher.", p=im["rate"], u=im["used"], n=im["n"])})
    im = impact.get("recon")
    if im and im["n"] >= 5:
        tone = "good" if im["rate"] >= 30 else ("bad" if im["rate"] < 15 else "neutral")
        tips.append({"tone": tone, "title": T("Aufklärung"),
                     "text": T("Nach {p} % deiner Aufklärung hat dein Team kurz danach in der Nähe einen Kill gemacht "
                               "({u} von {n}). Info wirkt am meisten, wenn dein Team sie sofort ausspielt.",
                               p=im["rate"], u=im["used"], n=im["n"])})
    im = impact.get("trap")
    if im and im["n"] >= 6:
        if im["rate"] < 15:
            tips.append({"tone": "bad", "title": T("Fallen bringen wenig"),
                         "text": T("Nur bei {p} % deiner Fallen und Kameras fiel während ihrer Standzeit in der Nähe ein "
                                   "Gegner. Wechsle die Positionen – Gegner kennen Standard-Spots schnell.", p=im["rate"])})
        elif im["rate"] >= 35:
            tips.append({"tone": "good", "title": T("Fallen an guten Stellen"),
                         "text": T("Bei {p} % deiner Fallen und Kameras fiel in ihrer Nähe ein Gegner – die Positionen "
                                   "passen.", p=im["rate"])})
    im = impact.get("damage")
    if im and im["n"] >= 5 and im["rate"] >= 35:
        tips.append({"tone": "good", "title": T("Schadens-Utility sitzt"),
                     "text": T("Nach {p} % deiner Mollys, Granaten und Pfeile fiel kurz danach in der Nähe ein Gegner.",
                               p=im["rate"])})
    if rounds and no_util_rounds / rounds >= 0.25:
        tips.append({"tone": "bad", "title": T("Runden ohne Utility"),
                     "text": T("In {n} von {r} Runden ({p} %) hast du keine Fähigkeit eingesetzt.",
                               n=no_util_rounds, r=rounds, p=round(100 * no_util_rounds / rounds))})
    return {"matches": len(evals), "rounds": rounds, "per_round": per_round, "by_cat": dict(by_cat),
            "no_util_rounds": no_util_rounds, "smoke": smoke, "impact": impact, "tips": tips,
            "median_text": T("Median {s} s nach Rundenbeginn", s=N(smoke["median_rt"], 1)) if smoke else ""}


if __name__ == "__main__":
    # python -m valoscope.utility <datei.vrf>  -> Überblick, was im Replay erkannt wurde
    import json
    import sys
    rep = extract(sys.argv[1])
    cnt = Counter((u["code"], u["cat"]) for u in rep["util"])
    print(f"Match {rep['match_id']}  Map {rep['map']}  Runden {len(rep['round_starts'])}  Utility {len(rep['util'])}")
    for (code, cat), n in sorted(cnt.items()):
        print(f"  {CODENAMES.get(code, code):10s} {cat:7s} {n:4d}")
    if "--json" in sys.argv:
        print(json.dumps(rep, indent=1)[:5000])
