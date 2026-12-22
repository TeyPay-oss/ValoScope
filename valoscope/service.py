"""Kernlogik: erkennt den Spielstatus, baut das Live-Match zusammen, synchronisiert die
eigene Match-History und berechnet Statistiken."""
from __future__ import annotations

import functools
import json
import os
import threading
import time
import traceback
import zlib
from collections import defaultdict

from .analysis import derived, parse_match
from .content import BEFORE_ASCENDANT_SEASONS, Content
from .db import DB
from .i18n import queue_name, tr
from .riot import RiotNotRunning

SKIN_SOCKET = "bcef87d6-209b-46c6-8b19-fbe40bd95abc"
SUM_KEYS = ["kills", "deaths", "assists", "score", "rounds", "damage", "hs", "bs", "ls",
            "fk", "fd", "kast", "multi3", "aces", "plants", "defuses", "won"]


def attacking_team_safe(n: int) -> str:
    from .deaths import attacking_team
    return attacking_team(n)


def _slim(it: dict) -> dict:
    """Nur die Felder, die das Frontend für Karte und Liste braucht."""
    keep = ("round", "rt", "dur", "code", "cat", "name", "x", "y", "x1", "y1", "x2", "y2", "owner", "mine", "ally", "side", "post_plant",
            "radius", "verdict", "won", "lost", "thru_death", "thru_kill", "blocked", "pos", "conv", "cast", "buy", "slot",
            "edge", "fix", "shift", "gone", "hit")
    return {k: it[k] for k in keep if k in it and it[k] is not None}


def now_ms() -> int:
    return int(time.time() * 1000)


PAGE_CACHE = 24        # so viele fertige Seiten bleiben im Speicher
RECENT_MATCHES = 50   # so viele Matches lädt der normale Sync (nach jedem Match und per Knopf)

def cached_page(fn):
    """Fertige Seite im Speicher behalten, bis sich Matches, RR oder Replays ändern. So ist ein Tab sofort da,
    und der Hintergrund-Thread kann die Seiten nach einem Match schon vorher berechnen (siehe _warm)."""
    name = fn.__name__

    @functools.wraps(fn)
    def wrap(self, *args):
        key = (name, args, self.lang)
        with self._page_guard:
            lock = self._page_locks.setdefault(key, threading.Lock())
            pos = {"deaths": 2, "utility": 3}.get(name)
            if pos is None or not args[pos:pos + 1] or not args[pos]:     # einzelne Matches nicht vorberechnen
                self._page_args[name] = args
        with lock:      # gleiche Anfrage nicht doppelt rechnen
            version = self._page_version(name)
            hit = self._pages.get(key)
            if hit and hit[0] == version:
                return hit[1]
            out = fn(self, *args)
            if not (out.get("empty") and not self.client.puuid) and not out.get("pending"):
                with self._page_guard:
                    self._pages.pop(key, None)
                    self._pages[key] = (version, out)
                    while len(self._pages) > PAGE_CACHE:
                        self._pages.pop(next(iter(self._pages)))
            return out
    return wrap


