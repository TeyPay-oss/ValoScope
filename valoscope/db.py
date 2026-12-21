"""Lokale SQLite-Datenbank für Matches, RR-Verlauf und Begegnungen."""
from __future__ import annotations

import json
import sqlite3
import threading
import zlib

SCHEMA = """
CREATE TABLE IF NOT EXISTS matches (
    match_id TEXT PRIMARY KEY, map_id TEXT, queue TEXT, start_ms INTEGER, length_ms INTEGER,
    season TEXT, ranked INTEGER, rounds INTEGER, score_red INTEGER, score_blue INTEGER,
    completed INTEGER, raw BLOB
);
CREATE TABLE IF NOT EXISTS match_players (
    match_id TEXT, puuid TEXT, name TEXT, team TEXT, party TEXT, agent TEXT, tier INTEGER,
    kills INTEGER, deaths INTEGER, assists INTEGER, score INTEGER, rounds INTEGER,
    damage INTEGER, hs INTEGER, bs INTEGER, ls INTEGER, fk INTEGER, fd INTEGER, kast INTEGER,
    multi3 INTEGER, aces INTEGER, plants INTEGER, defuses INTEGER, won INTEGER,
    PRIMARY KEY (match_id, puuid)
);
CREATE INDEX IF NOT EXISTS idx_mp_puuid ON match_players(puuid);
CREATE TABLE IF NOT EXISTS rr_updates (
    match_id TEXT, puuid TEXT, start_ms INTEGER, map_id TEXT, season TEXT,
    tier_before INTEGER, tier_after INTEGER, rr_before INTEGER, rr_after INTEGER,
    rr_earned INTEGER, afk INTEGER, PRIMARY KEY (match_id, puuid)
);
-- Spieler, die live NICHT im Streamer-Modus waren (nur diese Namen zeigen wir an)
CREATE TABLE IF NOT EXISTS public_players (
    puuid TEXT PRIMARY KEY, name TEXT, updated_ms INTEGER
);
-- Utility-Auswertung aus Replays (.vrf), einmal extrahiert und gecacht
CREATE TABLE IF NOT EXISTS replay_util (
    match_id TEXT PRIMARY KEY, version INTEGER, path TEXT, mtime REAL, data BLOB
);
-- Clutches je Spieler und Match (nur eigene Matches), aus den Rohdaten berechnet
CREATE TABLE IF NOT EXISTS clutches (
    match_id TEXT, puuid TEXT, version INTEGER, reached INTEGER, won INTEGER, data TEXT,
    PRIMARY KEY (match_id, puuid)
);
-- Siegchance, wie sie im Live-Match angezeigt wurde (für die Auswertung, ob sie stimmt)
CREATE TABLE IF NOT EXISTS predictions (
    match_id TEXT PRIMARY KEY, puuid TEXT, created_ms INTEGER, queue TEXT, ally INTEGER, factors TEXT
);
-- Aufgaben aus der Entwicklung: Ziel für die nächsten Matches, danach abgerechnet
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT, puuid TEXT, metric TEXT, reason TEXT, created_ms INTEGER,
    baseline REAL, ref REAL, prev REAL, target REAL, need INTEGER, status TEXT,
    finished_ms INTEGER, result REAL
);
CREATE TABLE IF NOT EXISTS encounters (
    puuid TEXT, match_id TEXT, seen_ms INTEGER, relation TEXT, agent TEXT,
    PRIMARY KEY (puuid, match_id)
);
"""

PLAYER_COLS = ["match_id", "puuid", "name", "team", "party", "agent", "tier", "kills", "deaths",
               "assists", "score", "rounds", "damage", "hs", "bs", "ls", "fk", "fd", "kast",
               "multi3", "aces", "plants", "defuses", "won"]
MATCH_COLS = ["match_id", "map_id", "queue", "start_ms", "length_ms", "season", "ranked", "rounds",
              "score_red", "score_blue", "completed"]


# Schema-Änderungen nach Version 1. Jede Funktion bekommt die Verbindung und hebt um genau eine
# Version an; neue Tabellen gehören stattdessen einfach mit IF NOT EXISTS in SCHEMA.
# Beispiel:  2: lambda c: c.execute("ALTER TABLE matches ADD COLUMN mode TEXT"),
MIGRATIONS: dict = {}
SCHEMA_VERSION = 1 + len(MIGRATIONS)


