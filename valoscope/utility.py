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

VERSION = 12  # bei Änderungen an der Extraktion hochzählen -> Cache wird neu aufgebaut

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
# Projektile, die nicht beim Spieler starten (aus Geräten, Wänden oder als Folge eines anderen Projektils)
NOT_THROWN = ("Secondary", "OrbSpawner", "Zamboni", "Expansion", "ThroughWall", "FusionBlast", "ForObservers")
# Kategorien mit Wirkungsprüfung: (Zeitfenster s nach dem Einsatz, Radius in Einheiten); None = Standzeit
RATED = {"flash": (4.0, 2500), "recon": (7.0, 2500), "damage": (6.0, 1200), "slow": (6.0, 1500),
         "trap": (None, 1500)}
SMOKE_RADIUS = {"Gumshoe": 375, "Sarge": 415, "Wraith": 410, "Iris": 400, "Mage": 450, "Smonk": 425, "Wushu": 335,
                "Rift": 475, "Pandemic": 450}
DEFAULT_RADIUS = 420

# Eigene Zeitfenster je Fähigkeit: Sekunden ab Entstehen des Objekts, in denen sie wirkt, plus kurze Reaktionszeit
# (Wirkdauern aus dem Riot-Wiki, Stand 13.11, abgeglichen mit den Objekt-Laufzeiten aus Replays)
WINDOWS = {
    ("Breach", "Ability1"): 3.5, ("Breach", "Ability2"): 4.3, ("Phoenix", "Ability2"): 2.8, ("Stealth", "Ability1"): 2.8,
    ("Guide", "Ability2"): 3.0, ("Guide", "Ability1"): 6.5, ("Grenadier", "Ability1"): 3.5, ("Wraith", "Ability1"): 4.0,
    ("Vampire", "Grenade"): 3.0, ("Sprinter", "Ability1"): 4.0, ("Iris", "Grenade"): 6.0, ("Cashew", "Ability1"): 4.0,
    ("AggroBot", "Ability1"): 7.0, ("AggroBot", "Ability2"): 4.5, ("Paprika", "Ability1"): 4.5, ("Paprika", "Ability2"): 4.0,
    ("Mage", "Grenade"): 3.0, ("Sequoia", "Ability1"): 5.0, ("BountyHunter", "Ability1"): 5.0,
    ("Hunter", "Ability2"): 6.0, ("Hunter", "Grenade"): 9.0, ("BountyHunter", "Ability2"): 6.0,
    ("BountyHunter", "Grenade"): 6.0, ("Cashew", "Grenade"): 8.0, ("Terra", "Grenade"): 3.6,
}
# Abklingzeit in s (Riot-Wiki, 13.11): Fähigkeiten, die sich in der Runde wieder aufladen
RECHARGE = {("Hunter", "Ability2"): 50, ("BountyHunter", "Ability2"): 50, ("Breach", "Ability2"): 50,
            ("Grenadier", "Ability2"): 50, ("Cable", "Ability2"): 50, ("Wraith", "Ability2"): 40,
            ("Smonk", "Ability2"): 40, ("Mage", "Ability2"): 30}
# Wächter, deren Fallen beim Auslösen ein geprüftes Signal im Replay hinterlassen
TRAPPERS = {"Killjoy", "Gumshoe", "Deadeye", "Nox"}
TRAP_ACTORS = ("Gumshoe_4_TripWire_C", "Killjoy_Q_StealthAlarmbot", "Deadeye_E_Trap", "Nox_WallTrap", "Nox_BarbedWire_C",
               "Nox_StealthingTrap_Flash")
