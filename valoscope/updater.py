"""Update über GitHub Releases.

Ablauf: neueste Release abfragen -> ValoScope.exe + ValoScope.exe.sha256 laden -> Prüfsumme vergleichen ->
laufende exe in ValoScope.old.exe umbenennen (geht unter Windows auch im Betrieb) -> neue exe an ihren Platz ->
neu starten. Die alte Datei wird beim nächsten Start gelöscht. Daten in %APPDATA%\\ValoScope bleiben unberührt.
"""
from __future__ import annotations

import hashlib
import os
import re
import subprocess
import sys
import threading
import time

from .version import EXE_ASSET, GITHUB_REPO, SHA_ASSET, __version__

CHECK_EVERY = 30 * 60      # auch im laufenden Betrieb; GitHub erlaubt 60 Abfragen pro Stunde


def parse_version(v: str) -> tuple:
    nums = [int(x) for x in re.findall(r"\d+", v or "")[:3]]
    return tuple(nums + [0] * (3 - len(nums)))


def frozen_exe() -> str | None:
    """Pfad der laufenden ValoScope.exe (nur im PyInstaller-Build)."""
    return sys.executable if getattr(sys, "frozen", False) else None


def cleanup_old() -> None:
    exe = frozen_exe()
    if not exe:
        return
    old = os.path.splitext(exe)[0] + ".old.exe"
    for _ in range(10):  # die alte Instanz kann noch ein paar Sekunden laufen
        if not os.path.exists(old):
            return
        try:
            os.remove(old)
            return
        except OSError:
            time.sleep(1)


class Updater:
    def __init__(self, log, demo: bool = False):
        self.log = log
        self.demo = demo
        self.lock = threading.Lock()
        self.state = {
            "current": __version__, "repo": GITHUB_REPO, "configured": bool(GITHUB_REPO) or demo,
            "latest": None, "available": False, "notes": "", "url": "", "published": "",
            "checked": 0, "checking": False, "error": None, "phase": "idle", "progress": 0,
            # Fenster von selbst öffnen (in der Demo nur zum Testen)
            "announce": not demo or os.environ.get("VALOSCOPE_DEMO_UPDATE") == "1",
            "can_install": bool(frozen_exe()) and sys.platform == "win32" and not demo,
        }
        self._release = None

    # ------------------------------------------------------------------ Prüfen
    def check(self, force: bool = False) -> dict:
        with self.lock:
            # Läuft schon ein Update oder wartet es auf den Neustart, bleibt der Stand, wie er ist
            if self.state["checking"] or self.state["phase"] in ("download", "ready") or (not force and time.time() - self.state["checked"] < CHECK_EVERY):
                return dict(self.state)
            self.state.update(checked=time.time(), checking=True)
        try:
            return self._check()
        finally:
            self._set(checking=False)

    def _check(self) -> dict:
        if self.demo:
            self._set(latest="0.2.0", available=True, published="2026-12-18", error=None,
                      url="https://github.com/", notes="Demo-Release\n\n- Utility-Analyse aus Replays\n"
                      "- Namen der Party-Mitspieler werden nachgeladen\n- Reiter „Statistik“")
            return dict(self.state)
        if not GITHUB_REPO:
            self._set(error="norepo")
            return dict(self.state)
        try:
            import requests
            r = requests.get(f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest", timeout=8,
                             headers={"Accept": "application/vnd.github+json", "User-Agent": "ValoScope"})
            if r.status_code == 404:
                self._set(error=None, latest=None, available=False)
                return dict(self.state)
            r.raise_for_status()
            rel = r.json()
        except Exception as e:
            self.log(f"Update-Prüfung fehlgeschlagen: {e}")
            self._set(error="network")
            return dict(self.state)
        assets = {a["name"]: a for a in rel.get("assets", [])}
        latest = (rel.get("tag_name") or "").lstrip("vV")
        newer = parse_version(latest) > parse_version(__version__)
        self._release = {"exe": assets.get(EXE_ASSET), "sha": assets.get(SHA_ASSET)}
        self._set(latest=latest, available=newer and not rel.get("draft") and not rel.get("prerelease"),
                  notes=(rel.get("body") or "")[:12000], url=rel.get("html_url") or "",
                  published=(rel.get("published_at") or "")[:10], error=None)
        if newer:
            self.log(f"Update verfügbar: {__version__} -> {latest}")
        return dict(self.state)

    def check_async(self, delay: float = 2) -> None:
        threading.Timer(delay, lambda: self.check(force=True)).start()

    # ------------------------------------------------------------------ Installieren
    def install_async(self) -> dict:
        with self.lock:
            if self.state["phase"] in ("download", "ready"):
                return dict(self.state)
            if not self.state["can_install"] or not self.state["available"]:
                return dict(self.state)
            self.state.update(phase="download", progress=0, error=None)
        threading.Thread(target=self._install, daemon=True, name="update").start()
        return dict(self.state)

    def _install(self) -> None:
        import requests
        exe = frozen_exe()
        rel = self._release or {}
        if not rel.get("exe") or not rel.get("sha"):
            return self._fail("noasset")
        new_path = os.path.splitext(exe)[0] + ".new.exe"
        old_path = os.path.splitext(exe)[0] + ".old.exe"
        try:
            expected = requests.get(rel["sha"]["browser_download_url"], timeout=15,
                                    headers={"User-Agent": "ValoScope"}).text.split()[0].strip().lower()
            if not re.fullmatch(r"[0-9a-f]{64}", expected):
                return self._fail("checksum")
            h = hashlib.sha256()
            total = rel["exe"].get("size") or 0
            done = 0
            with requests.get(rel["exe"]["browser_download_url"], stream=True, timeout=30,
                              headers={"User-Agent": "ValoScope"}) as r, open(new_path, "wb") as f:
                r.raise_for_status()
                for chunk in r.iter_content(256 * 1024):
                    f.write(chunk)
                    h.update(chunk)
                    done += len(chunk)
                    if total:
                        self._set(progress=round(100 * done / total))
            if h.hexdigest() != expected:
                os.remove(new_path)
                return self._fail("checksum")
            if os.path.exists(old_path):
                os.remove(old_path)
            os.replace(exe, old_path)          # laufende exe beiseite
            try:
                os.replace(new_path, exe)      # neue exe an ihren Platz
            except OSError:
                os.replace(old_path, exe)      # zurückrollen
                raise
        except PermissionError:
            self._cleanup(new_path)
            return self._fail("permission")
        except Exception as e:
            self.log(f"Update fehlgeschlagen: {e}")
            self._cleanup(new_path)
            return self._fail("network")
        self.log(f"Update auf {self.state['latest']} installiert, Neustart nötig")
        self._set(phase="ready", progress=100)

    def restart(self) -> None:
        """Neue exe starten und diese Instanz beenden."""
        exe = frozen_exe()
        if not exe or self.state["phase"] != "ready":
            return
        env = {k: v for k, v in os.environ.items() if not k.startswith(("_MEI", "_PYI"))}
        env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"   # sonst nutzt die neue exe den Temp-Ordner der alten
        flags = 0x00000008 | 0x00000200              # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
        subprocess.Popen([exe], env=env, creationflags=flags, close_fds=True)
        threading.Timer(0.6, lambda: os._exit(0)).start()

    # ------------------------------------------------------------------ Hilfen
    def _set(self, **kw):
        with self.lock:
            self.state.update(kw)

    def _fail(self, code: str):
        self._set(phase="error", error=code, progress=0)

    @staticmethod
    def _cleanup(path):
        try:
            if os.path.exists(path):
                os.remove(path)
        except OSError:
            pass
