"""Kleiner lokaler HTTP-Server: liefert die Oberfläche und eine JSON-API (nur 127.0.0.1)."""
from __future__ import annotations

import hashlib
import json
import mimetypes
import os
import threading
import traceback

import requests
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse


IMG_HOSTS = ("https://media.valorant-api.com/",)


def make_server(service, web_dir: str, config: dict, save_config, port: int = 0, log=print, img_dir: str = "",
                updater=None, overlay=None):
    if img_dir:
        os.makedirs(img_dir, exist_ok=True)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _host_ok(self) -> bool:
            """Schutz vor DNS-Rebinding: Eine fremde Webseite, deren Domain auf 127.0.0.1 umgebogen wird,
            schickt ihren eigenen Namen im Host-Header mit. Wir antworten nur auf 127.0.0.1/localhost."""
            host = (self.headers.get("Host") or "").strip().lower()
            name = host.rsplit(":", 1)[0] if host.count(":") == 1 else host
            if name not in ("127.0.0.1", "localhost"):
                self.send_error(403)
                return False
            return True

        def _json(self, data, code=200):
            body = json.dumps(data).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _static(self, path):
            path = "index.html" if path in ("", "/") else path.lstrip("/")
            full = os.path.normpath(os.path.join(web_dir, path))
            if not full.startswith(os.path.normpath(web_dir)) or not os.path.isfile(full):
                self.send_error(404)
                return
            with open(full, "rb") as f:
                body = f.read()
            self.send_response(200)
            self.send_header("Content-Type", mimetypes.guess_type(full)[0] or "application/octet-stream")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _img(self, url: str):
            if not url.startswith(IMG_HOSTS) or not img_dir:
                return self.send_error(404)
            path = os.path.join(img_dir, hashlib.sha1(url.encode()).hexdigest() + os.path.splitext(url)[1][:5])
            if not os.path.exists(path):
                try:
                    r = requests.get(url, timeout=15)
                    if not r.ok:
                        return self.send_error(404)
                    with open(path, "wb") as f:
                        f.write(r.content)
                except requests.RequestException:
                    return self.send_error(404)
            with open(path, "rb") as f:
                body = f.read()
            self.send_response(200)
            self.send_header("Content-Type", mimetypes.guess_type(path)[0] or "image/png")
            self.send_header("Cache-Control", "max-age=604800")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if not self._host_ok():
                return
            u = urlparse(self.path)
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            try:
                side = q.get("side", "") if q.get("side") in ("attack", "defense") else ""
                if u.path == "/img":
                    return self._img(q.get("u", ""))
                if u.path == "/api/status":
                    return self._json(service.status())
                if u.path == "/api/live":
                    return self._json(service.live_snapshot())
                if u.path == "/api/stats":
                    return self._json(service.stats(q.get("queue", "all"), int(q.get("limit", 50))))
                if u.path == "/api/ask":
                    return self._json(service.ask(q.get("q", ""), q.get("queue", "all"), int(q.get("limit", 50)), q.get("topic", "")))
                if u.path == "/api/coach":
                    return self._json(service.coach(q.get("agent", ""), q.get("queue", "all"), int(q.get("limit", 100))))
                if u.path == "/api/update":
                    force = q.get("force") == "1"
                    if not force and not config.get("update_check", True):      # automatische Suche ist aus
                        return self._json(dict(updater.state))
                    return self._json(updater.check(force=force))
                if u.path == "/api/utility":
                    return self._json(service.utility(q.get("queue", "all"), int(q.get("limit", 50)),
                                                      q.get("agent", ""), q.get("match", ""), side))
                if u.path == "/api/deaths":
                    return self._json(service.deaths(q.get("queue", "all"), int(q.get("limit", 50)), q.get("match", ""), side))
                if u.path == "/api/agent_help":
                    return self._json(service.agent_help())
                if u.path == "/api/today":
                    return self._json(service.today())
                if u.path == "/api/tasks":
                    return self._json(service.active_tasks())
                if u.path == "/api/progress":
                    return self._json(service.progress(q.get("queue", "all"), int(q.get("limit", 50))))
                if u.path == "/api/fame":
                    return self._json(service.fame(q.get("queue", "all"), q.get("scope", "me")))
                if u.path == "/api/teammates":
                    return self._json(service.teammates(q.get("queue", "all"), int(q.get("limit", 200))))
                if u.path.startswith("/api/playback/"):
                    return self._json(service.playback(u.path.rsplit("/", 1)[1]))
                if u.path.startswith("/api/match/"):
                    return self._json(service.match_detail(u.path.rsplit("/", 1)[1]))
                if u.path.startswith("/api/player/"):
                    return self._json(service.player_detail(u.path.rsplit("/", 1)[1]))
                if u.path == "/api/predictions":
                    return self._json(service.predictions())
                if u.path == "/api/recap":
                    return self._json(service.recap(q.get("match_id", "")))
                if u.path == "/api/config":
                    return self._json(config)
                return self._static(u.path)
            except Exception as e:
                log(traceback.format_exc())
                return self._json({"error": str(e)}, 500)

        def do_POST(self):
            if not self._host_ok():
                return
            u = urlparse(self.path)
            # Nur die eigene Oberfläche darf schreiben: fremde Webseiten können diesen Header nicht
            # ohne Preflight setzen, und Preflights beantworten wir nicht.
            if self.headers.get("X-ValoScope") != "1":
                return self.send_error(403)
            length = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(length) or b"{}")
            if u.path == "/api/update/install":
                return self._json(updater.install_async())
            if u.path == "/api/update/restart":
                updater.restart()
                return self._json({"ok": True})
            if u.path == "/api/overlay":
                # Eigenes kleines Fenster (pywebview); im Browser-Modus öffnet die Oberfläche ein Popup
                if overlay is None:
                    return self._json({"mode": "browser"})
                return self._json({"mode": "window", "open": overlay()})
            if u.path == "/api/replay/show":
                return self._json(service.show_replay(str(body.get("match_id") or "")))
            if u.path == "/api/diagnose":   # POST, damit nur die eigene Oberfläche das Log lesen kann
                return self._json({"text": service.diagnose()})
            if u.path == "/api/task":
                if body.get("action") == "skip":
                    return self._json(service.skip_task(int(body.get("id") or 0)))
                return self.send_error(400)
            if u.path == "/api/sync":
                service.sync_history_async(older=bool(body.get("older")))
                return self._json({"ok": True})
            if u.path == "/api/config":
                # Live-Funktionen mit Risiko erst nach bestätigtem Hinweis
                if not config.get("risk_ack") and not body.get("risk_ack"):
                    for k in ("scout_enemies", "infer_enemy_parties"):
                        if body.get(k) is True:
                            body[k] = False
                lang_changed = "ui_language" in body and body["ui_language"] != config.get("ui_language")
                config.update({k: v for k, v in body.items() if k in config})
                save_config(config)
                if lang_changed:
                    service.on_language_change()
                if body.get("scout_enemies") is True or body.get("scout_team") is True:
                    service.scout_now()
                if "replay_folder" in body and hasattr(service, "_replays"):
                    del service._replays  # Ordner neu einlesen
                return self._json(config)
            self.send_error(404)

    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True, name="http").start()
    return httpd
