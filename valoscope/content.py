"""Spielinhalte (Agenten, Maps, Ränge, Skins, Acts) – von valorant-api.com, lokal gecacht."""
from __future__ import annotations

import hashlib
import json
import os
import time

import requests
from urllib.parse import quote

TIER_NAMES = (
    ["Unranked", "Unused", "Unused"]
    + [f"{r} {i}" for r in ["Iron", "Bronze", "Silver", "Gold", "Platinum", "Diamond",
                            "Ascendant", "Immortal"] for i in (1, 2, 3)]
    + ["Radiant"]
)
TIER_COLORS = {
    "Unranked": "#7a7f87", "Iron": "#6b6b6b", "Bronze": "#a8743c", "Silver": "#c9d1d3",
    "Gold": "#e6b84a", "Platinum": "#3ea6b6", "Diamond": "#c58ff0", "Ascendant": "#2ec27e",
    "Immortal": "#e0475e", "Radiant": "#ffe9a3",
}
QUEUES = {
    "competitive": "Competitive", "unrated": "Unrated", "swiftplay": "Swiftplay",
    "spikerush": "Spike Rush", "deathmatch": "Deathmatch", "ggteam": "Escalation",
    "onefa": "Replication", "hurm": "Team Deathmatch", "premier": "Premier",
    "newmap": "Neue Map", "snowball": "Snowball Fight", "valaram": "All Random One Site",
    "skirmish": "Skirmish", "": "Custom",
}
# Saisons vor Ascendant: Tier-Nummern über 20 sind um 3 verschoben (aus VRY übernommen)
BEFORE_ASCENDANT_SEASONS = {
    "0df5adb9-4dcb-6899-1306-3e9860661dd3", "3f61c772-4560-cd3f-5d3f-a7ab5abda6b3",
    "0530b9c4-4980-f2ee-df5d-09864cd00542", "46ea6166-4573-1128-9cea-60a15640059b",
    "fcf2c8f4-4324-e50b-2e23-718e4a3ab046", "97b6e739-44cc-ffa7-49ad-398ba502ceb0",
    "ab57ef51-4e59-da91-cc8d-51a5a2b9b8ff", "52e9749a-429b-7060-99fe-4595426a0cf7",
    "71c81c67-4fae-ceb1-844c-aab2bb8710fa", "2a27e5d2-4d30-c9e2-b15a-93b8909a442c",
    "4cb622e1-4244-6da3-7276-8daaf1c01be2", "a16955a5-4ad0-f761-5e9e-389df1c892fb",
    "97b39124-46ce-8b55-8fd1-7cbf7ffe173f", "573f53ac-41a5-3a7d-d9ce-d6a6298e5704",
    "d929bc38-4ab6-7da4-94f0-ee84f8ac141e", "3e47230a-463c-a301-eb7d-67bb60357d4f",
    "808202d6-4f2b-a8ff-1feb-b3a0590ad79f",
}
API = "https://valorant-api.com/v1"
CACHE_MAX_AGE = 3 * 24 * 3600


ROLE_NAMES = {"duelist": "Duellant", "initiator": "Initiator", "controller": "Controller", "sentinel": "Wächter"}


def role_key(text: str) -> str:
    t = text.lower()
    if "duel" in t:
        return "duelist"
    if "init" in t:
        return "initiator"
    if "control" in t:
        return "controller"
    if "sentinel" in t or "wächter" in t or "waechter" in t:
        return "sentinel"
    return ""


def tier_info(tier: int) -> dict:
    tier = int(tier or 0)
    name = TIER_NAMES[tier] if 0 <= tier < len(TIER_NAMES) else f"Tier {tier}"
    if tier in (1, 2):
        name = "Unranked"
    base = name.split(" ")[0]
    return {"tier": tier, "name": name, "color": TIER_COLORS.get(base, "#7a7f87")}


def _codename(asset_path: str) -> str:
    """ShooterGame/Content/Characters/Clay/Clay_PrimaryAsset -> Clay"""
    parts = asset_path.split("/")
    if "Characters" in parts:
        i = parts.index("Characters")
        if i + 1 < len(parts):
            return parts[i + 1]
    return ""