EARLY_GONE = 12.0    # Smoke weg, dann binnen so vielen Sekunden der erste Kampf an derselben Stelle
SPOT_RADIUS = 300    # 3 m: gilt als dieselbe Stelle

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
def trap_signals(name: str, t0: float, end: float, ups: list[float], deaths: list[float]) -> list[float]:
    """Zeitpunkte, zu denen eine Falle ausgelöst oder zerstört wurde.

    Stirbt der Besitzer, schaltet das Spiel seine Geräte binnen 0,01 s ab: Updates direkt nach einem Tod zählen nicht.
    Updates im Moment des Verschwindens zählen auch nicht (Einsammeln und Rundenende sehen genauso aus)."""
    def ok(t):
        i = bisect.bisect_right(deaths, t + 0.02)
        return t - t0 > 3.0 and end - t > 0.1 and not (i and t - deaths[i - 1] < 0.04)
    if "StealthAlarmbot" in name:      # sendet jede Sekunde ein Lebenszeichen; beim Losrollen viele kurz nacheinander
        last = [t for t in ups if ok(t) and end - t < 2.5]
        return [round(last[0], 2)] if len(last) >= 7 else []
    if not (any(k in name for k in TRAP_ACTORS) or "Killjoy_E_Turret" in name):
        return []
    out = []
    for t in ups:
        if ok(t) and (not out or t - out[-1] > 1.0):
            out.append(round(t, 2))
    return out[:20]


