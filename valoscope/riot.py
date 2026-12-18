"""Zugriff auf die lokale Riot-Client-API und die (inoffiziellen) Valorant-Endpunkte.

Gleiches Prinzip wie VALORANT-rank-yoinker: Lockfile lesen -> lokales Token holen ->
mit diesem Token die pd/glz/shared-Server von Riot abfragen. Kein Speicherzugriff,
keine Manipulation am Spiel.
"""
from __future__ import annotations

import base64
import json
import os
import threading
import time
from dataclasses import dataclass

import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

CLIENT_PLATFORM = base64.b64encode(json.dumps({
    "platformType": "PC",
    "platformOS": "Windows",
    "platformOSVersion": "10.0.19042.1.256.64bit",
    "platformChipset": "Unknown",
}).encode()).decode()

# Fallback, falls die Region nicht aus dem ShooterGame.log gelesen werden kann.
# region -> (pd-Region, glz-Region, glz-Shard)
REGION_FALLBACK = {
    "eu": ("eu", "eu-1", "eu"),
    "na": ("na", "na-1", "na"),
    "ap": ("ap", "ap-1", "ap"),
    "kr": ("kr", "kr-1", "kr"),
    "latam": ("na", "latam-1", "na"),
    "br": ("na", "br-1", "na"),
}


class RiotNotRunning(Exception):
    """Riot Client / Valorant läuft nicht (kein Lockfile oder keine Verbindung)."""


@dataclass
class Lockfile:
    name: str
    pid: str
    port: str
    password: str
    protocol: str


def _localappdata() -> str:
    return os.getenv("LOCALAPPDATA") or os.path.expanduser("~")