def _spawns(m: dict) -> dict | None:
    """Spawn-Positionen beider Seiten aus den Map-Beschriftungen. "superRegion" ist in jeder Sprache gleich."""
    out = {}
    for c in m.get("callouts") or []:
        region = c.get("superRegion") or ""
        side = "attack" if region.endswith("AttackerSide") else "defense" if region.endswith("DefenderSide") else None
        if side and side not in out and c.get("location"):
            out[side] = (round(c["location"]["x"]), round(c["location"]["y"]))
    return out if len(out) == 2 else None


def _sites(m: dict) -> dict:
    """Mitte der Spots: {"A": (x, y), ...}. Der Bereich heißt überall "Site", nur auf Russisch anders."""
    return {c["superRegion"][-1]: (round(c["location"]["x"]), round(c["location"]["y"])) for c in m.get("callouts") or []
            if (c.get("regionName") or "").lower() in ("site", "точка") and (c.get("superRegion") or "")[-3:] in ("::A", "::B", "::C")
            and c.get("location")}


class Content:
    def __init__(self, cache_dir: str, log=print):
        self.log = log
        self.proxy_images = True  # Bilder über den lokalen Server laden + cachen
        self.ui_lang = "de"       # Sprache für Rangnamen
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)
        self.agents: dict[str, dict] = {}   # uuid -> {name, icon, color}
        self.maps: dict[str, dict] = {}     # mapUrl (lower) -> {name, splash, icon}
        self.skins: dict[str, dict] = {}    # skin uuid -> {name, icon}
        self.weapons: dict[str, str] = {}   # weapon uuid -> name
        self.tier_icon_set = "03621f52-342b-cf4e-4f86-9350a49c6d04"  # Fallback: aktuelles Rang-Set
        self.acts: dict[str, dict] = {}     # act id -> {label, start, end}
        self.current_act = ""

    # ------------------------------------------------------------------ laden
    def _cached(self, name: str, url: str):
        lang = url.split("language=")[1].split("&")[0] if "language=" in url else ""
        path = os.path.join(self.cache_dir, f"{name}{'-' + lang if lang else ''}.json")
        if os.path.exists(path) and time.time() - os.path.getmtime(path) < CACHE_MAX_AGE:
            with open(path, encoding="utf8") as f:
                return json.load(f)
        try:
            data = requests.get(url, timeout=20).json()["data"]
            with open(path, "w", encoding="utf8") as f:
                json.dump(data, f)
            return data
        except Exception as e:
            self.log(f"Konnte {url} nicht laden ({e}) – nutze alten Cache, falls vorhanden")
            if os.path.exists(path):
                with open(path, encoding="utf8") as f:
                    return json.load(f)
            return []

    def load(self, language: str = "de-DE") -> None:
        lang = f"?language={language}"
        for a in self._cached("agents", f"{API}/agents{lang}&isPlayableCharacter=true"):
            colors = a.get("backgroundGradientColors") or []
            role = a.get("role") or {}
            self.agents[a["uuid"].lower()] = {
                "name": a["displayName"], "icon": self.img(a.get("displayIcon")),
                "color": "#" + colors[0][:6] if colors else "#888888",
                "role": role_key(role.get("displayName", "") + " " + (role.get("assetPath") or "")),
                # interner Codename (z. B. "Sarge" für Brimstone) – so heißen die Fähigkeiten im Replay
                "code": _codename(a.get("assetPath") or ""),
                # Fähigkeitsnamen je Taste (Ability1 = Q, Ability2 = E, Grenade = C, Ultimate = X), übersetzt
                "abilities": {ab.get("slot"): ab.get("displayName") for ab in (a.get("abilities") or [])
                              if ab.get("slot") and ab.get("displayName")},
            }
        for m in self._cached("maps", f"{API}/maps{lang}"):
            self.maps[(m.get("mapUrl") or "").lower()] = {
                "name": m["displayName"], "splash": self.img(m.get("splash")), "icon": self.img(m.get("listViewIcon")),
                # Minimap + Umrechnung Spielkoordinaten -> Bild (für die Todes-Karte)
                "minimap": self.img(m.get("displayIcon")),
                "minimap_url": m.get("displayIcon"), "spawns": _spawns(m), "sites": _sites(m),
                "xm": m.get("xMultiplier"), "ym": m.get("yMultiplier"),
                "xa": m.get("xScalarToAdd"), "ya": m.get("yScalarToAdd"),
            }
        for w in self._cached("weapons", f"{API}/weapons{lang}"):
            self.weapons[w["uuid"].lower()] = w["displayName"]
            for s in w.get("skins", []):
                self.skins[s["uuid"].lower()] = {
                    "name": s["displayName"],
                    "icon": self.img((s.get("levels") or [{}])[0].get("displayIcon") or s.get("displayIcon")),
                }
        self.load_tiers()

    def load_tiers(self) -> None:
        tiers = self._cached("competitivetiers", f"{API}/competitivetiers")
        if tiers:
            self.tier_icon_set = tiers[-1]["uuid"]

    def img(self, url: str | None) -> str | None:
        if not url:
            return None
        return f"/img?u={quote(url, safe='')}" if self.proxy_images else url

    def image(self, url: str) -> bytes:
        """Bilddaten, aus demselben Ordner, den auch der lokale Server als Bild-Cache nutzt."""
        folder = os.path.join(self.cache_dir, "img")
        path = os.path.join(folder, hashlib.sha1(url.encode()).hexdigest() + os.path.splitext(url)[1][:5])
        if not os.path.exists(path):
            r = requests.get(url, timeout=15)
            r.raise_for_status()
            os.makedirs(folder, exist_ok=True)
            with open(path, "wb") as f:
                f.write(r.content)
        with open(path, "rb") as f:
            return f.read()

    def load_acts(self, riot_content: dict | None) -> None:
        """Acts aus dem Riot content-service (enthält IsActive)."""
        if not riot_content:
            return
        seasons = riot_content.get("Seasons", [])
        episodes = [s for s in seasons if s.get("Type") == "episode"]
        for s in seasons:
            if s.get("Type") != "act":
                continue
            ep = next((e for e in episodes if e["StartTime"] <= s["StartTime"] < e["EndTime"]), None)
            label = s["Name"].title()
            if ep:
                label = f"{ep['Name'].title()} · {label}"
            self.acts[s["ID"]] = {"label": label, "start": s["StartTime"], "end": s["EndTime"]}
            if s.get("IsActive"):
                self.current_act = s["ID"]

    # ------------------------------------------------------------------ Helfer
    def agent(self, uuid: str | None) -> dict:
        if not uuid:
            return {"name": "—", "icon": None, "color": "#888888"}
        return self.agents.get(uuid.lower(), {"name": "Agent", "icon": None, "color": "#888888"})

    def map(self, map_id: str | None) -> dict:
        m = self.maps.get((map_id or "").lower())
        if m:
            return m
        name = (map_id or "").rstrip("/").split("/")[-1] or "Unbekannt"
        return {"name": name, "splash": None, "icon": None}

    def tier(self, tier: int) -> dict:
        from .i18n import rank_name
        t = tier_info(tier)
        t["name"] = rank_name(self.ui_lang, t["name"])
        if self.tier_icon_set and t["tier"] > 2:
            base = f"https://media.valorant-api.com/competitivetiers/{self.tier_icon_set}/{t['tier']}"
            t["icon"] = self.img(f"{base}/smallicon.png")
            t["icon_large"] = self.img(f"{base}/largeicon.png")
        return t

    def act_label(self, act_id: str) -> str:
        return self.acts.get(act_id, {}).get("label", "")

    @staticmethod
    def queue_name(queue_id: str | None) -> str:
        return QUEUES.get(queue_id or "", (queue_id or "Custom").title())