class DB:
    def __init__(self, path: str):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.lock = threading.Lock()
        with self.lock:
            self.conn.executescript(SCHEMA)
            self._migrate()

    def _migrate(self) -> None:
        current = self.conn.execute("PRAGMA user_version").fetchone()[0] or 1
        if current > SCHEMA_VERSION:
            # Datenbank stammt von einer neueren ValoScope-Version: lesen geht, aber nichts zurückbauen
            return
        for v in range(current + 1, SCHEMA_VERSION + 1):
            with self.conn:
                MIGRATIONS[v](self.conn)
                self.conn.execute(f"PRAGMA user_version={v}")
        if current == 1:
            self.conn.execute(f"PRAGMA user_version={SCHEMA_VERSION}")

    def q(self, sql: str, args=()) -> list[dict]:
        with self.lock:
            return [dict(r) for r in self.conn.execute(sql, args).fetchall()]

    def one(self, sql: str, args=()):
        rows = self.q(sql, args)
        return rows[0] if rows else None

    def has_match(self, match_id: str) -> bool:
        return self.one("SELECT 1 AS x FROM matches WHERE match_id=?", (match_id,)) is not None

    def save_match(self, parsed: dict, raw: dict | None) -> None:
        m = parsed["match"]
        blob = zlib.compress(json.dumps(raw).encode()) if raw else None
        with self.lock, self.conn:
            self.conn.execute(
                f"INSERT OR REPLACE INTO matches ({','.join(MATCH_COLS)}, raw) "
                f"VALUES ({','.join('?' * (len(MATCH_COLS) + 1))})",
                [m[c] for c in MATCH_COLS] + [blob])
            self.conn.executemany(
                f"INSERT OR REPLACE INTO match_players ({','.join(PLAYER_COLS)}) "
                f"VALUES ({','.join('?' * len(PLAYER_COLS))})",
                [[m["match_id"] if c == "match_id" else p[c] for c in PLAYER_COLS]
                 for p in parsed["players"]])

    def save_rr(self, puuid: str, updates: list[dict]) -> bool:
        """Speichert RR-Änderungen. True, wenn etwas Neues dabei war."""
        def seen():
            return {(r["match_id"], r["tier_after"], r["rr_after"], r["rr_earned"]) for r in
                    self.q("SELECT match_id, tier_after, rr_after, rr_earned FROM rr_updates WHERE puuid=?", (puuid,))}
        before = seen()
        with self.lock, self.conn:
            self.conn.executemany(
                "INSERT OR REPLACE INTO rr_updates VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                [(u["MatchID"], puuid, u.get("MatchStartTime", 0), u.get("MapID", ""),
                  u.get("SeasonID", ""), u.get("TierBeforeUpdate", 0), u.get("TierAfterUpdate", 0),
                  u.get("RankedRatingBeforeUpdate", 0), u.get("RankedRatingAfterUpdate", 0),
                  u.get("RankedRatingEarned", 0), u.get("AFKPenalty", 0)) for u in updates])
        return seen() != before

    def mark_public(self, puuid: str, name: str, now_ms: int) -> None:
        with self.lock, self.conn:
            self.conn.execute("INSERT OR REPLACE INTO public_players VALUES (?,?,?)",
                              (puuid, name, now_ms))

    def set_player_names(self, names: dict[str, str]) -> None:
        """Fehlende Namen in allen gespeicherten Matches nachtragen."""
        with self.lock, self.conn:
            self.conn.executemany("UPDATE match_players SET name=? WHERE puuid=? AND (name IS NULL OR name='')",
                                  [(n, p) for p, n in names.items()])

    def add_encounter(self, puuid, match_id, now_ms, relation, agent) -> None:
        with self.lock, self.conn:
            self.conn.execute("INSERT OR IGNORE INTO encounters VALUES (?,?,?,?,?)",
                              (puuid, match_id, now_ms, relation, agent))

    def save_prediction(self, match_id, puuid, now_ms, queue, ally, factors) -> None:
        with self.lock, self.conn:
            self.conn.execute("INSERT OR REPLACE INTO predictions VALUES (?,?,?,?,?,?)",
                              (match_id, puuid, now_ms, queue, ally, json.dumps(factors)))

    def replay_state(self, match_id: str):
        """Wie replay_util, aber ohne die Daten zu entpacken."""
        return self.one("SELECT version, mtime, data IS NOT NULL AS ok FROM replay_util WHERE match_id=?", (match_id,))

    def replay_util(self, match_id: str):
        row = self.one("SELECT version, mtime, data FROM replay_util WHERE match_id=?", (match_id,))
        if not row:
            return None
        row["data"] = json.loads(zlib.decompress(row["data"])) if row["data"] else None
        return row

    def save_replay_util(self, match_id: str, version: int, path: str, mtime: float, data: dict | None) -> None:
        blob = zlib.compress(json.dumps(data).encode()) if data is not None else None
        with self.lock:
            self.conn.execute("INSERT OR REPLACE INTO replay_util VALUES (?,?,?,?,?)",
                              (match_id, version, path, mtime, blob))
            self.conn.commit()

    def save_clutches(self, match_id: str, version: int, players: dict[str, list]) -> None:
        with self.lock, self.conn:
            self.conn.executemany("INSERT OR REPLACE INTO clutches VALUES (?,?,?,?,?,?)",
                                  [(match_id, p, version, len(c), sum(1 for x in c if x["won"]), json.dumps(c))
                                   for p, c in players.items()])

    def _exec(self, sql: str, args=()) -> None:
        with self.lock, self.conn:
            self.conn.execute(sql, args)

    def add_task(self, puuid, t: dict, created_ms: int, need: int) -> None:
        self._exec("INSERT INTO tasks (puuid, metric, reason, created_ms, baseline, ref, prev, target, need, status)"
                   " VALUES (?,?,?,?,?,?,?,?,?, 'active')",
                   (puuid, t["metric"], t["reason"], created_ms, t["baseline"], t.get("ref"), t.get("before"),
                    t["target"], need))

    def finish_task(self, task_id: int, status: str, finished_ms, result) -> None:
        self._exec("UPDATE tasks SET status = ?, finished_ms = ?, result = ? WHERE id = ?",
                   (status, finished_ms, result, task_id))

    def public_names(self) -> dict[str, str]:
        return {r["puuid"]: r["name"] for r in self.q("SELECT puuid, name FROM public_players")}