class RiotClient:
    def __init__(self, log=print):
        self.log = log
        self.session = requests.Session()
        self.session.verify = False
        self._lock = threading.Lock()
        self._headers: dict | None = None
        self._headers_time = 0.0
        self._last_remote = 0.0
        self.lockfile: Lockfile | None = None
        self.puuid: str = ""
        self.pd_url = ""
        self.glz_url = ""
        self.shared_url = ""
        self.client_version = ""

    # ------------------------------------------------------------------ Setup
    def connect(self) -> None:
        """Lockfile, Region, Version und Token laden. Wirft RiotNotRunning."""
        self.lockfile = self._read_lockfile()
        self._headers = None
        self._get_headers()  # setzt puuid
        pd, glz, shard = self._detect_region()
        self.pd_url = f"https://pd.{pd}.a.pvp.net"
        self.glz_url = f"https://glz-{glz}.{shard}.a.pvp.net"
        self.shared_url = f"https://shared.{pd}.a.pvp.net"
        self.log(f"Verbunden: puuid={self.puuid[:8]}…, pd={self.pd_url}, glz={self.glz_url}")

    @property
    def connected(self) -> bool:
        return bool(self.lockfile and self.puuid and self.pd_url)

    def _read_lockfile(self) -> Lockfile:
        path = os.path.join(_localappdata(), r"Riot Games\Riot Client\Config\lockfile")
        try:
            with open(path, encoding="utf8") as f:
                parts = f.read().strip().split(":")
            return Lockfile(*parts[:5])
        except (OSError, TypeError) as e:
            raise RiotNotRunning("Kein Lockfile gefunden – läuft der Riot Client?") from e

    def _shooter_log_lines(self):
        path = os.path.join(_localappdata(), r"VALORANT\Saved\Logs\ShooterGame.log")
        try:
            with open(path, encoding="utf8", errors="ignore") as f:
                yield from f
        except OSError:
            return

    def _detect_region(self):
        pd = glz = shard = None
        for line in self._shooter_log_lines():
            if pd is None and ".a.pvp.net/account-xp/v1/" in line:
                pd = line.split(".a.pvp.net/account-xp/v1/")[0].split(".")[-1]
            if glz is None and "https://glz-" in line:
                rest = line.split("https://glz-")[1].split(".")
                glz, shard = rest[0], rest[1]
            if pd and glz:
                break
        if pd and glz:
            if pd == "pbe":
                return "na", "na-1", "na"
            return pd, glz, shard
        # Fallback über die lokale API
        try:
            data = self.local("GET", "/riotclient/region-locale")
            region = (data or {}).get("region", "eu").lower()
        except Exception:
            region = "eu"
        return REGION_FALLBACK.get(region, REGION_FALLBACK["eu"])

    def _detect_version(self) -> str:
        for line in self._shooter_log_lines():
            if "CI server version:" in line:
                return line.split("CI server version: ")[1].strip()
        try:
            r = requests.get("https://valorant-api.com/v1/version", timeout=10)
            return r.json()["data"]["riotClientVersion"]
        except Exception:
            return ""

    # ------------------------------------------------------------------ Auth
    def _local_auth(self) -> dict:
        token = base64.b64encode(f"riot:{self.lockfile.password}".encode()).decode()
        return {"Authorization": f"Basic {token}"}

    def _get_headers(self, refresh: bool = False) -> dict:
        with self._lock:
            # Riot-Tokens laufen nach ~1h ab -> alle 30 min erneuern
            if self._headers and not refresh and time.time() - self._headers_time < 1800:
                return self._headers
            for _ in range(30):
                try:
                    ent = self.local("GET", "/entitlements/v1/token")
                except RiotNotRunning:
                    raise
                if ent and "accessToken" in ent:
                    break
                time.sleep(1)
            else:
                raise RiotNotRunning("Riot Client liefert noch kein Token.")
            self.puuid = ent["subject"]
            if not self.client_version:
                self.client_version = self._detect_version()
            self._headers = {
                "Authorization": f"Bearer {ent['accessToken']}",
                "X-Riot-Entitlements-JWT": ent["token"],
                "X-Riot-ClientPlatform": CLIENT_PLATFORM,
                "X-Riot-ClientVersion": self.client_version,
                "User-Agent": "ShooterGame/13 Windows/10.0.19043.1.256.64bit",
            }
            self._headers_time = time.time()
            return self._headers

    # ------------------------------------------------------------------ Requests
    def local(self, method: str, endpoint: str):
        if not self.lockfile:
            raise RiotNotRunning("Nicht verbunden")
        try:
            r = self.session.request(method, f"https://127.0.0.1:{self.lockfile.port}{endpoint}",
                                     headers=self._local_auth(), timeout=5)
        except requests.RequestException as e:
            raise RiotNotRunning("Riot Client nicht erreichbar") from e
        try:
            return r.json()
        except ValueError:
            return None

    def remote(self, kind: str, method: str, endpoint: str, json_body=None, _retry: int = 0):
        """kind: 'pd' | 'glz' | 'shared'. Gibt JSON oder None (404) zurück."""
        base = {"pd": self.pd_url, "glz": self.glz_url, "shared": self.shared_url}[kind]
        # sanftes Rate-Limiting: max. ~4 Requests/Sekunde
        with self._lock:
            wait = 0.25 - (time.time() - self._last_remote)
            if wait > 0:
                time.sleep(wait)
            self._last_remote = time.time()
        try:
            r = self.session.request(method, base + endpoint, headers=self._get_headers(),
                                     json=json_body, timeout=15)
        except requests.RequestException as e:
            if _retry < 2:
                time.sleep(2)
                return self.remote(kind, method, endpoint, json_body, _retry + 1)
            raise RiotNotRunning(f"Netzwerkfehler: {e}") from e
        if r.status_code == 404:
            return None
        if r.status_code == 429 and _retry < 3:
            delay = int(r.headers.get("Retry-After", "10"))
            self.log(f"Rate-Limit (429) bei {endpoint}, warte {delay}s")
            time.sleep(min(delay, 60))
            return self.remote(kind, method, endpoint, json_body, _retry + 1)
        if r.status_code in (400, 401, 403) and _retry < 1:
            # meist abgelaufenes Token (BAD_CLAIMS)
            self._get_headers(refresh=True)
            return self.remote(kind, method, endpoint, json_body, _retry + 1)
        try:
            data = r.json()
        except ValueError:
            data = None
        if not r.ok:
            self.log(f"{kind} {endpoint} -> HTTP {r.status_code}: {str(data)[:200]}")
            return None
        return data

    # ------------------------------------------------------------------ High-Level
    def presences(self) -> list:
        data = self.local("GET", "/chat/v4/presences")
        return (data or {}).get("presences", [])

    @staticmethod
    def decode_private(presence: dict) -> dict:
        raw = presence.get("private") or ""
        if not raw or presence.get("product") == "league_of_legends":
            return {}
        try:
            return json.loads(base64.b64decode(raw))
        except Exception:
            return {}

    def game_state(self) -> tuple[str, dict]:
        """('MENUS'|'PREGAME'|'INGAME'|'OFFLINE', privatePresence)"""
        for p in self.presences():
            if p.get("puuid") == self.puuid:
                priv = self.decode_private(p)
                state = (priv.get("matchPresenceData") or {}).get("sessionLoopState") \
                    or priv.get("sessionLoopState")
                return (state or "MENUS"), priv
        return "OFFLINE", {}

    def party_ids(self) -> dict[str, str]:
        """puuid -> partyId aus allen sichtbaren Presences (wie VRY)."""
        out = {}
        for p in self.presences():
            priv = self.decode_private(p)
            pid = (priv.get("partyPresenceData") or {}).get("partyId") or priv.get("partyId")
            if pid:
                out[p.get("puuid")] = pid
        return out

    def names(self, puuids: list[str]) -> dict[str, str]:
        if not puuids:
            return {}
        data = self.remote("pd", "PUT", "/name-service/v2/players", json_body=puuids) or []
        return {d["Subject"]: f"{d.get('GameName', '')}#{d.get('TagLine', '')}" for d in data}

    def mmr(self, puuid: str):
        return self.remote("pd", "GET", f"/mmr/v1/players/{puuid}")

    def competitive_updates(self, puuid: str, start: int = 0, end: int = 10):
        return self.remote("pd", "GET", f"/mmr/v1/players/{puuid}/competitiveupdates"
                                        f"?startIndex={start}&endIndex={end}&queue=competitive")

    def match_history(self, puuid: str, start: int = 0, end: int = 20):
        return self.remote("pd", "GET", f"/match-history/v1/history/{puuid}"
                                        f"?startIndex={start}&endIndex={end}")

    def match_details(self, match_id: str):
        return self.remote("pd", "GET", f"/match-details/v1/matches/{match_id}")

    def content(self):
        return self.remote("shared", "GET", "/content-service/v3/content")

    def pregame_match(self):
        p = self.remote("glz", "GET", f"/pregame/v1/players/{self.puuid}")
        if not p or "MatchID" not in p:
            return None
        return self.remote("glz", "GET", f"/pregame/v1/matches/{p['MatchID']}")

    def coregame_match(self):
        p = self.remote("glz", "GET", f"/core-game/v1/players/{self.puuid}")
        if not p or "MatchID" not in p:
            return None
        return self.remote("glz", "GET", f"/core-game/v1/matches/{p['MatchID']}")

    def coregame_loadouts(self, match_id: str):
        return self.remote("glz", "GET", f"/core-game/v1/matches/{match_id}/loadouts")

    def own_party(self):
        p = self.remote("glz", "GET", f"/parties/v1/players/{self.puuid}")
        if not p or "CurrentPartyID" not in p:
            return None
        return self.remote("glz", "GET", f"/parties/v1/parties/{p['CurrentPartyID']}")