class Service:
    def __init__(self, client, content: Content, db: DB, config: dict, log=print, demo=False):
        self.client = client
        self.content = content
        self.db = db
        self.config = config
        self.log = log
        self.demo = demo
        self.state = "OFFLINE"
        self.status_msg = "Starte…"
        self.live: dict = {"state": "OFFLINE", "players": []}
        self.live_version = 0
        self._live_key = None
        self._lock = threading.RLock()
        self._mmr_cache: dict[str, tuple[float, dict]] = {}
        self.sync_info = {"running": False, "last": None, "new": 0, "history_offset": 0}
        self._stop = threading.Event()
        # Versionen: steigen, sobald es neue Daten gibt. Die Oberfläche lädt dann von selbst neu.
        self.data_version = 0       # Matches, RR, Aufgaben
        self.util_version = 0       # ausgewertete Replays
        self.after_match = ""       # "wait": Details des letzten Matches fehlen noch
        self._played = ("", "")     # (Match-ID, Modus) des laufenden Matches
        self._finishing: set[str] = set()
        self._page_guard = threading.Lock()
        self._page_locks: dict = {}
        self._pages: dict = {}
        # Startwerte = Voreinstellung der Oberfläche; danach die zuletzt benutzten Filter
        self._page_args = {"stats": ("competitive", 50), "coach": ("", "competitive", 100),
                           "deaths": ("competitive", 50, "", ""), "utility": ("competitive", 100, "", "", "")}
        self._ev_cache: dict = {}
        self._util_urgent = 0.0     # bis dahin auch während eines Matches auswerten (Utility-Seite ist offen)
        self._util_tries: dict[str, int] = {}
        self.content.ui_lang = self.lang

    @property
    def lang(self) -> str:
        return self.config.get("ui_language", "de")

    def on_language_change(self) -> None:
        """Spielinhalte in der neuen Sprache laden und das Live-Match neu aufbauen."""
        from .i18n import LANGS

        self.content.ui_lang = self.lang
        self._mmr_cache.clear()

        def work():
            if not self.demo:
                try:
                    self.content.load(LANGS.get(self.lang, "de-DE"))
                except Exception:
                    self.log("Konnte Inhalte in neuer Sprache nicht laden:\n" + traceback.format_exc())
            self._live_key = None
            self._pages.clear()
            self.data_version += 1
        threading.Thread(target=work, daemon=True).start()

    def qn(self, queue_id: str) -> str:
        return queue_name(self.lang, queue_id)

    # ================================================================ Loop
    def start(self) -> None:
        threading.Thread(target=self._loop, daemon=True, name="poll").start()
        threading.Thread(target=self._background, daemon=True, name="background").start()

    def _loop(self) -> None:
        last_state = None
        while not self._stop.is_set():
            try:
                if not self.client.connected:
                    self.status_msg = "Warte auf Riot Client / Valorant…"
                    self.client.connect()
                    self.content.load_acts(self.client.content())
                    self.status_msg = "Verbunden"
                    self.data_version += 1
                    self.sync_history_async()
                state, priv = self.client.game_state()
                self.state = state
                if state != last_state:
                    self.log(f"Status: {last_state} -> {state}")
                    last_state = state
                if state != "INGAME" and self._played[0]:
                    self._finish_match_async(*self._played)
                    self._played = ("", "")
                if state in ("PREGAME", "INGAME"):
                    self._update_live(state)
                elif self.live.get("state") != state:
                    with self._lock:
                        self.live = {"state": state, "players": []}
                        self._live_key = None
                        self.live_version += 1
            except RiotNotRunning as e:
                self.state = "OFFLINE"
                self.status_msg = str(e)
                self.client.puuid = ""
                self.client.lockfile = None
                last_state = None
                self._stop.wait(5)
                continue
            except Exception:
                self.log("Fehler im Poll-Loop:\n" + traceback.format_exc())
            self._stop.wait(2)

    # ================================================================ Nach dem Match
    def _finish_match_async(self, match_id: str, queue: str) -> None:
        with self._lock:
            if match_id in self._finishing:
                return
            self._finishing.add(match_id)
        threading.Thread(target=self._finish_match, args=(match_id, queue), daemon=True, name="after-match").start()

    def _finish_match(self, match_id: str, queue: str) -> None:
        """Fragt Riot so lange nach dem Match, bis es da ist: erst alle 3 s, später seltener. Danach das RR."""
        start = time.time()
        limit = 900 if queue else 120       # ohne Modus: Schießstand oder eigenes Spiel, oft ohne Match-Details
        try:
            if self.db.has_match(match_id):
                return
            self.after_match = "wait"
            saved = False
            while not saved and time.time() - start < limit and not self._stop.is_set():
                age = time.time() - start
                try:
                    md = self.client.match_details(match_id) if self.client.connected else None
                except RiotNotRunning:
                    md = None
                info = (md or {}).get("matchInfo")
                if info and (info.get("isCompleted") or age > 60):
                    self.db.save_match(parse_match(md), md)
                    saved = True
                    self.after_match = ""
                    self.log(f"Match geladen, {age:.0f} s nach dem Ende")
                    self._new_data()
                    break
                self._stop.wait(3 if age < 60 else 8 if age < 300 else 30)
            self.after_match = ""
            if not saved:
                self.log("Match-Details kamen nicht, der nächste Sync versucht es erneut")
            elif queue == "competitive":
                rr_start = time.time()
                while time.time() - rr_start < 180 and not self._stop.is_set():
                    try:
                        upd = (self.client.competitive_updates(self.client.puuid, 0, 5) or {}).get("Matches", [])
                    except RiotNotRunning:
                        upd = []
                    if any(u.get("MatchID") == match_id for u in upd):
                        if self.db.save_rr(self.client.puuid, upd):
                            self._new_data()
                        break
                    self._stop.wait(4)
        except Exception:
            self.log("Fehler nach dem Match:\n" + traceback.format_exc())
        finally:
            self.after_match = ""
            with self._lock:
                self._finishing.discard(match_id)

    def _new_data(self) -> None:
        """Neue Matches oder RR: Aufgaben abrechnen, dann der Oberfläche Bescheid geben."""
        try:
            self._fill_clutches(5)      # ältere Matches holt der Hintergrund-Thread nach
        except Exception:
            self.log("Fehler bei den Clutches:\n" + traceback.format_exc())
        try:
            self.update_tasks()
        except Exception:
            self.log("Fehler bei den Aufgaben:\n" + traceback.format_exc())
        self.data_version += 1

    # ================================================================ Hintergrund
    def _background(self) -> None:
        """Wertet neue Replays aus und berechnet die Seiten vor, damit sie beim Öffnen schon fertig sind."""
        warmed = None
        while not self._stop.is_set():
            try:
                if self.client.puuid:
                    self._start_util_worker(fresh=True)
                    if self.state != "INGAME" and self._fill_clutches():
                        self.data_version += 1
                    version = (self.data_version, self.util_version, self.lang)
                    if version != warmed and self.state != "INGAME" and not self.sync_info["running"]:
                        self._warm()
                        warmed = version
            except Exception:
                self.log("Fehler im Hintergrund:\n" + traceback.format_exc())
            for _ in range(8):      # alle 8 s nach neuen Replays sehen, auf neue Matches sofort reagieren
                if self._stop.wait(1) or (warmed and warmed[0] != self.data_version):
                    break

    def _fill_clutches(self, limit: int = -1) -> int:
        """Clutches für eigene Matches berechnen, bei denen sie noch fehlen (neueste zuerst)."""
        from .clutch import VERSION, clutches
        me, n = self.client.puuid, 0
        todo = self.db.q("SELECT m.match_id FROM match_players mp JOIN matches m USING(match_id) LEFT JOIN clutches c"
                         " ON c.match_id = mp.match_id AND c.puuid = mp.puuid WHERE mp.puuid = ? AND m.raw IS NOT NULL"
                         " AND (c.version IS NULL OR c.version <> ?) ORDER BY m.start_ms DESC LIMIT ?", (me, VERSION, limit))
        for r in todo:
            if limit < 0 and self.state == "INGAME" and not self.demo:
                break
            md = self._get_match(r["match_id"])
            try:
                found = clutches(md)
            except Exception:
                self.log(f"Clutches fehlgeschlagen: {r['match_id']}\n" + traceback.format_exc())
                found = {}
            subs = {p["subject"] for p in md.get("players", [])} | {me}
            self.db.save_clutches(r["match_id"], VERSION, {s: found.get(s, []) for s in subs})
            n += 1
        return n

    def _warm(self) -> None:
        t0 = time.time()
        if self.data_version:
            self._prepare_halves()
        busy = self._util_pending()
        for name in ("stats", "coach", "deaths", "utility"):
            if self.state == "INGAME" or (name == "utility" and busy):
                continue
            getattr(self, name)(*self._page_args[name])
        if time.time() - t0 > 0.5:
            self.log(f"Seiten vorbereitet in {time.time() - t0:.1f} s")

    def _page_version(self, name: str) -> tuple:
        return (self.data_version, self.util_version) if name == "utility" else (self.data_version,)

    # ================================================================ Live-Match
    def _update_live(self, state: str) -> None:
        match = self.client.pregame_match() if state == "PREGAME" else self.client.coregame_match()
        if not match:
            if state == "INGAME" and self._played[0]:      # schon auf der Ergebnisseite: gleich nachfragen
                self._finish_match_async(*self._played)
            return
        if state == "INGAME":
            self._played = (match["MatchID"], (match.get("MatchmakingData") or {}).get("QueueID", ""))
        key = (state, match["ID"] if state == "PREGAME" else match["MatchID"])
        if key == self._live_key:
            if state == "PREGAME":  # Agentenauswahl ändert sich laufend
                self._refresh_pregame_agents(match)
            return
        self._live_key = key
        base = self._build_live_base(state, match)
        with self._lock:
            self.live = base
            self.live_version += 1
        threading.Thread(target=self._enrich_live, args=(key, match), daemon=True).start()

    def _my_party_members(self) -> set[str]:
        members = {self.client.puuid}
        try:
            party = self.client.own_party()
            for m in (party or {}).get("Members", []):
                members.add(m.get("Subject"))
        except Exception:
            pass
        return members

    def _build_live_base(self, state: str, match: dict) -> dict:
        me = self.client.puuid
        if state == "PREGAME":
            raw_players = [dict(p, TeamID=match.get("AllyTeam", {}).get("TeamID", "Blue"))
                           for p in match.get("AllyTeam", {}).get("Players", [])]
            queue = match.get("QueueID", "")
            match_id = match["ID"]
        else:
            raw_players = match.get("Players", [])
            queue = (match.get("MatchmakingData") or {}).get("QueueID", "")
            match_id = match["MatchID"]
        my_team = next((p.get("TeamID") for p in raw_players if p["Subject"] == me), "Blue")
        my_party = self._my_party_members()
        party_of = self.client.party_ids()

        # Party-Gruppen (nur Gruppen mit >= 2 Spielern im Match)
        groups = defaultdict(list)
        for p in raw_players:
            pid = party_of.get(p["Subject"])
            if p["Subject"] in my_party:
                pid = "__mine__"
            if pid:
                groups[pid].append(p["Subject"])
        party_index, n = {}, 0
        for pid, subs in groups.items():
            if len(subs) >= 2:
                n += 1
                for s in subs:
                    party_index[s] = 0 if pid == "__mine__" else n

        players = []
        for p in raw_players:
            ident = p.get("PlayerIdentity") or {}
            sub = p["Subject"]
            trusted = sub == me or sub in my_party
            hidden = bool(ident.get("Incognito")) and not trusted
            hide_level = bool(ident.get("HideAccountLevel")) and not trusted
            players.append({
                "puuid": sub,
                "me": sub == me,
                "side": "ally" if p.get("TeamID") == my_team else "enemy",
                "agent": self.content.agent(p.get("CharacterID")),
                "agent_id": (p.get("CharacterID") or "").lower(),
                "locked": p.get("CharacterSelectionState") == "locked",
                "hidden": hidden,
                "incognito": bool(ident.get("Incognito")),
                "name": None,
                "level": None if hide_level else ident.get("AccountLevel"),
                "party": party_index.get(sub),
                "rank": None, "peak": None, "act": None, "form": None,
                "encounters": None, "skin": None, "loading": True,
            })
        players.sort(key=lambda x: (x["side"] != "ally", -(x["level"] or 0)))
        return {
            "state": state,
            "match_id": match_id,
            "queue": self.qn(queue),
            "queue_id": queue,
            "map": self.content.map(match.get("MapID")),
            "map_id": match.get("MapID") or "",
            "server": (match.get("GamePodID") or "").split("-")[-2] if match.get("GamePodID") else "",
            "act": self.content.act_label(self.content.current_act),
            "players": players,
            # alle Rang-Stufen, damit auch ein Ø-Rang, den kein Spieler hat, sein Icon bekommt
            "tiers": {t: self.content.tier(t) for t in range(3, 28)},
        }

    def _refresh_pregame_agents(self, match: dict) -> None:
        by_sub = {p["Subject"]: p for p in match.get("AllyTeam", {}).get("Players", [])}
        changed = False
        with self._lock:
            for pl in self.live.get("players", []):
                p = by_sub.get(pl["puuid"])
                if not p:
                    continue
                aid = (p.get("CharacterID") or "").lower()
                locked = p.get("CharacterSelectionState") == "locked"
                if aid != pl["agent_id"] or locked != pl["locked"]:
                    pl["agent_id"], pl["locked"] = aid, locked
                    pl["agent"] = self.content.agent(aid)
                    changed = True
            if changed:
                self.live_version += 1

    def _set_player(self, key, puuid: str, **fields) -> None:
        with self._lock:
            if self._live_key != key:
                return
            for pl in self.live["players"]:
                if pl["puuid"] == puuid:
                    pl.update(fields)
            self.live_version += 1

    def _enrich_live(self, key, match: dict) -> None:
        try:
            players = [dict(p) for p in self.live["players"]]
            match_id = key[1]
            # Namen nur für sichtbare Spieler abfragen
            visible = [p["puuid"] for p in players if not p["hidden"]]
            names = self.client.names(visible)
            party_names = {p["puuid"]: names[p["puuid"]] for p in players
                           if p["puuid"] in names and p.get("party") == 0 and not p["me"]}
            if party_names:
                self.db.set_player_names(party_names)
            for p in players:
                if p["puuid"] in names:
                    self._set_player(key, p["puuid"], name=names[p["puuid"]])
                    if not p["incognito"]:   # Party-Mitglieder im Streamer-Modus nicht als öffentlich merken
                        self.db.mark_public(p["puuid"], names[p["puuid"]], now_ms())

            # Skins (nur im Spiel verfügbar)
            if key[0] == "INGAME":
                self._load_skins(key, match_id)

            # Begegnungen aus der eigenen Datenbank
            for p in players:
                if p["hidden"] or p["me"]:
                    continue
                enc = self.db.one(
                    "SELECT COUNT(*) AS n, SUM(relation='ally') AS ally, SUM(relation='enemy') AS enemy,"
                    " MAX(seen_ms) AS last FROM encounters WHERE puuid=? AND match_id<>?",
                    (p["puuid"], match_id))
                shared = self._shared_history(p["puuid"], match_id)
                if enc and enc["n"] or shared:
                    enc = dict(enc or {}, n=(enc or {}).get("n") or 0)
                    if shared:
                        enc["shared"] = shared
                    self._set_player(key, p["puuid"], encounters=enc)
                self.db.add_encounter(p["puuid"], match_id, now_ms(), p["side"], p["agent_id"])

            # Rang + Form, eigene Seite zuerst
            for p in players:
                if self._live_key != key:
                    return
                rank = self._rank_info(p["puuid"], full=not p["hidden"])
                self._set_player(key, p["puuid"], **rank)
                if not p["hidden"] and self.config.get("live_form", True):
                    self._set_player(key, p["puuid"], form=self._form(p["puuid"]))
                self._set_player(key, p["puuid"], loading=False)

            # Partys, die der Client nicht zeigt, aus dem letzten gemeinsamen Match ableiten
            if key[0] == "INGAME":
                self._infer_parties(key, players)
            self._update_prediction(key)
            # Scouting (Einstellungen): eigenes Team schon in der Agentenauswahl, Gegner erst im Spiel
            sides = self._scout_sides(key)
            if sides:
                self._scout_lobby(key, players, sides)
        except RiotNotRunning:
            pass
        except Exception:
            self.log("Fehler beim Laden der Spielerdaten:\n" + traceback.format_exc())

    # ---------------------------------------------------------------- Scouting
    def _infer_parties(self, key, players: list[dict]) -> None:
        """Partys über das letzte Match ableiten.

        Presence-Daten (wie bei VRY) zeigen Partys nur für Spieler, deren Status der eigene Client sieht.
        Riot speichert aber in jedem Match die Party-ID jedes Spielers: Haben mehrere Spieler ihr letztes Match
        vor Kurzem gemeinsam in derselben Party gespielt, sind sie sehr wahrscheinlich wieder zusammen.
        Spieler im Streamer-Modus bleiben außen vor (keine Historie für versteckte Spieler)."""
        with self._lock:
            if self._live_key != key:
                return
            live_players = {p["puuid"]: p for p in self.live.get("players", [])}
        enemies_ok = self.config.get("infer_enemy_parties", False)
        cands = [p for p in players if live_players.get(p["puuid"], {}).get("party") is None and not p["hidden"]
                 and (enemies_ok or live_players.get(p["puuid"], {}).get("side") != "enemy")]
        if len(cands) < 2:
            return
        last = {}
        cutoff = now_ms() - 3 * 3600 * 1000
        for p in cands:
            if self._live_key != key:
                return
            try:
                hist = (self.client.match_history(p["puuid"], 0, 1) or {}).get("History", [])
            except RiotNotRunning:
                raise
            except Exception:
                continue
            if hist and (hist[0].get("GameStartTime") or 0) >= cutoff:
                last[p["puuid"]] = hist[0]["MatchID"]
        by_match = defaultdict(list)
        for puuid, mid in last.items():
            by_match[mid].append(puuid)
        side_of = {p["puuid"]: p["side"] for p in players}
        groups = []
        for mid, subs in by_match.items():
            if len(subs) < 2:
                continue
            md = self._get_match(mid)
            if not md:
                continue
            pid = {pl["subject"]: pl.get("partyId") for pl in md.get("players", [])}
            same = defaultdict(list)
            for sub in subs:
                if pid.get(sub):
                    same[(pid[sub], side_of[sub])].append(sub)
            groups += [g for g in same.values() if len(g) >= 2]
        if not groups:
            return
        with self._lock:
            if self._live_key != key:
                return
            used = [p.get("party") for p in self.live["players"] if p.get("party") is not None]
            n = max(used, default=0)
            for g in groups:
                n += 1
                for p in self.live["players"]:
                    if p["puuid"] in g:
                        p["party"], p["party_guess"] = n, True
            self.live_version += 1

    def _scout_sides(self, key) -> list[str]:
        sides = []
        if self.config.get("scout_team", False):
            sides.append("ally")
        if key[0] == "INGAME" and self.config.get("scout_enemies", False):
            sides.append("enemy")
        return sides

    def _scout_lobby(self, key, players: list[dict], sides: list[str]) -> None:
        from .scout import team_summary
        todo = [p for p in players if p["side"] in sides and not p["hidden"]]
        with self._lock:   # schon fertige Profile (z. B. Mitspieler aus der Agentenauswahl) nicht neu laden
            done = {p["puuid"] for p in self.live.get("players", []) if (p.get("scout") or {}).get("n") is not None}
        todo = [p for p in todo if p["puuid"] not in done]
        for p in todo:
            self._set_player(key, p["puuid"], scout={"loading": True})
        # Gegner zuerst, wenn beide Seiten geladen werden
        for p in sorted(todo, key=lambda p: p["side"] != "enemy"):
            if self._live_key != key:
                return
            try:
                prof = self._scout(p["puuid"], self.live.get("map_id", ""), p["agent_id"])
            except RiotNotRunning:
                raise
            except Exception:
                self.log("Scouting fehlgeschlagen:\n" + traceback.format_exc())
                prof = {"n": 0, "tips": [], "error": True}
            self._set_player(key, p["puuid"], scout=prof)
            self._update_prediction(key)
        with self._lock:
            if self._live_key != key:
                return
            for side, field in (("enemy", "scout_team"), ("ally", "scout_allies")):
                profs = [p["scout"] for p in self.live.get("players", [])
                         if p["side"] == side and (p.get("scout") or {}).get("n")]
                if profs:
                    self.live[field] = team_summary(profs, self.lang, side)
            self.live_version += 1

    def _update_prediction(self, key) -> None:
        from .prediction import predict
        with self._lock:
            if self._live_key != key or self.live.get("state") != "INGAME":
                return
            pr = predict(self.live.get("players", []), self.lang,
                         tier_name=lambda t: self.content.tier(t)["name"])
            self.live["prediction"] = pr
            self.live_version += 1
            match_id, queue = self.live.get("match_id"), self.live.get("queue_id", "")
        if pr and match_id:
            # mitschreiben, um später zu prüfen, ob die Siegchance stimmt (letzter Stand zählt)
            self.db.save_prediction(match_id, self.client.puuid, now_ms(), queue, pr["ally"],
                                    [{"key": f["key"], "pp": f["pp"]} for f in pr["factors"]])

    def scout_now(self) -> None:
        """Scouting für das laufende Match nachholen (z. B. nach Einschalten in den Einstellungen)."""
        with self._lock:
            key, live = self._live_key, self.live
        if not key or not live.get("players"):
            return
        sides = self._scout_sides(key)
        if not sides:
            return
        players = [dict(p) for p in live["players"]]

        def run():
            try:
                self._scout_lobby(key, players, sides)
            except Exception:
                self.log("Scouting fehlgeschlagen:\n" + traceback.format_exc())
        threading.Thread(target=run, daemon=True, name="scout").start()

    def _scout(self, puuid: str, map_id: str, agent_id: str) -> dict:
        from .scout import SCOUT_QUEUES, profile
        cache = self.__dict__.setdefault("_scout_cache", {})
        hit = cache.get(puuid)
        if hit and time.time() - hit[0] < 900:
            matches = hit[1]
        else:
            n = max(3, min(10, int(self.config.get("scout_matches", 6))))
            hist = (self.client.match_history(puuid, 0, 20) or {}).get("History", [])
            ids = [h["MatchID"] for h in hist if (h.get("QueueID") or "") in SCOUT_QUEUES][:n]
            matches = [m for m in (self._get_match(i) for i in ids) if m and m.get("matchInfo")]
            cache[puuid] = (time.time(), matches)
        return profile(matches, puuid, map_id, agent_id, self.content, self.lang)

    def _load_skins(self, key, match_id: str) -> None:
        weapon_name = self.config.get("skin_weapon", "Vandal").lower()
        weapon_id = next((u for u, n in self.content.weapons.items() if n.lower() == weapon_name), None)
        data = self.client.coregame_loadouts(match_id) or {}
        for lo in data.get("Loadouts", []):
            loadout = lo.get("Loadout") or {}
            items = loadout.get("Items") or {}
            item = items.get(weapon_id) if weapon_id else None
            if not item:
                continue
            skin_id = ((item.get("Sockets") or {}).get(SKIN_SOCKET) or {}).get("Item", {}).get("ID", "")
            skin = self.content.skins.get(skin_id.lower())
            if skin:
                self._set_player(key, loadout.get("Subject"), skin=skin)

    # ---------------------------------------------------------------- Rang
    def _mmr(self, puuid: str) -> dict:
        cached = self._mmr_cache.get(puuid)
        if cached and time.time() - cached[0] < 300:
            return cached[1]
        data = self.client.mmr(puuid) or {}
        self._mmr_cache[puuid] = (time.time(), data)
        return data

    def _rank_info(self, puuid: str, full: bool = True) -> dict:
        data = self._mmr(puuid)
        comp = (data.get("QueueSkills") or {}).get("competitive") or {}
        seasons = comp.get("SeasonalInfoBySeasonID") or {}
        act_id = self.content.current_act or (data.get("LatestCompetitiveUpdate") or {}).get("SeasonID", "")
        cur = seasons.get(act_id) or {}
        tier = cur.get("CompetitiveTier", 0) or 0
        rank = dict(self.content.tier(tier), rr=cur.get("RankedRating", 0),
                    leaderboard=cur.get("LeaderboardRank", 0))
        out = {"rank": rank}
        if not full:
            return out
        peak_tier, peak_season = 0, ""
        acts = []
        for sid, s in seasons.items():
            best = 0
            for t in (s.get("WinsByTier") or {}):
                t = int(t)
                if sid in BEFORE_ASCENDANT_SEASONS and t > 20:
                    t += 3
                best = max(best, t)
            if best > peak_tier:
                peak_tier, peak_season = best, sid
            if s.get("NumberOfGames"):
                acts.append({"act": self.content.act_label(sid) or sid[:8],
                             "start": self.content.acts.get(sid, {}).get("start", ""),
                             "final": self.content.tier(s.get("CompetitiveTier", 0)),
                             "peak": self.content.tier(best),
                             "games": s.get("NumberOfGames", 0),
                             "wins": s.get("NumberOfWinsWithPlacements", 0)})
        games = cur.get("NumberOfGames", 0) or 0
        wins = cur.get("NumberOfWinsWithPlacements", 0) or 0
        out["peak"] = dict(self.content.tier(peak_tier), act=self.content.act_label(peak_season))
        out["act"] = {"games": games, "wins": wins,
                      "wr": round(100 * wins / games) if games else None}
        out["act_history"] = sorted(acts, key=lambda a: a["start"])
        return out

    # ---------------------------------------------------------------- Form
    def _get_match(self, match_id: str) -> dict | None:
        """Match-Details aus der DB oder von Riot (und dann speichern)."""
        row = self.db.one("SELECT raw FROM matches WHERE match_id=?", (match_id,))
        if row and row["raw"]:
            return json.loads(zlib.decompress(row["raw"]))
        md = self.client.match_details(match_id)
        if md and md.get("matchInfo"):
            self.db.save_match(parse_match(md), md)
        return md

    def _player_row(self, match_id: str, puuid: str) -> dict | None:
        return self.db.one(
            "SELECT mp.*, m.map_id, m.queue, m.start_ms, m.score_red, m.score_blue FROM match_players mp"
            " JOIN matches m USING(match_id) WHERE mp.match_id=? AND mp.puuid=?", (match_id, puuid))

    def _form(self, puuid: str, n_details: int | None = None) -> dict:
        n_details = n_details if n_details is not None else self.config.get("live_form_matches", 1)
        upd = (self.client.competitive_updates(puuid, 0, 10) or {}).get("Matches", [])
        form = {"rr": [u.get("RankedRatingEarned", 0) for u in upd],
                "afk": sum(1 for u in upd if u.get("AFKPenalty")), "matches": []}
        for u in upd[:n_details]:
            if not self._get_match(u["MatchID"]):
                continue
            row = self._player_row(u["MatchID"], puuid)
            if row:
                form["matches"].append(self._match_summary(row, rr=u.get("RankedRatingEarned")))
        return form

    def _match_summary(self, row: dict, rr=None) -> dict:
        my_score = row["score_red"] if row["team"] == "Red" else row["score_blue"]
        other = row["score_blue"] if row["team"] == "Red" else row["score_red"]
        return dict(derived(row), match_id=row["match_id"], won=bool(row["won"]),
                    draw=my_score == other, score=f"{my_score}:{other}",
                    kills=row["kills"], deaths=row["deaths"], assists=row["assists"],
                    agent=self.content.agent(row["agent"]), map=self.content.map(row["map_id"])["name"],
                    queue=self.qn(row["queue"]), start_ms=row["start_ms"], rr=rr)

    # ---------------------------------------------------------------- Spieler-Detail
    def player_detail(self, puuid: str) -> dict:
        with self._lock:
            pl = next((p for p in self.live.get("players", []) if p["puuid"] == puuid), None)
        public = self.db.one("SELECT 1 AS x FROM public_players WHERE puuid=?", (puuid,))
        if puuid != self.client.puuid and (pl is None or pl["hidden"]) and not public:
            return {"error": tr(self.lang, "Dieser Spieler ist im Streamer-Modus – keine Details.")}
        out = self._rank_info(puuid, full=True)
        out["form"] = self._form(puuid, n_details=5)
        out["name"] = (pl or {}).get("name") or (public and self.db.public_names().get(puuid))
        return out

    # ================================================================ History-Sync
    def sync_history_async(self, older: bool = False) -> None:
        if self.sync_info["running"]:
            return
        threading.Thread(target=self.sync_history, args=(older,), daemon=True).start()

    def sync_history(self, older: bool = False) -> None:
        if not self.client.connected:
            self.sync_info.update(last=now_ms(), new=0, found=0, older=older, error="offline")
            return
        self.sync_info.update(running=True, older=older, error=None)
        new = found = 0
        rr_new = False
        try:
            me = self.client.puuid
            # Normal: die letzten RECENT_MATCHES; "ältere": je 20 weitere ab dem bisherigen Stand.
            # Riot liefert pro Anfrage höchstens 20 Einträge, deshalb in Seiten zu 20.
            start = max(self.sync_info["history_offset"], RECENT_MATCHES) if older else 0
            end = start + 20 if older else RECENT_MATCHES
            for a in range(start, end, 20):
                b = min(a + 20, end)
                hist = (self.client.match_history(me, a, b) or {}).get("History", [])
                found += len(hist)
                for h in hist:
                    if not self.db.has_match(h["MatchID"]):
                        md = self.client.match_details(h["MatchID"])
                        if md and md.get("matchInfo"):
                            self.db.save_match(parse_match(md), md)
                            new += 1
                upd = (self.client.competitive_updates(me, a, b) or {}).get("Matches", [])
                rr_new = self.db.save_rr(me, upd) or rr_new
                if len(hist) < b - a:      # Ende der Historie erreicht
                    break
            if older:
                self.sync_info["history_offset"] = end
            elif self.sync_info["history_offset"] < RECENT_MATCHES:
                self.sync_info["history_offset"] = RECENT_MATCHES
        except RiotNotRunning:
            self.sync_info["error"] = "offline"
        except Exception:
            self.sync_info["error"] = "failed"
            self.log("Fehler beim Sync:\n" + traceback.format_exc())
        finally:
            self.sync_info.update(running=False, last=now_ms(), new=new, found=found)
            self.log(f"History-Sync fertig: {new} neue Matches")
            if new or rr_new:
                self._new_data()

    # ================================================================ Statistiken
    @cached_page
    def stats(self, queue: str = "all", limit: int = 50) -> dict:
        me = self.client.puuid
        if not me:
            return {"empty": True}
        where, args = "mp.puuid=? AND m.completed=1", [me]
        if queue != "all":
            where += " AND m.queue=?"
            args.append(queue)
        rows = self.db.q(
            f"SELECT mp.*, m.map_id, m.queue, m.start_ms, m.score_red, m.score_blue, m.length_ms"
            f" FROM match_players mp JOIN matches m USING(match_id) WHERE {where}"
            f" ORDER BY m.start_ms DESC LIMIT ?", args + [limit])
        if not rows:
            return {"empty": True, "queues": self._queues(me)}
        rr = {r["match_id"]: r for r in self.db.q("SELECT * FROM rr_updates WHERE puuid=?", (me,))}

        def summarize(rs):
            tot = {k: sum(r[k] for r in rs) for k in SUM_KEYS}
            d = derived(tot)
            d.update(matches=len(rs), wins=tot["won"],
                     wr=round(100 * tot["won"] / len(rs)) if rs else 0,
                     fk=tot["fk"], fd=tot["fd"], multi3=tot["multi3"], aces=tot["aces"],
                     fk_per_round=round(tot["fk"] / max(tot["rounds"], 1), 3),
                     fd_per_round=round(tot["fd"] / max(tot["rounds"], 1), 3),
                     kills=tot["kills"], deaths=tot["deaths"], assists=tot["assists"])
            return d

        def group(keyfn, labelfn):
            g = defaultdict(list)
            for r in rows:
                g[keyfn(r)].append(r)
            out = [dict(summarize(rs), key=k, **labelfn(k)) for k, rs in g.items()]
            return sorted(out, key=lambda x: -x["matches"])

        # Mitspieler aus der eigenen Party
        mates = defaultdict(lambda: {"n": 0, "wins": 0, "name": ""})
        party_rows = self.db.q(
            "SELECT o.puuid, o.name, mp.won FROM match_players mp JOIN match_players o"
            " ON o.match_id=mp.match_id AND o.party=mp.party AND o.puuid<>mp.puuid"
            " WHERE mp.puuid=? AND mp.party<>''", (me,))
        for r in party_rows:
            mates[r["puuid"]]["n"] += 1
            mates[r["puuid"]]["wins"] += r["won"]
            mates[r["puuid"]]["name"] = r["name"] or mates[r["puuid"]]["name"]
        mates_list = sorted(({"puuid": k, **v, "wr": round(100 * v["wins"] / v["n"])}
                             for k, v in mates.items() if v["n"] >= 2), key=lambda x: -x["n"])[:8]

        rr_series = [{"match_id": u["match_id"], "start_ms": u["start_ms"],
                      "value": u["tier_after"] * 100 + u["rr_after"],
                      "tier": self.content.tier(u["tier_after"]), "rr": u["rr_after"],
                      "earned": u["rr_earned"], "map": self.content.map(u["map_id"])["name"],
                      "season": u["season"]}
                     for u in sorted(rr.values(), key=lambda u: u["start_ms"])][-150:]

        recent = []
        replays = self.replay_index()
        for r in rows[:25]:
            s = self._match_summary(r, rr=(rr.get(r["match_id"]) or {}).get("rr_earned"))
            s["replay"] = r["match_id"] in replays
            recent.append(s)

        from .clutch import summary as clutch_summary
        found = {c["match_id"]: json.loads(c["data"]) for c in
                 self.db.q("SELECT match_id, data FROM clutches WHERE puuid = ?", (me,))}
        clutch = clutch_summary([{"match_id": r["match_id"], "map": self.content.map(r["map_id"])["name"],
                                  "start_ms": r["start_ms"], "list": found[r["match_id"]]} for r in rows if r["match_id"] in found])

        return {
            "empty": False,
            "clutches": clutch,
            "queues": self._queues(me),
            "summary": summarize(rows),
            "last10": summarize(rows[:10]) if len(rows) > 10 else None,
            "by_map": group(lambda r: r["map_id"], lambda k: {"name": self.content.map(k)["name"]}),
            "by_agent": group(lambda r: r["agent"], lambda k: {"agent": self.content.agent(k)}),
            "rr_series": rr_series,
            "current_act": self.content.current_act,
            "recent": recent,
            "mates": mates_list,
            "current_rank": self._rank_info(me, full=True),
        }

    # ================================================================ Replays (.vrf)
    def replay_index(self, fresh: bool = False) -> dict:
        """match_id -> Replay-Info aus dem Valorant-Demos-Ordner (gecacht, 30 s)."""
        from .replay import scan
        now = time.time()
        if fresh or not hasattr(self, "_replays") or now - self._replays[0] > 30:
            before = set(self._replays[1]) if hasattr(self, "_replays") else None
            if self.demo:
                from .mock import demo_replay_index
                idx = demo_replay_index(self.db)
            else:
                folder = self.config.get("replay_folder") or None
                idx = {r["match_id"]: r for r in scan(folder)}
            self._replays = (now, idx)
            if before is not None and before != set(idx):
                self.data_version += 1      # Matchliste zeigt, wozu es ein Replay gibt
        return self._replays[1]

    # ================================================================ Utility aus Replays
    def _util_missing(self) -> list[dict]:
        from .utility import VERSION
        out = []
        for mid, r in self.replay_index().items():
            row = self.db.replay_state(mid) if not self.demo else None
            if self.demo:
                if not self.db.one("SELECT 1 AS x FROM replay_util WHERE match_id=?", (mid,)):
                    out.append(r)
            elif time.time() - r["mtime"] < 4:
                continue        # wird vielleicht noch heruntergeladen
            elif not row or row["version"] != VERSION or abs((row["mtime"] or 0) - r["mtime"]) > 1:
                out.append(r)
        return out

    def _map_grid(self, map_id: str):
        """Begehbare Fläche einer Map aus der Minimap (einmal pro Programmstart je Map)."""
        cache = self.__dict__.setdefault("_grids", {})
        key = (map_id or "").lower()
        if key not in cache:
            cache[key] = None
            m = self.content.maps.get(key) or {}
            if m.get("minimap_url") and m.get("xm"):
                from .passages import Grid
                try:
                    cache[key] = Grid(self.content.image(m["minimap_url"]), m["xm"], m["ym"], m["xa"], m["ya"])
                except Exception as e:
                    self.log(f"Minimap für die Smoke-Kanten nicht nutzbar ({m.get('name')}): {e}")
        return cache[key]

    def _smoke_edges(self, data: dict | None, map_id: str = "") -> None:
        from .passages import annotate
        from .utility import DEFAULT_RADIUS, SMOKE_RADIUS
        if not data:
            return
        try:
            grid = self._map_grid(data.get("map") or map_id)
            if grid:
                annotate(data, grid, lambda code: SMOKE_RADIUS.get(code, DEFAULT_RADIUS))
        except Exception:
            self.log("Smoke-Kanten fehlgeschlagen:\n" + traceback.format_exc())

    def _util_pending(self) -> int:
        """Replays, die gerade noch ausgewertet werden."""
        th, prog = getattr(self, "_util_thread", None), getattr(self, "_util_progress", None)
        return prog["total"] - prog["done"] if prog and th and th.is_alive() else 0

    def _start_util_worker(self, fresh: bool = False) -> None:
        if getattr(self, "_util_thread", None) and self._util_thread.is_alive():
            return
        self.replay_index(fresh)
        todo = self._util_missing()
        if not todo:
            return
        self._util_progress = {"total": len(todo), "done": 0, "current": ""}

        def work():
            from .utility import VERSION, extract
            for r in sorted(todo, key=lambda x: x.get("recorded_at", ""), reverse=True):
                self._util_progress["current"] = r["match_id"]
                # Auswerten kostet Rechenzeit: im Match pausieren, außer die Utility-Seite ist offen
                while self.state == "INGAME" and not self.demo and time.time() > self._util_urgent and not self._stop.is_set():
                    self._stop.wait(2)
                try:
                    if self.demo:
                        from .mock import demo_replay
                        md = self._get_match(r["match_id"])
                        data = demo_replay(md, self.client.puuid, self._agent_codes()) if md else None
                    else:
                        data = extract(r["path"])
                    self._smoke_edges(data)
                    self.db.save_replay_util(r["match_id"], VERSION, r.get("path", ""), r.get("mtime", 0), data)
                except OSError as e:        # Datei noch gesperrt oder gerade gelöscht: später noch einmal
                    n = self._util_tries[r["match_id"]] = self._util_tries.get(r["match_id"], 0) + 1
                    self.log(f"Replay nicht lesbar (Versuch {n}): {e}")
                    if n >= 5:
                        self.db.save_replay_util(r["match_id"], VERSION, r.get("path", ""), r.get("mtime", 0), None)
                except Exception:
                    self.log("Replay-Analyse fehlgeschlagen: " + r.get("path", r["match_id"]) + "\n" + traceback.format_exc())
                    self.db.save_replay_util(r["match_id"], VERSION, r.get("path", ""), r.get("mtime", 0), None)
                self._util_progress["done"] += 1
                self.util_version += 1
            self._util_progress["current"] = ""

        self._util_thread = threading.Thread(target=work, daemon=True, name="replay-util")
        self._util_thread.start()
        self.util_version += 1      # Fortschritt anzeigen

    def _agent_codes(self) -> dict:
        from .utility import CODENAMES
        by_name = {v.lower(): k for k, v in CODENAMES.items()}
        out = {}
        for uid, a in self.content.agents.items():
            code = a.get("code") or by_name.get((a.get("name") or "").lower())
            if code:
                out[uid] = code
        return out

    @cached_page
    def utility(self, queue: str = "all", limit: int = 50, agent_id: str = "", match_id: str = "", side: str = "", map_id: str = "") -> dict:
        from .utility import CAT_LABEL, evaluate, summarize
        me = self.client.puuid
        idx = self.replay_index()
        base = {"replays": len(idx), "folder": self.config.get("replay_folder") or "", "demo": self.demo}
        if not me:
            return dict(base, empty=True, reason="nodata")
        self._start_util_worker()
        prog, pending = getattr(self, "_util_progress", None), self._util_pending()
        if pending:
            self._util_urgent = time.time() + 30
        base.update(pending=pending, total=prog["total"] if prog else 0)
        if not idx:
            return dict(base, empty=True, reason="noreplays")
        ids = list(idx)
        marks = ",".join("?" * len(ids))
        where, args = f"mp.puuid=? AND m.completed=1 AND m.raw IS NOT NULL AND m.match_id IN ({marks})", [me] + ids
        if queue != "all":
            where += " AND m.queue=?"
            args.append(queue)
        if map_id:
            where += " AND lower(m.map_id)=?"
            args.append(map_id)
        rows = self.db.q(f"SELECT m.match_id, m.map_id, m.start_ms, m.queue, m.score_red, m.score_blue,"
                         f" mp.agent, mp.team, mp.won, mp.kills, mp.deaths, mp.assists FROM match_players mp"
                         f" JOIN matches m USING(match_id) WHERE {where} ORDER BY m.start_ms DESC LIMIT ?",
                         args + [limit])
        codes = self._agent_codes()
        agents = defaultdict(int)
        for r in rows:
            agents[(r["agent"] or "").lower()] += 1
        if not agents:
            return dict(base, empty=True, reason="nomatch")
        if match_id:        # Seite eines Matches: der dort gespielte Agent zählt
            agent_id = next(((r["agent"] or "").lower() for r in rows if r["match_id"] == match_id), "")
            if not agent_id:
                return dict(base, empty=True, reason="noreplay")
        if not agent_id or agent_id not in agents:
            agent_id = max(agents, key=agents.get)
        agent_list = [{"id": a, "agent": self.content.agent(a), "n": n}
                      for a, n in sorted(agents.items(), key=lambda kv: -kv[1])]

        evals, options, detail, detail_ev = [], [], None, None
        for r in rows:
            if (r["agent"] or "").lower() != agent_id or (match_id and r["match_id"] != match_id):
                continue
            cached = self.db.replay_state(r["match_id"])
            mine = r["score_red"] if r["team"] == "Red" else r["score_blue"]
            theirs = r["score_blue"] if r["team"] == "Red" else r["score_red"]
            opt = {"match_id": r["match_id"], "map": self.content.map(r["map_id"])["name"], "score": f"{mine}:{theirs}",
                   "won": bool(r["won"]), "kda": f"{r['kills']}/{r['deaths']}/{r['assists']}",
                   "start_ms": r["start_ms"], "queue": self.qn(r["queue"]), "ready": bool(cached and cached["ok"]),
                   "failed": bool(cached and not cached["ok"])}
            options.append(opt)
            if not opt["ready"]:
                continue
            md, ekey = None, (me, r["match_id"], cached["version"], cached["mtime"])
            ev = self._ev_cache.get(ekey)       # bewertete Matches ändern sich nicht mehr
            if ev is None or r["match_id"] == match_id:
                md = self._get_match(r["match_id"])
            if ev is None:
                try:
                    ev = evaluate(self.db.replay_util(r["match_id"])["data"], md, me, codes)
                except Exception:
                    self.log("Utility-Bewertung fehlgeschlagen: " + r["match_id"] + "\n" + traceback.format_exc())
                    continue
                if codes and len(self._ev_cache) < 200:
                    self._ev_cache[ekey] = ev
            if not ev:
                continue
            ev["mid"] = r["match_id"]
            evals.append(ev)
            if r["match_id"] == match_id:
                detail = self._utility_detail(ev, md, me, r)
                detail_ev = ev
        out = dict(base, agents=agent_list, agent_id=agent_id, agent=self.content.agent(agent_id),
                   options=options, match_id=match_id if detail else "",
                   cat_names={k: tr(self.lang, v) for k, v in CAT_LABEL.items()})
        if not evals:
            return dict(out, empty=True, reason="pending" if pending else "nomatch")
        # Ist ein Match gewählt, gelten Kennzahlen und Hinweise nur für dieses Match
        scope = [detail_ev] if detail_ev else evals
        out["summary"] = summarize(scope, self.lang, side)
        for tip in out["summary"]["tips"]:      # Fähigkeits- und Map-Namen stehen erst hier fest
            sp = tip.pop("spot", None)
            if sp:
                name = self._name_items([{"code": sp["code"], "slot": sp["slot"], "name": sp.get("name") or ""}])[0]["name"]
                tip["text"] = tip["text"].replace("{a}", name).replace("{m}", self.content.map(sp.get("map"))["name"])
        out["scope"] = "match" if detail_ev else "all"
        out["mirror_skipped"] = sum(e.get("mirror_skipped", 0) for e in scope)
        out["role"] = self.content.agent(agent_id).get("role", "")
        if detail:
            out["detail"] = detail
        else:
            # Übersichtskarte: alle eigenen Smokes der neuesten Map
            out["overview"] = self._utility_overview(evals, rows, agent_id)
        return out

    def show_replay(self, match_id: str) -> dict:
        from .replay import show_in_folder
        # Pfad nur aus dem eigenen Index, nie aus der Anfrage
        return {"ok": show_in_folder((self.replay_index(fresh=True).get(match_id) or {}).get("path") or "")}

    def playback(self, match_id: str) -> dict:
        """Runden eines eigenen Matches zum Abspielen auf der Minimap."""
        from .deaths import weapon_label
        from .playback import rounds
        from .utility import evaluate
        md, me = self._get_match(match_id), self.client.puuid
        players = {p["subject"]: p for p in (md or {}).get("players", [])}
        if me not in players:
            return {"error": tr(self.lang, "Match nicht gefunden")}
        if self.demo:
            from .mock import demo_playback
            md = demo_playback(md)
        cached = self.db.replay_util(match_id) if self.db.replay_state(match_id) else None
        items, casts = [], md.get("_casts") or []
        if cached and cached["data"]:
            try:
                ev = evaluate(cached["data"], md, me, self._agent_codes())
                items = self._name_items(ev.get("items") or [])
                casts = casts or ev.get("casts") or []
            except Exception:
                self.log(f"Wiedergabe ohne Replay-Daten: {match_id}\n" + traceback.format_exc())
        mine, public = players[me], self.db.public_names()

        def weapon(k):
            fin = k.get("finishingDamage") or {}
            return weapon_label({"dtype": fin.get("damageType"), "item": (fin.get("damageItem") or "").lower() if fin.get("damageType") == "Weapon"
                                 else fin.get("damageItem"), "other_agent": (players.get(k.get("killer"), {}).get("characterId") or "").lower()},
                                self.content, self.lang)[1]
        people = []
        for sub, p in players.items():
            trusted = sub == me or (mine.get("partyId") and p.get("partyId") == mine["partyId"])
            people.append({"agent": self.content.agent(p.get("characterId")), "team": p.get("teamId"), "me": sub == me,
                           "ally": p.get("teamId") == mine.get("teamId"),
                           "name": (p.get("gameName") if trusted else public.get(sub)) or None})
        info = md.get("matchInfo") or {}
        return {"match_id": match_id, "map": self._map_info(info.get("mapId")), "my_team": mine.get("teamId"), "players": people,
                "rounds": rounds(md, items, weapon, attacking_team_safe, casts), "util": bool(items), "replay": match_id in self.replay_index(),
                "file": os.path.isfile((self.replay_index().get(match_id) or {}).get("path") or "")}

    def _map_info(self, map_id):
        m = self.content.map(map_id)
        return {"id": map_id, "name": m["name"], "minimap": m.get("minimap"),
                "xm": m.get("xm"), "ym": m.get("ym"), "xa": m.get("xa"), "ya": m.get("ya")}

    def _name_items(self, items):
        """Echte, übersetzte Fähigkeitsnamen (valorant-api.com) statt interner Objektnamen."""
        by_code = {}
        for uid, a in self.content.agents.items():
            code = a.get("code") or ""
            if code:
                by_code[code] = a.get("abilities") or {}
        for it in items:
            name = by_code.get(it.get("code"), {}).get(it.get("slot") or "")
            if name:
                it["name"] = name
        return items

    def _utility_overview(self, evals, rows, agent_id):
        by_map = defaultdict(list)
        for ev in evals:
            by_map[ev["map"]].append(ev)
        maps = []
        for map_id, evs in by_map.items():
            items = self._name_items([dict(_slim(it), match=i) for i, ev in enumerate(evs) for it in ev["items"]
                                      if it["mine"]])
            maps.append(dict(self._map_info(map_id), matches=len(evs), ids=[ev["mid"] for ev in evs], items=items))
        maps.sort(key=lambda m: -m["matches"])
        return {"maps": maps}

    def _utility_detail(self, ev, md, me, row):
        from .utility import _all_kills
        players = {p["subject"]: p for p in md.get("players", [])}
        my_team = players.get(me, {}).get("teamId")
        public = self.db.public_names()
        my_party = players.get(me, {}).get("partyId")
        people = {}
        for sub, p in players.items():
            trusted = sub == me or (my_party and p.get("partyId") == my_party)
            people[sub] = {"agent": self.content.agent(p.get("characterId")), "ally": p.get("teamId") == my_team,
                           "me": sub == me, "name": public.get(sub) or (p.get("gameName") if trusted else None)}
        kills = []
        for k in _all_kills(md):
            vl = k.get("victimLocation")
            kl = next((pl["location"] for pl in k.get("playerLocations") or [] if pl.get("subject") == k.get("killer")), None)
            if not vl:
                continue
            kills.append({"round": k["_round"], "rt": round(k.get("roundTime", 0) / 1000, 1),
                          "v": [vl["x"], vl["y"]], "k": [kl["x"], kl["y"]] if kl else None,
                          "killer": k.get("killer"), "victim": k.get("victim"),
                          "ally_died": players.get(k.get("victim"), {}).get("teamId") == my_team})
        rounds = []
        for i, rnd in enumerate(md.get("roundResults") or []):
            n = rnd.get("roundNum", i)
            rounds.append({"n": n + 1, "win": rnd.get("winningTeam") == my_team,
                           "side": "attack" if attacking_team_safe(n) == my_team else "defense"})
        return {"map": self._map_info((md.get("matchInfo") or {}).get("mapId")),
                "items": self._name_items([_slim(it) for it in ev["items"]]), "kills": kills, "rounds": rounds, "people": people,
                "first_kill_rt": ev["first_kill_rt"]}

    # ================================================================ Mitspieler
    def teammates(self, queue: str = "all", limit: int = 200) -> dict:
        """Mit wem spiele ich am meisten (Party) und wen treffe ich oft (Team/Gegner)?

        Party-Mitglieder werden immer mit Namen gezeigt (das Spiel zeigt sie dir auch).
        Andere Spieler nur, wenn ValoScope sie live OHNE Streamer-Modus gesehen hat."""
        me = self.client.puuid
        if not me:
            return {"empty": True}
        where, args = "mp.puuid=? AND m.completed=1", [me]
        if queue != "all":
            where += " AND m.queue=?"
            args.append(queue)
        mine = self.db.q(
            f"SELECT mp.*, m.start_ms, m.map_id FROM match_players mp JOIN matches m USING(match_id)"
            f" WHERE {where} ORDER BY m.start_ms DESC LIMIT ?", args + [limit])
        if not mine:
            return {"empty": True}
        by_match = {r["match_id"]: r for r in mine}
        ids = list(by_match)
        others = []
        for i in range(0, len(ids), 500):
            chunk = ids[i:i + 500]
            others += self.db.q(f"SELECT * FROM match_players WHERE puuid<>? AND match_id IN"
                                f" ({','.join('?' * len(chunk))})", [me] + chunk)
        public = self.db.public_names()
        overall = derived({k: sum(r[k] for r in mine) for k in SUM_KEYS})
        overall["wr"] = round(100 * sum(r["won"] for r in mine) / len(mine))

        acc = defaultdict(lambda: {"party": 0, "ally": 0, "enemy": 0, "wins_with": 0, "wins_vs": 0,
                                   "last": 0, "name": "", "agents": defaultdict(int),
                                   "me": defaultdict(int), "them": defaultdict(int), "maps": defaultdict(lambda: [0, 0])})
        for o in others:
            m = by_match[o["match_id"]]
            a = acc[o["puuid"]]
            a["last"] = max(a["last"], m["start_ms"])
            if o["name"]:
                a["name"] = a["name"] or o["name"]
            if o["team"] == m["team"]:
                is_party = bool(m["party"]) and o["party"] == m["party"]
                a["party" if is_party else "ally"] += 1
                a["wins_with"] += m["won"]
                a["agents"][o["agent"]] += 1
                for k in SUM_KEYS:
                    a["me"][k] += m[k]
                    a["them"][k] += o[k]
                mp = a["maps"][m["map_id"]]
                mp[0] += 1
                mp[1] += m["won"]
            else:
                a["enemy"] += 1
                a["wins_vs"] += m["won"]

        def card(puuid, a, name):
            together = a["party"] + a["ally"]
            fav = max(a["agents"].items(), key=lambda x: x[1])[0] if a["agents"] else ""
            best_map = max(((k, v) for k, v in a["maps"].items() if v[0] >= 2),
                           key=lambda x: (x[1][1] / x[1][0], x[1][0]), default=None)
            mine_d = derived(a["me"]) if together else None
            wr = round(100 * a["wins_with"] / together) if together else None
            return {
                "puuid": puuid, "name": name, "party_games": a["party"], "ally_games": a["ally"],
                "together": together, "enemy_games": a["enemy"],
                "wr_with": wr, "wr_delta": (wr - overall["wr"]) if wr is not None else None,
                "wr_vs": round(100 * a["wins_vs"] / a["enemy"]) if a["enemy"] else None,
                "my_stats": mine_d, "their_stats": derived(a["them"]) if together else None,
                "fav_agent": self.content.agent(fav) if fav else None,
                "best_map": {"name": self.content.map(best_map[0])["name"],
                             "wr": round(100 * best_map[1][1] / best_map[1][0]), "n": best_map[1][0]}
                if best_map else None,
                "last": a["last"],
            }

        # Party-Mitglieder zeigt dir das Spiel immer mit Namen. Riot liefert in den Match-Details aber oft
        # keinen gameName mehr -> fehlende Namen über den Namensdienst nachladen und dauerhaft speichern.
        missing = [p for p, a in acc.items() if a["party"] >= 2 and not a["name"]]
        if missing:
            for puuid, name in self._resolve_names(missing).items():
                acc[puuid]["name"] = name

        party, frequent = [], []
        for puuid, a in acc.items():
            if a["party"] >= 2:
                party.append(card(puuid, a, a["name"]))
            elif puuid in public and a["party"] + a["ally"] + a["enemy"] >= 2:
                frequent.append(card(puuid, a, public[puuid]))
        party.sort(key=lambda c: (-c["party_games"], -c["last"]))
        frequent.sort(key=lambda c: (-(c["together"] + c["enemy_games"]), -c["last"]))
        solo = [r for r in mine if not any(
            o["match_id"] == r["match_id"] and r["party"] and o["party"] == r["party"] for o in others)]
        solo_d = None
        if solo:
            solo_d = derived({k: sum(r[k] for r in solo) for k in SUM_KEYS})
            solo_d.update(n=len(solo), wr=round(100 * sum(r["won"] for r in solo) / len(solo)))
        return {"empty": False, "matches": len(mine), "overall": overall, "solo": solo_d,
                "party": party[:12], "frequent": frequent[:30]}

    def _resolve_names(self, puuids: list[str]) -> dict[str, str]:
        tried = self.__dict__.setdefault("_name_tried", set())
        todo = [p for p in puuids if p not in tried]
        tried.update(todo)
        found = {}
        for i in range(0, len(todo), 100):
            try:
                names = self.client.names(todo[i:i + 100]) or {}
            except Exception as e:
                self.log(f"Namensdienst fehlgeschlagen: {e}")
                for p in todo[i:]:
                    tried.discard(p)   # beim nächsten Mal erneut versuchen
                break
            for puuid, name in names.items():
                if name and name != "#":
                    found[puuid] = name
        if found:
            self.db.set_player_names(found)
        return found

    # ================================================================ Tode
    def map_lead(self, map_id: str, x, y):
        """Map-Hälfte in Metern: positiv = näher am Spawn der Angreifer."""
        if self.demo:       # erfundene Koordinaten: Angreifer kommen von links
            return None if x is None else -x / 100
        if not getattr(self, "_halves", None):
            from .sides import Halves
            self._halves = Halves(self.content, self.log)
        return self._halves.lead(map_id, x, y)

    def _prepare_halves(self) -> None:
        """Map-Hälften im Hintergrund vorberechnen, damit Coach und Tode sofort da sind."""
        try:
            for r in self.db.q("SELECT DISTINCT m.map_id FROM matches m JOIN match_players mp USING(match_id) WHERE mp.puuid = ?",
                               (self.client.puuid,)):
                self.map_lead(r["map_id"], 0, 0)
        except Exception:
            self.log("Map-Hälften:\n" + traceback.format_exc())

    @cached_page
    def deaths(self, queue: str = "all", limit: int = 50, match_id: str = "", side: str = "") -> dict:
        from collections import Counter as _C

        from .deaths import attacking_team, extract_events, summarize, weapon_label
        me = self.client.puuid
        if not me:
            return {"empty": True}
        where, args = "mp.puuid=? AND m.completed=1 AND m.raw IS NOT NULL", [me]
        if queue != "all":
            where += " AND m.queue=?"
            args.append(queue)
        # Match-Auswahl für das Dropdown (immer die gefilterte Liste)
        opts = self.db.q(
            f"SELECT mp.match_id, mp.agent, mp.kills, mp.deaths, mp.assists, mp.team, mp.won, m.map_id,"
            f" m.start_ms, m.score_red, m.score_blue, m.queue FROM match_players mp JOIN matches m USING(match_id)"
            f" WHERE {where} ORDER BY m.start_ms DESC LIMIT ?", args + [limit])
        options = []
        for o in opts:
            mine = o["score_red"] if o["team"] == "Red" else o["score_blue"]
            theirs = o["score_blue"] if o["team"] == "Red" else o["score_red"]
            options.append({"match_id": o["match_id"], "map": self.content.map(o["map_id"])["name"],
                            "agent": self.content.agent(o["agent"])["name"], "score": f"{mine}:{theirs}",
                            "won": bool(o["won"]), "kda": f"{o['kills']}/{o['deaths']}/{o['assists']}",
                            "start_ms": o["start_ms"], "queue": self.qn(o["queue"])})
        if match_id:
            where += " AND m.match_id=?"
            args.append(match_id)
        rows = self.db.q(f"SELECT m.match_id, m.raw, mp.rounds FROM match_players mp JOIN matches m"
                         f" USING(match_id) WHERE {where} ORDER BY m.start_ms DESC LIMIT ?", args + [limit])
        events = {"deaths": [], "kills": [], "recv": _C(), "dealt": _C()}
        raws = []
        for r in rows:
            md = json.loads(zlib.decompress(r["raw"]))
            raws.append(md)
            ev = extract_events(md, me, self.map_lead, side)
            events["deaths"] += ev["deaths"]
            events["kills"] += ev["kills"]
            events["recv"].update(ev["recv"])
            events["dealt"].update(ev["dealt"])
        public = self.db.public_names()
        out = summarize(events, self.content, public, sum(r["rounds"] for r in rows), self.lang)
        out["matches"] = len(rows)
        out["options"] = options
        out["match_id"] = match_id
        if match_id and raws:
            # Runde für Runde: alle eigenen Kills und Tode dieses Matches
            md = raws[0]
            players = {p["subject"]: p for p in md.get("players", [])}
            my_team = players.get(me, {}).get("teamId")
            my_party = players.get(me, {}).get("partyId")
            timeline = []
            for i, rnd in enumerate(md.get("roundResults") or []):
                n = rnd.get("roundNum", i)
                timeline.append({"n": n + 1, "win": rnd.get("winningTeam") == my_team,
                                 "side": "attack" if attacking_team(n) == my_team else "defense",
                                 "how": rnd.get("roundResultCode", ""), "events": []})
            for kind, lst in (("death", events["deaths"]), ("kill", events["kills"])):
                for e in lst:
                    other = players.get(e["other"], {})
                    trusted = my_party and other.get("partyId") == my_party
                    weapon = weapon_label(e, self.content, self.lang)[1]
                    item = {"kind": kind, "t": e["time_s"], "weapon": weapon, "hs": e["hs"], "bs": e["bs"],
                            "ls": e["ls"], "dist": e["dist"], "first": e["first"],
                            "traded": e.get("traded", False), "dtype": e["dtype"],
                            "agent": self.content.agent(e["other_agent"]),
                            "name": public.get(e["other"]) or (other.get("gameName") if trusted else None)}
                    if 0 < e["round"] <= len(timeline):
                        timeline[e["round"] - 1]["events"].append(item)
            for r in timeline:
                r["events"].sort(key=lambda x: x["t"])
            info = md.get("matchInfo", {})
            out["match"] = next((o for o in options if o["match_id"] == match_id), {})
            out["match"]["length_ms"] = info.get("gameLengthMillis", 0)
            out["timeline"] = timeline
        return out

    # ================================================================ Agenten-Coach
    @cached_page
    def coach(self, agent_id: str = "", queue: str = "all", limit: int = 100) -> dict:
        from .coach import build
        me = self.client.puuid
        if not me:
            return {"empty": True, "agents": []}
        where, args = "m.completed=1 AND m.raw IS NOT NULL AND m.match_id IN (SELECT match_id FROM match_players WHERE puuid=?)", [me]
        if queue != "all":
            where += " AND m.queue=?"
            args.append(queue)
        rows = self.db.q(f"SELECT raw FROM matches m WHERE {where} ORDER BY m.start_ms DESC LIMIT ?", args + [limit])
        raws = [json.loads(zlib.decompress(r["raw"])) for r in rows]
        if not agent_id:  # meistgespielter Agent
            counts = defaultdict(int)
            for md in raws:
                for p in md.get("players", []):
                    if p["subject"] == me:
                        counts[(p.get("characterId") or "").lower()] += 1
            agent_id = max(counts, key=counts.get) if counts else ""
        return build(raws, me, agent_id, self.content, self.lang, self.map_lead)

    # ================================================================ Fragen
    def ask(self, question: str, queue: str = "all", limit: int = 50, topic: str = "") -> dict:
        from .ask import ask
        return ask(self, question[:300], queue, limit, topic)

    def raw_match(self, match_id: str) -> dict | None:
        """Gespeicherte Rohdaten eines Matches, ohne bei Riot nachzufragen."""
        r = self.db.one("SELECT raw FROM matches WHERE match_id = ? AND raw IS NOT NULL", (match_id,))
        return json.loads(zlib.decompress(r["raw"])) if r else None

    def _queues(self, me: str) -> list[dict]:
        return [{"id": r["queue"], "name": self.qn(r["queue"]), "n": r["n"]}
                for r in self.db.q("SELECT m.queue, COUNT(*) AS n FROM match_players mp JOIN matches m"
                                   " USING(match_id) WHERE mp.puuid=? GROUP BY m.queue ORDER BY n DESC",
                                   (me,))]

    # ================================================================ Match-Detail
    def match_detail(self, match_id: str) -> dict:
        md = self._get_match(match_id)
        if not md:
            return {"error": tr(self.lang, "Match nicht gefunden")}
        parsed = parse_match(md)
        me = self.client.puuid
        public = self.db.public_names()
        my_party = next((p["party"] for p in parsed["players"] if p["puuid"] == me), None)
        my_team = next((p["team"] for p in parsed["players"] if p["puuid"] == me), "Blue")
        players = []
        for p in parsed["players"]:
            trusted = p["puuid"] == me or (my_party and p["party"] == my_party)
            name = p["name"] if trusted else public.get(p["puuid"])
            players.append(dict(derived(p), puuid=p["puuid"], me=p["puuid"] == me,
                                name=name, side="ally" if p["team"] == my_team else "enemy",
                                agent=self.content.agent(p["agent"]), tier=self.content.tier(p["tier"]),
                                kills=p["kills"], deaths=p["deaths"], assists=p["assists"],
                                fk=p["fk"], fd=p["fd"], multi3=p["multi3"],
                                party=bool(my_party and p["party"] == my_party and p["puuid"] != me)))
        from .clutch import clutches
        found = clutches(md)
        for p in players:
            c = found.get(p["puuid"], [])
            p["clutch_n"], p["clutch_won"] = len(c), sum(1 for x in c if x["won"])
        players.sort(key=lambda p: (p["side"] != "ally", -p["acs"]))
        rounds = [{"n": r.get("roundNum", i) + 1, "win": r.get("winningTeam") == my_team,
                   "how": r.get("roundResultCode") or r.get("roundResult", "")}
                  for i, r in enumerate(md.get("roundResults", []) or [])]
        m = parsed["match"]
        return {"match": dict(m, map=self.content.map(m["map_id"]),
                              queue_name=self.qn(m["queue"]), my_team=my_team),
                "players": players, "rounds": rounds, "clutches": found.get(me, [])}

    # ================================================================ Auswertungen
    def _shared_history(self, puuid: str, exclude_match: str = "") -> dict | None:
        """Gespeicherte Matches, in denen ich und dieser Spieler dabei waren (mit Ergebnis)."""
        from .insights import shared_history
        rows = self.db.q(
            "SELECT (o.team = mp.team) AS same_team, mp.won, m.start_ms, o.kills AS their_k, o.deaths AS their_d"
            " FROM match_players mp JOIN match_players o ON o.match_id = mp.match_id AND o.puuid = ?"
            " JOIN matches m ON m.match_id = mp.match_id"
            " WHERE mp.puuid = ? AND mp.match_id <> ? AND m.completed = 1 AND m.score_red <> m.score_blue",
            (puuid, self.client.puuid, exclude_match))
        return shared_history(rows)

    def predictions(self) -> dict:
        from .insights import parse_factors, prediction_report
        me = self.client.puuid
        if self.demo:
            self._demo_predictions()
        rows = self.db.q(
            "SELECT p.match_id, p.ally, p.factors, mp.won, mp.team, m.start_ms, m.map_id,"
            " m.score_red, m.score_blue FROM predictions p"
            " JOIN match_players mp ON mp.match_id = p.match_id AND mp.puuid = p.puuid"
            " JOIN matches m ON m.match_id = p.match_id WHERE p.puuid = ? AND m.completed = 1", (me,))
        for r in rows:
            mine, other = (r["score_red"], r["score_blue"]) if r["team"] == "Red" else (r["score_blue"], r["score_red"])
            r.update(draw=mine == other, score=f"{mine}:{other}", factors=parse_factors(r["factors"]),
                     map=self.content.map(r["map_id"])["name"])
        pending = self.db.one("SELECT COUNT(*) AS n FROM predictions p WHERE p.puuid = ? AND NOT EXISTS"
                              " (SELECT 1 FROM match_players mp WHERE mp.match_id = p.match_id AND mp.puuid = p.puuid)",
                              (me,))
        out = prediction_report(rows, self.lang)
        out["pending"] = pending["n"] if pending else 0
        return out

    def _demo_predictions(self) -> None:
        """Demo: zu den Fake-Matches passende Vorhersagen erzeugen, damit die Ansicht etwas zeigt."""
        if self.db.one("SELECT 1 AS x FROM predictions p JOIN matches m USING(match_id) LIMIT 1"):
            return
        import random
        rnd = random.Random(7)
        for r in self.db.q("SELECT match_id, won FROM match_players WHERE puuid = ?", (self.client.puuid,)):
            ally = max(25, min(75, round(50 + (9 if r["won"] else -9) + rnd.gauss(0, 10))))
            f = [{"key": "rank", "pp": round(rnd.gauss((ally - 50) / 2, 3), 1)},
                 {"key": "momentum", "pp": round(rnd.gauss((ally - 50) / 3, 3), 1)}]
            self.db.save_prediction(r["match_id"], self.client.puuid, now_ms(), "competitive", ally, f)

    def fame(self, queue: str = "all", scope: str = "me") -> dict:
        """Ruhmeshalle: beste Einzelwerte aus vollen Matches – nur du oder du mit deinen Party-Mates."""
        from .insights import FAME_MIN_ROUNDS, hall_of_fame
        me = self.client.puuid
        if not me:
            return {"empty": True}
        qf, qa = ("", []) if queue == "all" else (" AND m.queue = ?", [queue])
        cols = ("o.*, m.start_ms, m.map_id, m.queue, m.score_red, m.score_blue,"
                " (SELECT c.won FROM clutches c WHERE c.match_id = o.match_id AND c.puuid = o.puuid) AS clutch_won")
        mine = self.db.q(f"SELECT {cols} FROM match_players o JOIN matches m USING(match_id)"
                         f" WHERE o.puuid = ? AND m.completed = 1 AND o.rounds >= ? AND MAX(m.score_red, m.score_blue) >= ?{qf}",
                         [me, FAME_MIN_ROUNDS, FAME_MIN_ROUNDS] + qa)
        rows = list(mine)
        if scope == "mates":
            # nur Spieler aus deiner Party im selben Match (die zeigt dir auch das Spiel)
            rows += self.db.q(
                f"SELECT {cols} FROM match_players mp JOIN match_players o ON o.match_id = mp.match_id"
                f" AND o.team = mp.team AND o.party = mp.party AND o.puuid <> mp.puuid"
                f" JOIN matches m ON m.match_id = mp.match_id"
                f" WHERE mp.puuid = ? AND mp.party IS NOT NULL AND mp.party <> ''"
                f" AND m.completed = 1 AND o.rounds >= ? AND MAX(m.score_red, m.score_blue) >= ?{qf}", [me, FAME_MIN_ROUNDS, FAME_MIN_ROUNDS] + qa)
        if not rows:
            return {"empty": True, "scope": scope}
        public = self.db.public_names()
        my_name = (getattr(self, "_me_name", None) or (None, None))[1]
        mates = set()
        cats = hall_of_fame(rows, 3, self.lang, unique=True)      # allein bleibt so nur dein bester Wert
        for c in cats:
            for e in c["entries"]:
                is_me = e["puuid"] == me
                if not is_me:
                    mates.add(e["puuid"])
                mine_score, other = (e["score_red"], e["score_blue"]) if e["team"] == "Red" else (e["score_blue"], e["score_red"])
                c_entry = {"match_id": e["match_id"], "value": e["value"], "start_ms": e["start_ms"], "me": is_me,
                           "name": my_name if is_me else (e["name"] or public.get(e["puuid"]) or ""),
                           "agent": self.content.agent(e["agent"]), "map": self.content.map(e["map_id"])["name"],
                           "score": f"{mine_score}:{other}"}
                e.clear()
                e.update(c_entry)
        n_mates = len({r["puuid"] for r in rows if r["puuid"] != me})
        return {"scope": scope, "games": len({r["match_id"] for r in mine}), "mates": n_mates, "categories": cats}

    # ================================================================ Entwicklung & Aufgaben
    _task_lock = threading.Lock()

    def _dev_rows(self, queue: str = "all") -> list[dict]:
        """Meine abgeschlossenen, vollen Matches, alt → neu."""
        from .progress import MIN_ROUNDS
        qf, qa = ("", []) if queue == "all" else (" AND m.queue = ?", [queue])
        return self.db.q("SELECT mp.*, m.start_ms, m.map_id, m.queue, m.score_red, m.score_blue"
                         " FROM match_players mp JOIN matches m USING(match_id)"
                         f" WHERE mp.puuid = ? AND m.completed = 1 AND mp.rounds >= ?{qf} ORDER BY m.start_ms",
                         [self.client.puuid, MIN_ROUNDS] + qa)

    def _lobby_sums(self, rows: list[dict]) -> dict:
        """Summen aller anderen Spieler je Match (beide Teams) – der Maßstab für "deine Lobbys"."""
        from .progress import add, empty_sums
        ids = [r["match_id"] for r in rows]
        out = {}
        for i in range(0, len(ids), 400):
            chunk = ids[i:i + 400]
            for r in self.db.q(f"SELECT * FROM match_players WHERE puuid <> ? AND match_id IN ({','.join('?' * len(chunk))})",
                               [self.client.puuid] + chunk):
                add(out.setdefault(r["match_id"], empty_sums()), r)
        return out

    def update_tasks(self) -> None:
        """Laufende Aufgaben abrechnen und bis zu drei aktive Aufgaben bereithalten."""
        me = self.client.puuid
        if not me:
            return
        with self._task_lock:
            rows = self._dev_rows()
            if self.demo and not self.db.one("SELECT 1 AS x FROM tasks WHERE puuid = ?", (me,)) and len(rows) >= 25:
                # Demo: Aufgaben in die Vergangenheit legen, damit Fortschritt und Verlauf etwas zeigen
                self._make_tasks(rows[:-13], rows[-13]["start_ms"] - 1)
                self._settle_tasks(rows)
                self._make_tasks(rows[:-3], rows[-3]["start_ms"] - 1)
            self._settle_tasks(rows)
            self._make_tasks(rows, now_ms())

    def _settle_tasks(self, rows: list[dict]) -> None:
        from .progress import met, pool, value
        for t in self.db.q("SELECT * FROM tasks WHERE puuid = ? AND status = 'active'", (self.client.puuid,)):
            done = [r for r in rows if r["start_ms"] > t["created_ms"]][:t["need"]]
            if len(done) >= t["need"]:
                v = value(t["metric"], pool(done))
                self.db.finish_task(t["id"], "done" if met(t["metric"], v, t["target"]) else "failed",
                                    done[-1]["start_ms"], v)

    def _make_tasks(self, rows: list[dict], created_ms: int) -> None:
        from .progress import MAX_TASKS, MIN_DATA, RECENT, BEFORE, TASK_MATCHES, candidates, strength, summary
        me = self.client.puuid
        active = self.db.q("SELECT metric FROM tasks WHERE puuid = ? AND status = 'active'", (me,))
        free = MAX_TASKS - len(active)
        if free <= 0 or len(rows) < MIN_DATA:
            return
        skip = {a["metric"] for a in active}
        # Übersprungene Aufgaben ruhen 5 Matches lang
        for t in self.db.q("SELECT metric, finished_ms FROM tasks WHERE puuid = ? AND status = 'skipped'", (me,)):
            if sum(1 for r in rows if r["start_ms"] > (t["finished_ms"] or 0)) < TASK_MATCHES:
                skip.add(t["metric"])
        recent = rows[-(RECENT + BEFORE):]
        summ = summary(recent, self._lobby_sums(recent[-RECENT:]))
        last = {t["metric"]: t["status"] for t in self.db.q("SELECT metric, status FROM tasks WHERE puuid = ? AND status IN ('done','failed')"
                                                            " ORDER BY finished_ms, id", (me,))}
        own = rows[-60:]        # was realistisch ist, zeigen die eigenen letzten 60 Matches
        picks = candidates(summ, skip, own, {k for k, v in last.items() if v == "failed"})[:free]
        if not picks and not active:
            st = strength(summ, skip, own)
            picks = [st] if st else []
        for t in picks:
            self.db.add_task(me, dict(t, before=t.get("before")), created_ms, TASK_MATCHES)

    def skip_task(self, task_id: int) -> dict:
        with self._task_lock:
            self.db._exec("UPDATE tasks SET status = 'skipped', finished_ms = ? WHERE id = ? AND puuid = ? AND status = 'active'",
                          (now_ms(), task_id, self.client.puuid))
        self.update_tasks()
        self.data_version += 1
        return {"ok": True}

    def _task_view(self, t: dict, rows: list[dict]) -> dict:
        from .progress import describe, fmt, met, pool, value
        key = t["metric"]
        counted = [r for r in rows if r["start_ms"] > t["created_ms"]][:t["need"]]
        cur = value(key, pool(counted)) if counted else None
        t2 = dict(t, before=t["prev"])
        return dict(describe(t2, self.lang), id=t["id"], metric=key, status=t["status"], need=t["need"],
                    target=t["target"], created_ms=t["created_ms"], finished_ms=t["finished_ms"],
                    result_fmt=fmt(self.lang, key, t["result"]) if t["result"] is not None else None,
                    current_fmt=fmt(self.lang, key, cur), on_track=met(key, cur, t["target"]) if cur is not None else None,
                    games=[{"match_id": r["match_id"], "start_ms": r["start_ms"],
                            "map": self.content.map(r["map_id"])["name"], "v": fmt(self.lang, key, value(key, pool([r]))),
                            "hit": met(key, value(key, pool([r])), t["target"])} for r in counted])

    def active_tasks(self) -> dict:
        """Laufende Aufgaben, kompakt für Live-Ansicht und Overlay."""
        if not self.client.puuid:
            return {"tasks": []}
        try:
            self.update_tasks()
        except Exception:
            self.log("Fehler bei den Aufgaben:\n" + traceback.format_exc())
        rows = self._dev_rows()
        tasks = self.db.q("SELECT * FROM tasks WHERE puuid = ? AND status = 'active' ORDER BY id", (self.client.puuid,))
        return {"tasks": [self._task_view(t, rows) for t in tasks]}

    def progress(self, queue: str = "all", limit: int = 50) -> dict:
        from .progress import METRICS, ORDER, series, summary
        me = self.client.puuid
        if not me:
            return {"empty": True}
        try:
            self.update_tasks()
        except Exception:
            self.log("Fehler bei den Aufgaben:\n" + traceback.format_exc())
        all_rows = self._dev_rows()
        tasks = self.db.q("SELECT * FROM tasks WHERE puuid = ? ORDER BY created_ms DESC, id DESC", (me,))
        active = [self._task_view(t, all_rows) for t in sorted(tasks, key=lambda t: t["id"]) if t["status"] == "active"]
        history = [self._task_view(t, all_rows) for t in tasks if t["status"] in ("done", "failed")]
        rows = self._dev_rows(queue)[-max(limit, 10):]
        if len(rows) < 3:
            return {"empty": True, "tasks": active, "history": history[:8]}
        lob = self._lobby_sums(rows)
        meta = {k: {"name": tr(self.lang, METRICS[k][0]), "dec": METRICS[k][2], "unit": METRICS[k][3],
                    "higher": METRICS[k][4]} for k in ORDER}
        matches = []
        for r in rows:
            mine, other = (r["score_red"], r["score_blue"]) if r["team"] == "Red" else (r["score_blue"], r["score_red"])
            matches.append({"match_id": r["match_id"], "start_ms": r["start_ms"], "won": r["won"],
                            "map": self.content.map(r["map_id"])["name"], "agent": self.content.agent(r["agent"]),
                            "score": f"{mine}:{other}"})
        targets = {t["metric"]: t["target"] for t in active}
        return {"matches": matches, "series": series(rows, lob), "summary": summary(rows, lob), "meta": meta,
                "order": ORDER, "targets": targets, "tasks": active, "history": history[:8],
                "done": sum(1 for t in tasks if t["status"] == "done"),
                "finished": sum(1 for t in tasks if t["status"] in ("done", "failed"))}

    def _recap_tasks(self, match_id: str) -> list[dict]:
        """Aufgaben, für die dieses Match gezählt hat – bei laufenden dazu, was in den restlichen Matches nötig ist."""
        from .progress import requirement, requirement_text
        rows = self._dev_rows()
        out = []
        for t in self.db.q("SELECT * FROM tasks WHERE puuid = ? AND status IN ('active','done','failed') ORDER BY id",
                           (self.client.puuid,)):
            v = self._task_view(t, rows)
            for i, g in enumerate(v["games"]):
                if g["match_id"] == match_id:
                    entry = {"title": v["title"], "metric_name": v["metric_name"], "v": g["v"], "hit": g["hit"],
                             "k": i + 1, "need": v["need"], "target_fmt": v["target_fmt"],
                             "status": v["status"] if i + 1 == v["need"] else "active",
                             "result_fmt": v["result_fmt"], "current_fmt": v["current_fmt"]}
                    if t["status"] == "active":
                        counted = [r for r in rows if r["start_ms"] > t["created_ms"]][:t["need"]]
                        before = [r for r in rows if r["start_ms"] <= t["created_ms"]]
                        req = requirement(t["metric"], counted, t["need"], t["target"], before)
                        if req:
                            entry.update(need_state=req["state"], need_text=requirement_text(self.lang, t["metric"], req))
                    out.append(entry)
        return out

    # ================================================================ Agentenauswahl & Tagesbilanz
    def agent_help(self) -> dict:
        """Eigene Werte je Agent auf der Map des aktuellen Matches (volle Matches, alle Modi)."""
        from .insights import agent_help
        with self._lock:
            map_id = (self.live or {}).get("map_id") or ""
        if not map_id or not self.client.puuid:
            return {"agents": []}
        out = agent_help(self._dev_rows(), map_id)
        for a in out["agents"]:
            a["agent"] = self.content.agent(a.pop("id"))
        return dict(out, map=self.content.map(map_id)["name"])

    def today(self) -> dict:
        """Bilanz seit 5 Uhr morgens, damit ein Abend über Mitternacht zusammenbleibt."""
        from .insights import day_report
        me = self.client.puuid
        if not me:
            return {"empty": True}
        rows = self._dev_rows()
        rr = {r["match_id"]: r["rr_earned"] for r in self.db.q("SELECT match_id, rr_earned FROM rr_updates WHERE puuid = ?", (me,))}
        now = time.localtime(time.time() - 5 * 3600)
        start = time.mktime((now.tm_year, now.tm_mon, now.tm_mday, 5, 0, 0, 0, 0, -1)) * 1000
        if self.demo and rows:      # Demo: die letzten Matches als "heute" zeigen
            start = rows[-min(5, len(rows))]["start_ms"]
        return day_report(rows, rr, start, self.lang)

    def _side_tip(self, match_id: str) -> str | None:
        """Rat fürs nächste Match, wenn mehrere Tode an unnötigen Vorstößen oder Peeks nach dem Plant lagen."""
        from .deaths import extract_events
        from .sides import overpeek, pushed, rotations
        row = self.db.one("SELECT raw FROM matches WHERE match_id = ?", (match_id,))
        if not row or not row["raw"]:
            return None
        md = json.loads(zlib.decompress(row["raw"]))
        ev = extract_events(md, self.client.puuid, self.map_lead)
        sites = self.content.map((md.get("matchInfo") or {}).get("mapId")).get("sites")
        left = [r["round"] for r in rotations(md, self.client.puuid, sites, self.map_lead) if r["left"]]
        push, over = [d for d in ev["deaths"] if pushed(d)], [d for d in ev["deaths"] if overpeek(d)]
        if len(push) >= 2 and len(push) >= len(over) and sum(1 for k in ev["kills"] if pushed(k)) < len(push):
            return tr(self.lang, "{n}× bist du als Verteidiger vor dem Plant in der Hälfte der Angreifer gestorben. Lass sie "
                                 "nächstes Mal zu dir kommen, die Zeit läuft für dich.", n=len(push))
        if len(left) >= 2:
            return tr(self.lang, "{n}× warst du als Verteidiger schon weg rotiert, als an deinem Spot gepflanzt wurde (Runden "
                                 "{r}). Warte, bis der Spike gesehen oder angesagt wurde.", n=len(left), r=", ".join(map(str, left)))
        if len(over) >= 2:
            return tr(self.lang, "{n}× bist du im Angriff nach dem Plant gestorben, ohne in Unterzahl zu sein. Bleib dann in "
                                 "Deckung und lass den Gegner zum Spike kommen.", n=len(over))
        return None

    def recap(self, match_id: str = "") -> dict:
        from .insights import recap
        me = self.client.puuid
        cols = ("mp.*, m.map_id, m.queue, m.start_ms, m.score_red, m.score_blue, m.length_ms,"
                " (SELECT c.won FROM clutches c WHERE c.match_id = mp.match_id AND c.puuid = mp.puuid) AS clutch_won")
        if match_id:
            row = self.db.one(f"SELECT {cols} FROM match_players mp JOIN matches m USING(match_id)"
                              " WHERE mp.puuid = ? AND mp.match_id = ?", (me, match_id))
        else:
            row = self.db.one(f"SELECT {cols} FROM match_players mp JOIN matches m USING(match_id)"
                              " WHERE mp.puuid = ? AND m.completed = 1 ORDER BY m.start_ms DESC LIMIT 1", (me,))
        if not row:
            return {"empty": True}
        history = self.db.q(f"SELECT {cols} FROM match_players mp JOIN matches m USING(match_id)"
                            " WHERE mp.puuid = ? AND m.queue = ? AND m.start_ms < ? AND m.completed = 1"
                            " ORDER BY m.start_ms DESC LIMIT 20", (me, row["queue"], row["start_ms"]))
        lobby = self.db.q("SELECT puuid, team, score, rounds FROM match_players WHERE match_id = ?",
                          (row["match_id"],))
        cl = self.db.one("SELECT data FROM clutches WHERE match_id = ? AND puuid = ?", (row["match_id"], me))
        cl = json.loads(cl["data"]) if cl else []
        out = recap(row, history, lobby, self.lang, cl)
        out["clutches"] = {"n": len(cl), "won": sum(1 for c in cl if c["won"])}
        rr = self.db.one("SELECT * FROM rr_updates WHERE match_id = ? AND puuid = ?", (row["match_id"], me))
        pred = self.db.one("SELECT ally FROM predictions WHERE match_id = ? AND puuid = ?", (row["match_id"], me))
        summary = self._match_summary(row, rr=rr["rr_earned"] if rr else None)
        from .insights import fame_for_match
        allmine = self.db.q(f"SELECT {cols} FROM match_players mp JOIN matches m USING(match_id)"
                            " WHERE mp.puuid = ? AND m.queue = ? AND m.completed = 1", (me, row["queue"]))
        out["fame"] = fame_for_match(row, allmine, self.lang)
        try:
            tip = self._side_tip(row["match_id"])
            if tip:
                out["tip"] = tip
        except Exception:
            self.log("Seiten-Hinweis fehlgeschlagen:\n" + traceback.format_exc())
        try:
            self.update_tasks()
            out["tasks"] = self._recap_tasks(row["match_id"])
        except Exception:
            self.log("Fehler bei den Aufgaben:\n" + traceback.format_exc())
            out["tasks"] = []
        out.update(match=summary, map_info=self.content.map(row["map_id"]),
                   rank_after=self.content.tier(rr["tier_after"]) if rr and rr["tier_after"] else None,
                   rr_after=rr["rr_after"] if rr else None, prediction=pred["ally"] if pred else None)
        return out

    def diagnose(self) -> str:
        """Bericht für die Fehlersuche, ohne Namen, IDs und Benutzerpfade."""
        import platform
        import re
        import sys
        from .version import __version__
        def clean(text: str) -> str:
            text = re.sub(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}", "<id>", text)
            text = re.sub(r"(?i)([A-Z]:\\Users\\)[^\\/\s]+", r"\1<user>", text)
            text = re.sub(r"(/home/|/Users/)[^/\s]+", r"\1<user>", text)
            text = re.sub(r"[^\s#\"'<>]{2,16}#[^\s#\"'<>]{2,5}\b", "<name>", text)
            return text
        counts = {t: (self.db.one(f"SELECT COUNT(*) AS n FROM {t}") or {}).get("n")
                  for t in ("matches", "rr_updates", "predictions", "replay_util")}
        cfg = {k: v for k, v in self.config.items() if k != "replay_folder"}
        cfg["replay_folder"] = "gesetzt" if self.config.get("replay_folder") else "Standard"
        lines = [f"ValoScope {__version__}", f"System: {platform.platform()}, Python {platform.python_version()},"
                 f" {'exe' if getattr(sys, 'frozen', False) else 'Quellcode'}",
                 f"Status: {self.state} ({self.status_msg}), Demo: {self.demo}",
                 f"Sync: {json.dumps({k: v for k, v in self.sync_info.items()})}",
                 f"Datenbank: {json.dumps(counts)}", f"Einstellungen: {json.dumps(cfg, ensure_ascii=False)}", ""]
        log_lines = []
        path = getattr(self, "log_path", "")
        try:
            with open(path, encoding="utf8", errors="replace") as f:
                log_lines = f.readlines()[-150:]
        except OSError:
            log_lines = ["(kein Log gefunden)\n"]
        lines.append("Letzte Log-Zeilen:")
        return clean("\n".join(lines) + "\n" + "".join(log_lines))

    # ================================================================ Status
    def _resolve_me_name(self) -> str | None:
        """Eigener Riot-Name für die Begrüßung: einmal im Hintergrund holen, dann merken."""
        puuid = self.client.puuid
        if not puuid:
            return None
        cached = getattr(self, "_me_name", None)
        if cached and cached[0] == puuid:
            return cached[1]
        if getattr(self, "_me_name_busy", False) or time.time() - getattr(self, "_me_name_try", 0) < 10:
            return None
        self._me_name_busy, self._me_name_try = True, time.time()

        def run():
            try:
                name = (self.client.names([puuid]) or {}).get(puuid)
                if name and name != "#":
                    self._me_name = (puuid, name)
            except Exception:
                pass
            finally:
                self._me_name_busy = False
        threading.Thread(target=run, daemon=True, name="me-name").start()
        return None

    def status(self) -> dict:
        prog, pending = getattr(self, "_util_progress", None), self._util_pending()
        return {"state": self.state, "message": tr(self.lang, self.status_msg), "demo": self.demo,
                "me_name": self._resolve_me_name(),
                "puuid": self.client.puuid, "live_version": self.live_version,
                "data_version": self.data_version, "util_version": self.util_version, "after_match": self.after_match,
                "replays": {"pending": pending, "total": prog["total"]} if pending else None,
                "sync": self.sync_info, "act": self.content.act_label(self.content.current_act)}

    def live_snapshot(self) -> dict:
        with self._lock:
            return json.loads(json.dumps(dict(self.live, version=self.live_version)))
