"""ValoScope – eigenes Valorant-Statistik-Tool (Nachfolger-Idee zu VALORANT-rank-yoinker).

Start:
    python main.py            -> Desktop-Fenster (pywebview)
    python main.py --demo     -> Demo mit Fake-Daten, ohne Valorant
    python main.py --browser  -> statt Fenster im Standardbrowser öffnen
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
import time
import webbrowser

from valoscope.content import Content
from valoscope.db import DB
from valoscope.i18n import LANGS
from valoscope.server import make_server
from valoscope.service import Service
from valoscope.updater import Updater, cleanup_old
from valoscope.version import __version__

DEFAULT_CONFIG = {
    "skin_weapon": "Vandal",      # Skin dieser Waffe wird im Live-Match angezeigt
    "live_form": True,            # letzte RR-Änderungen + letztes Match der Mitspieler laden
    "live_form_matches": 1,       # wie viele Match-Details pro Spieler live (mehr = mehr Requests)
    "replay_folder": "",          # leer = %LOCALAPPDATA%\\VALORANT\\Saved\\Demos
    "ui_language": "de",          # de, en, fr, ru – Oberfläche, Hinweise und Agenten-/Map-Namen
    "scout_enemies": False,       # Gegner-Scouting im Live-Match (lädt die letzten Matches der Gegner)
    "infer_enemy_parties": False, # Gegner-Partys aus dem letzten gemeinsamen Match ableiten
    "risk_ack": False,            # Hinweis zu den Live-Funktionen bestätigt
    "show_prediction": True,      # Siegchance im Live-Match anzeigen
    "show_live_tasks": True,      # eigene Aufgaben im Live-Match und im Overlay anzeigen
    "scout_team": False,          # auch das eigene Team scouten (startet schon in der Agentenauswahl)
    "scout_matches": 6,           # wie viele Matches pro Gegner (3–10)
    "update_check": True,         # beim Start auf GitHub nach einer neuen Version suchen
}


def base_dir() -> str:
    return getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))


def data_dir(demo: bool) -> str:
    root = os.getenv("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    d = os.path.join(root, "ValoScope", "demo" if demo else "")
    os.makedirs(d, exist_ok=True)
    return d


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true", help="Fake-Daten statt Riot Client")
    ap.add_argument("--browser", action="store_true", help="im Browser statt im eigenen Fenster öffnen")
    ap.add_argument("--port", type=int, default=0)
    args = ap.parse_args()

    ddir = data_dir(args.demo)
    log_path = os.path.join(ddir, "valoscope.log")

    def log(msg: str) -> None:
        line = f"[{datetime.datetime.now():%H:%M:%S}] {msg}"
        print(line)
        with open(log_path, "a", encoding="utf8") as f:
            f.write(line + "\n")

    cfg_path = os.path.join(ddir, "config.json")
    config = dict(DEFAULT_CONFIG)
    if os.path.exists(cfg_path):
        with open(cfg_path, encoding="utf8") as f:
            config.update(json.load(f))
    # Live-Funktionen nur nach bestätigtem Hinweis: ältere Versionen haben ohne Hinweis eingeschaltet
    if not config.get("risk_ack"):
        config["scout_enemies"] = False
        config["infer_enemy_parties"] = False

    def save_config(c):
        with open(cfg_path, "w", encoding="utf8") as f:
            json.dump(c, f, indent=2)

    if args.demo:
        from valoscope.mock import MockClient, demo_content
        client = MockClient(log)
        content = demo_content(os.path.join(ddir, "cache"))
        db_path = os.path.join(ddir, f"demo-{int(time.time())}.sqlite")
    else:
        from valoscope.riot import RiotClient
        client = RiotClient(log)
        content = Content(os.path.join(ddir, "cache"), log)
        content.load(LANGS.get(config.get("ui_language", "de"), "de-DE"))
        db_path = os.path.join(ddir, "valoscope.sqlite")

    log(f"ValoScope {__version__}")
    cleanup_old()   # Reste eines vorherigen Updates entfernen
    updater = Updater(log, demo=args.demo)
    if config.get("update_check", True):
        updater.check_async()

    service = Service(client, content, DB(db_path), config, log, demo=args.demo)
    service.log_path = log_path
    if args.demo:  # in der Demo gleich die komplette Fake-Historie laden, bevor das Live-Match lädt
        client.connect()
        for older in (False, True, True):
            service.sync_history(older=older)
    service.start()
    overlay_state = {"win": None}

    def toggle_overlay():
        """Overlay-Fenster öffnen oder, wenn es offen ist, schließen. Gibt zurück, ob es jetzt offen ist."""
        import webview
        win = overlay_state["win"]
        if win is not None:
            try:
                win.destroy()
            except Exception:
                pass
            overlay_state["win"] = None
            return False
        win = webview.create_window("ValoScope Overlay", url + "?overlay=1", width=config.get("overlay_w", 460),
                                    height=config.get("overlay_h", 560), on_top=True, min_size=(340, 300),
                                    background_color="#121826")

        def closed():
            overlay_state["win"] = None
        try:
            win.events.closed += closed
        except Exception:
            pass
        overlay_state["win"] = win
        return True

    httpd = make_server(service, os.path.join(base_dir(), "web"), config, save_config, args.port, log,
                        img_dir=os.path.join(ddir, "cache", "img"), updater=updater,
                        overlay=None if args.browser else lambda: toggle_overlay())
    url = f"http://127.0.0.1:{httpd.server_address[1]}/"
    log(f"ValoScope läuft auf {url}")

    if args.browser:
        webbrowser.open(url)
        try:
            while True:
                time.sleep(3600)
        except KeyboardInterrupt:
            pass
        return

    import webview  # pywebview
    try:  # Links wie „Auf GitHub ansehen“ im Standardbrowser öffnen statt in einem App-Fenster
        webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True
    except Exception:
        pass
    if sys.platform == "win32":
        # Eigene Taskleisten-Gruppe, damit Windows das ValoScope-Logo zeigt statt des Python-Logos
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("ValoScope.Desktop")
        except Exception:
            pass
    # Windows (WinForms) braucht eine .ico, Linux/macOS ein PNG
    icon = os.path.join(base_dir(), "assets", "valoscope.ico" if sys.platform == "win32" else "valoscope.png")
    if not os.path.exists(icon):
        icon = None
    webview.create_window("ValoScope", url, width=1400, height=880, min_size=(1000, 640),
                          background_color="#121826")
    try:
        webview.start(icon=icon) if icon else webview.start()
    except TypeError:  # ältere pywebview-Versionen kennen den Parameter nicht
        webview.start()


if __name__ == "__main__":
    main()