def extract(path: str) -> dict:
    from .replay import ReplayFile
    from .ue_replay import ActorTracker

    rf = ReplayFile(path)
    tracker = ActorTracker(lambda n: n.startswith(("Ability_", "Projectile_")) or n.startswith(PREFIXES),
                           want_props=())
    updates: dict[int, list[float]] = defaultdict(list)

    def on_bunch(act, _d):
        # Fähigkeiten-Objekte der Spieler bekommen beim Einsatz ein Update -> Werfer erkennbar
        # Fallen melden sich, wenn sie auslösen, zerstört oder abgeschaltet werden
        if act["archetype"].startswith("Ability_") or any(k in act["archetype"] for k in TRAP_ACTORS):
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

    # Killjoys Turm: das Angriffs-Objekt entsteht mit dem Turm und bekommt bei jedem Feuerstoß ein Update
    turret_fire = {round(a["t"], 1): updates.get(id(a), []) for a in tracker.actors
                   if a["archetype"].startswith("Ability_Killjoy_E_TurretAttack")}

    raw = []
    projectiles = defaultdict(list)   # Codename -> [(Startzeit, Endzeit)]
    casts = []      # Abwurforte: dort stand der Spieler (für die Wiedergabe auf der Karte)
    for a in tracker.actors:
        if a["archetype"].startswith("Ability_"):
            continue
        m = _CODE_RE.search(a["path"])
        if not m or not a["loc"]:
            continue
        code = m.group(1)
        if a["archetype"].startswith("Projectile_") and a["closed"] is not None:
            projectiles[code].append((a["t"], a["closed"]))
            if a["t"] > 1.0 and a["closed"] - a["t"] >= 0.3 and not any(k in a["archetype"] for k in NOT_THROWN):
                casts.append({"t": round(a["t"], 2), "code": code, "x": round(a["loc"][0]), "y": round(a["loc"][1])})
        cat = classify(a["archetype"], code)
        if cat is None or a["t"] < 1.0:   # vorbereitete Objekte vom Matchstart sind keine Einsätze
            continue
        end = a["closed"] if a["closed"] is not None else end_time
        ups = updates.get(id(a), [])
        if "Killjoy_E_Turret" in a["archetype"]:
            ups = turret_fire.get(round(a["t"], 1), [])
        hits = trap_signals(a["archetype"], a["t"], end, ups, deaths)
        raw.append({**({"hits": hits} if hits else {}), "t": round(a["t"], 2), "end": round(end, 2), "code": code, "cat": cat,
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
            if sw.get("hits"):
                mate["hits"] = sorted(set(mate.get("hits", []) + sw["hits"]))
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
            if u.get("hits"):
                dup["hits"] = sorted(set(dup.get("hits", []) + u["hits"]))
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
    for c in casts:
        c["ab"] = caster(c["code"], c["t"])
    for ab in abilities:
        del ab["_upd"]

    loadouts = rf.player_characters()
    return {"v": VERSION, "match_id": rf.match_id, "recorded_at": rf.recorded_at.isoformat(), "map": rf.map_id,
            "length": round(end_time, 1), "round_starts": [round(s, 2) for s in starts],
            "deaths": [round(d, 2) for d in deaths], "plants": [round(p, 2) for p in plants],
            "players": loadouts, "abilities": abilities, "util": util, "casts": casts}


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

    casts = []
    for c in rep.get("casts") or []:
        owners = code_owner.get(c["code"], [])
        if len(owners) > 1:
            t = ability_team(c.get("ab"))
            owners = [o for o in owners if o[1] == t] if t else []
        r = _round_index(starts, c["t"])
        if len(owners) == 1 and r < n_rounds:
            casts.append({"round": r, "rt": round(c["t"] - starts[r] - offs[r], 2), "owner": owners[0][0], "x": c["x"], "y": c["y"]})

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
              "hits": u.get("hits"), "owner": owner, "mine": owner == me, "ally": team == my_team, "side": side,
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
            window = WINDOWS.get((u["code"], u.get("slot")), window)
            if u["cat"] in ("damage", "slow") and (u["code"], u.get("slot")) not in WINDOWS:
                window = min(12.0, max(3.0, it["dur"] + 0.5))      # Flächen wirken, solange sie liegen
            if window is None:                    # Fallen: solange sie stehen (höchstens 60 s)
                window = min(60.0, max(3.0, it["dur"]))
            _rate_support(it, snaps, team, team_of, window=window, radius=radius)
        items.append(it)
    for it in items:      # fürs Frontend: hat die Falle ausgelöst?
        it["hit"] = bool(it.get("hits"))
    spawn = rep["spawns"][attack_spawn] if attack_spawn is not None else None
    ctx = _round_context(items, snaps, rounds, starts, offs, me, my_team, my_code, spawn, team_of)
    return {"ctx": ctx, "casts": casts, "items": items, "rounds": n_rounds, "mirror_skipped": mirror_skipped, "my_team": my_team, "my_code": my_code,
            "first_kill_rt": first_kill_rt, "plant_rt": plant_rt, "map": (md.get("matchInfo") or {}).get("mapId"),
            "won": [rnd.get("winningTeam") == my_team for rnd in rounds]}


def _round_context(items, snaps, rounds, starts, offs, me, my_team, my_code, spawn, team_of) -> list[dict]:
    """Je Runde: wann und wo bin ich gestorben, was hatten meine Fallen bis dahin bewirkt, lag im Angriff eine hinten?"""
    out = []
    for i, rnd in enumerate(rounds):
        r = rnd.get("roundNum", i)
        if r >= len(starts):
            continue
        rs = [s for s in snaps if s["round"] == r]
        end = max([s["t"] for s in rs], default=starts[r])
        if r + 1 < len(starts):
            end = max(end, starts[r + 1] - 7.0)
        mine = [it for it in items if it["mine"] and it["round"] == r]
        dead = next((s for s in rs if s["victim"] == me), None)
        attack = attacking_team(r) == my_team
        order = [s["victim"] for s in rs if team_of(s["victim"]) == my_team]
        c = {"round": r, "order": order.index(me) + 1 if me in order else None, "attack": attack, "died": round(dead["rt"], 1) if dead else None, "alive_to": dead["t"] if dead else end}
        if my_code in TRAPPERS:
            t_end = c["alive_to"]
            # Turm, Bot, Draht, Falle; der Schwarm zählt erst mit einem Kill, die Kamera mit einem Treffer
            traps = [it for it in mine if it["cat"] == "trap" and it["t"] < t_end]
            c["traps"] = len(traps)
            hit = any(h < t_end for it in traps for h in it.get("hits") or [])
            for it in mine:
                if it["t"] >= t_end:
                    continue
                if it["code"] == "Deadeye" and it["cat"] == "slow" or it["name"].endswith("TrackingDart") \
                        or it["code"] == "Nox" and it["cat"] == "wall":
                    hit = True          # entsteht nur, wenn die Falle ausgelöst bzw. der Pfeil getroffen hat
                if it["cat"] in ("damage", "slow") and it.get("conv"):
                    hit = True
            c["effect"] = hit
            loc = dead["locs"].get(me) if dead else None
            if loc and traps:
                c["far"] = round(min(math.dist(loc, (it["x"], it["y"])) for it in traps) / 100, 1)
            if attack and spawn:
                pl = rnd.get("plantLocation") or {}
                ref = (pl["x"], pl["y"]) if rnd.get("plantRoundTime") and pl.get("x") else None
                if not ref and rs:
                    al = [p for sub, p in rs[0]["locs"].items() if team_of(sub) == my_team]
                    ref = (sum(p[0] for p in al) / len(al), sum(p[1] for p in al) / len(al)) if al else None
                if ref:
                    c["flank"] = any(math.dist((it["x"], it["y"]), spawn) < math.dist(ref, spawn) - 800 for it in traps)
        out.append(c)
    return out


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
    # Zu früh: in der Standzeit kein Kampf in der Nähe, aber kurz nach dem Verschwinden
    def near(s):
        vl = s["locs"].get(s["victim"])
        return vl and math.hypot(vl[0] - c[0], vl[1] - c[1]) < radius * 3.5
    if not any(near(s) for s in active):
        late = [s["t"] - it["end"] for s in snaps if s["round"] == it["round"] and s["t"] > it["end"] and near(s)]
        if late and min(late) <= EARLY_GONE:
            it["gone"] = round(min(late), 1)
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
# Kurzer Rat passend zum Agenten, wird an den Hinweis der Kategorie angehängt
AGENT_TIPS = {
    ("Breach", "flash"): "Zähl die Zündung herunter: Seine Blitze treffen auch Mitspieler, und jemand anderes muss direkt nachgehen.",
    ("Phoenix", "flash"): "Sein Blitz blendet nur 1,5 Sekunden: sofort selbst peeken.",
    ("Guide", "flash"): "Lös den Blitz erst aus, wenn ein Mitspieler zum Peek bereit steht.",
    ("Grenadier", "flash"): "Für den eigenen Peek kurz werfen, das zündet schneller und ist schwerer wegzudrehen.",
    ("Wraith", "flash"): "Schick Paranoia durch die Wand, direkt bevor ein Mitspieler hineingeht.",
    ("Vampire", "flash"): "Setz Leer für den ersten Kampf ein, ohne Kill bringen deine anderen Fähigkeiten nichts.",
    ("Stealth", "flash"): "Sein Blitz blendet nur 1,5 Sekunden: über die Wand spielen und sofort nachsetzen.",
    ("Sprinter", "flash"): "Betäubung und Einstieg müssen in dieselben 2,5 Sekunden fallen.",
    ("AggroBot", "flash"): "Sammle die Kugeln wieder ein, dann hast du die Fähigkeiten ein zweites Mal.",
    ("Iris", "flash"): "Betäube die Engstelle, während dein Team hineingeht, und heb einen M-Puls zum Heilen auf.",
    ("Hunter", "recon"): "Lass den Pfeil 2 bis 3 Sekunden vor dem Vorstoß landen und wechsle die Stellen.",
    ("BountyHunter", "recon"): "Schick Prowler direkt auf die Spuren, die Haunt hinterlässt.",
    ("Cashew", "recon"): "Flieg die Drohne direkt vor dem Vorstoß, dann sind Fallen und Fähigkeiten unterdrückt.",
    ("Gumshoe", "trap"): "Ein Draht gehört auf den Weg, den du nicht selbst siehst.",
    ("Killjoy", "trap"): "Versteck Turm und Alarmbot so, dass Gegner sie nicht schon beim Reinkommen zerstören.",
    ("Deadeye", "trap"): "Du hast nur eine Falle: Sie sichert die Flanke, den Eingang hältst du selbst.",
    ("Nox", "trap"): "Leg die Dornen hinter die Wandfalle, dann steckt der abgetrennte Gegner fest.",
}


# In der Verteidigung gelten andere Zeitpunkte als beim Vorstoß
DEFENSE_TIPS = {
    "flash": "In der Verteidigung erst werfen, wenn der Gegner durch den Eingang kommt, oder beim Retake. Nicht auf Verdacht.",
    "recon": "In der Verteidigung früh auf den Eingang schauen, damit ihr wisst, wohin der Angriff geht, und die nächste für den "
             "Retake aufheben.",
}


def _repeat_spot(evals) -> dict | None:
    """Falle oder Aufklärung, die auf derselben Map und Seite fast immer an derselben Stelle landet."""
    groups = defaultdict(list)
    for i, ev in enumerate(evals):
        for it in ev["items"]:
            if it["mine"] and it["cat"] in ("trap", "recon") and not it.get("cast"):
                groups[(ev["map"], it["side"], it["code"], it.get("slot") or it["name"])].append((i, it))
    best = None
    for key, its in groups.items():
        rounds = {(i, it["round"]) for i, it in its}
        if len(rounds) < 6:
            continue
        for _, a in its:
            same = {(i, it["round"]) for i, it in its if math.hypot(it["x"] - a["x"], it["y"] - a["y"]) <= SPOT_RADIUS}
            share = len(same) / len(rounds)
            if best is None or share > best["share"]:
                best = {"share": share, "n": len(same), "rounds": len(rounds), "map": key[0], "side": key[1],
                        "code": a["code"], "slot": a.get("slot"), "name": a["name"], "x": a["x"], "y": a["y"]}
    return best if best and best["share"] >= 0.7 else None


def _recharge(evals) -> dict | None:
    """Runden, in denen eine Fähigkeit wieder bereit war: wurde sie noch einmal genutzt?"""
    chance = used = 0
    pick = None
    for ev in evals:
        ctx = {c["round"]: c for c in ev.get("ctx") or []}
        by = defaultdict(list)
        for it in ev["items"]:
            cd = RECHARGE.get((it["code"], it.get("slot")))
            if it["mine"] and cd:
                by[(it["round"], it["code"], it.get("slot"))].append(it["t"])
        for (r, code, slot), ts in by.items():
            cd, first = RECHARGE[(code, slot)], min(ts)
            if r in ctx and ctx[r]["alive_to"] - first >= cd + 15:
                chance += 1
                used += any(t - first >= cd for t in ts)
                pick = (code, slot, cd)
    return {"chance": chance, "used": used, "code": pick[0], "slot": pick[1], "cd": pick[2]} if chance else None


def _sentinel(evals) -> dict | None:
    """Wächter mit Fallen: gestorben, bevor die Utility etwas bewirkt hat? Im Angriff die Flanke gesichert?"""
    ctx = [c for ev in evals for c in ev.get("ctx") or [] if "traps" in c]
    if not ctx:
        return None
    d = [c for c in ctx if not c["attack"] and c["traps"]]
    dead = [c for c in d if c["died"] is not None]
    early = [c for c in dead if not c["effect"] and c["order"] <= 2]     # später sterben ist kein Utility-Fehler
    att = [c for c in ctx if "flank" in c]
    far = [c["far"] for c in early if c.get("far") is not None]
    return {"def_rounds": len(d), "deaths": len(dead), "early": len(early), "effect": sum(1 for c in d if c["effect"]),
            "no_trap": sum(1 for c in ctx if not c["attack"] and not c["traps"]),
            "early_rt": round(median(c["died"] for c in early)) if early else None,
            "far": round(median(far)) if far else None,
            "attack": len(att), "flank": sum(1 for c in att if c["flank"])}


def side_view(ev: dict, side: str) -> dict:
    """Ein Match, reduziert auf die Runden einer Seite."""
    att = side == "attack"
    rounds = [r for r in range(ev["rounds"]) if (attacking_team(r) == ev.get("my_team")) == att]
    rs = set(rounds)
    return dict(ev, items=[it for it in ev["items"] if it["round"] in rs], rounds=len(rounds),
                ctx=[c for c in ev.get("ctx") or [] if c["attack"] == att])


def summarize(evals: list[dict], lang: str = "de", side: str = "") -> dict:
    """Zusammenfassung für eine Seite oder beide. Bei beiden Seiten werden die Hinweise zusätzlich je Seite geprüft:
    Trifft einer nur auf eine Seite zu, steht er mit den Zahlen dieser Seite da."""
    if side:
        out = _summarize([side_view(e, side) for e in evals], lang, side)
        for t in out["tips"]:
            t["side"] = side
        return out
    out = _summarize(evals, lang)
    parts = {s: {t["title"]: t for t in _summarize([side_view(e, s) for e in evals], lang, s)["tips"]} for s in ("attack", "defense")}
    tips, seen = [], set()
    for t in out["tips"]:
        a, d = parts["attack"].get(t["title"]), parts["defense"].get(t["title"])
        seen.add(t["title"])
        if a and d and a["tone"] != d["tone"]:
            tips += [dict(a, side="attack"), dict(d, side="defense")]
        elif bool(a) != bool(d):
            tips.append(dict(a or d, side="attack" if a else "defense"))
        else:
            tips.append(t)
    for s, ts in parts.items():      # nur auf einer Seite ein Problem, über alles gerechnet unauffällig
        tips += [dict(t, side=s) for title, t in ts.items() if title not in seen and t["tone"] == "bad"]
    out["tips"] = tips
    return out


def _summarize(evals: list[dict], lang: str = "de", side: str = "") -> dict:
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
                 "gone": sum(1 for s in smokes if s.get("gone") is not None),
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
    my_code = next((ev["my_code"] for ev in evals if ev.get("my_code")), "")
    sentinel, repeat, recharge = _sentinel(evals), _repeat_spot(evals), _recharge(evals)

    def advice(cat):
        if side == "defense" and cat in DEFENSE_TIPS:
            return " " + T(DEFENSE_TIPS[cat])
        a = AGENT_TIPS.get((my_code, cat))
        return " " + T(a) if a else ""

    if sentinel and sentinel["def_rounds"] >= 6:
        p = round(100 * sentinel["early"] / sentinel["def_rounds"])
        if p >= 25 and sentinel["early"] >= 2:
            text = T("In {n} von {d} Verteidigungsrunden mit Fallen bist du als Erster oder Zweiter deines Teams gestorben, bevor eine "
                     "davon ausgelöst hat ({p} %, im Mittel nach {s} s). Mit deinem Tod schalten sich deine Geräte ab. Lass sie "
                     "zuerst arbeiten: bleib in Deckung und peek erst, wenn etwas auslöst.",
                     n=sentinel["early"], d=sentinel["def_rounds"], p=p, s=sentinel["early_rt"])
            if sentinel["far"] is not None and sentinel["far"] >= 20:
                text += " " + T("Dabei warst du meist weit weg von deinen Fallen (rund {m} m).", m=sentinel["far"])
            tips.append({"tone": "bad", "title": T("Gestorben, bevor deine Utility wirkt"), "text": text})
        elif sentinel["effect"] / sentinel["def_rounds"] >= 0.5:
            tips.append({"tone": "good", "title": T("Deine Fallen arbeiten für dich"),
                         "text": T("In {n} von {d} Verteidigungsrunden hat mindestens eine deiner Fallen ausgelöst, während "
                                   "du noch gelebt hast.", n=sentinel["effect"], d=sentinel["def_rounds"])})
    if sentinel and sentinel["attack"] >= 5 and sentinel["flank"] / sentinel["attack"] < 0.4:
        tips.append({"tone": "bad", "title": T("Flanke im Angriff offen"),
                     "text": T("Nur in {n} von {d} Angriffsrunden stand eine deiner Fallen hinter dem Team. Setz früh eine auf "
                               "den Weg, über den Gegner in euren Rücken kommen.", n=sentinel["flank"], d=sentinel["attack"])})
    if smoke:
        # In der Verteidigung liegt die eigene Engstelle näher am Team, da ist mehr normal
        if with_contact and smoke["own"] >= (50 if side == "defense" else 30):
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
        if smoke["smoke_rounds"] >= 4 and smoke["late_rounds"] / smoke["smoke_rounds"] >= (0.6 if side == "defense" else 0.4):
            tips.append({"tone": "bad", "title": T("Smokes kommen oft zu spät"),
                         "text": T("In {a} von {b} Runden lag dein erster Smoke erst nach dem ersten Kill der Runde. "
                                   "Smokes wirken am stärksten, bevor das erste Duell fällt.",
                                   a=smoke["late_rounds"], b=smoke["smoke_rounds"])})
        if smoke["gone"] >= 3 and smoke["gone"] / smoke["n"] >= 0.2:
            tips.append({"tone": "bad", "title": T("Smokes zu früh weg"),
                         "text": T("{n} von {d} Smokes waren schon verschwunden, als kurz danach an derselben Stelle gekämpft "
                                   "wurde.", n=smoke["gone"], d=smoke["n"]) + " " + (
                             T("Setz sie erst, wenn dein Team losgeht.") if side == "attack" else
                             T("Setz sie erst, wenn du den Gegner am Eingang hörst oder siehst.") if side == "defense" else
                             T("Setz sie erst, wenn dein Team losgeht oder der Gegner anrückt."))})
        elif smoke["nocontact"] >= 50 and smoke["n"] >= 6:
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
                     "text": T("Bei {p} % deiner Flashes und Concussions hat dein Team in der Nähe einen Kill gemacht, "
                               "solange sie wirkten ({u} von {n}).", p=im["rate"], u=im["used"], n=im["n"])
                     + (advice("flash") or " " + T("Wirf sie, wenn ein Mitspieler direkt nachrücken kann."))})
    im = impact.get("recon")
    if im and im["n"] >= 5:
        tone = "good" if im["rate"] >= 30 else ("bad" if im["rate"] < 15 else "neutral")
        tips.append({"tone": tone, "title": T("Aufklärung"),
                     "text": T("Nach {p} % deiner Aufklärung hat dein Team kurz danach in der Nähe einen Kill gemacht "
                               "({u} von {n}). Info wirkt am meisten, wenn dein Team sie sofort ausspielt.",
                               p=im["rate"], u=im["used"], n=im["n"]) + advice("recon")})
    im = impact.get("trap")
    if im and im["n"] >= 6:
        if im["rate"] < 15:
            tips.append({"tone": "bad", "title": T("Fallen bringen wenig"),
                         "text": T("Nur bei {p} % deiner Fallen und Kameras fiel während ihrer Standzeit in der Nähe ein "
                                   "Gegner. Wechsle die Positionen – Gegner kennen Standard-Spots schnell.", p=im["rate"])
                         + advice("trap")})
        elif im["rate"] >= 35:
            tips.append({"tone": "good", "title": T("Fallen an guten Stellen"),
                         "text": T("Bei {p} % deiner Fallen und Kameras fiel in ihrer Nähe ein Gegner – die Positionen "
                                   "passen.", p=im["rate"])})
    im = impact.get("damage")
    if im and im["n"] >= 5 and im["rate"] >= 35:
        tips.append({"tone": "good", "title": T("Schadens-Utility sitzt"),
                     "text": T("Nach {p} % deiner Mollys, Granaten und Pfeile fiel kurz danach in der Nähe ein Gegner.",
                               p=im["rate"])})
    if repeat:
        tips.append({"tone": "neutral", "title": T("Immer dieselbe Stelle"), "spot": repeat,
                     "text": T("{a} lag in {n} von {r} Runden an derselben Stelle ({m}, {side}). Gegner rechnen damit: "
                               "wechsle ab und zu.", n=repeat["n"], r=repeat["rounds"], a="{a}", m="{m}",
                               side=T("Angriff") if repeat["side"] == "attack" else T("Verteidigung"))})
    if recharge and recharge["chance"] >= 4:
        share = recharge["used"] / recharge["chance"]
        if share < 0.4:
            tips.append({"tone": "bad", "title": T("Wiederaufladung ungenutzt"), "spot": recharge,
                         "text": T("{a} lädt nach {c} s nach. In {n} von {d} langen Runden hast du sie kein zweites Mal "
                                   "eingesetzt. Nutz sie früh, dann hast du sie später noch einmal.", a="{a}",
                                   c=recharge["cd"], n=recharge["chance"] - recharge["used"], d=recharge["chance"])})
    if rounds and no_util_rounds / rounds >= 0.25:
        tips.append({"tone": "bad", "title": T("Runden ohne Utility"),
                     "text": T("In {n} von {r} Runden ({p} %) hast du keine Fähigkeit eingesetzt.",
                               n=no_util_rounds, r=rounds, p=round(100 * no_util_rounds / rounds))})
    return {"matches": len(evals), "rounds": rounds, "per_round": per_round, "by_cat": dict(by_cat),
            "no_util_rounds": no_util_rounds, "smoke": smoke, "impact": impact, "tips": tips, "sentinel": sentinel,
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
