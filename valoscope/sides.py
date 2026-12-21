"""Welche Hälfte der Map gehört wem?

Für jede Stelle wird der Laufweg vom Angreifer- und vom Verteidiger-Spawn verglichen (Raster aus der Minimap, Spawns
aus den Map-Daten). Die Grenze gleicher Wege liegt auf fast allen Maps in den Engstellen vor den Spots. Wer als
Verteidiger vor dem Plant deutlich jenseits davon stirbt, ist vorgestoßen.
"""
from __future__ import annotations

import hashlib
import os
import struct
import threading
import zlib

PUSH_M = 15          # so viele Meter jenseits der Mitte gilt es als Vorstoß
FORMAT = b"VSL1"
# Riots Beschriftung liegt hier neben dem echten Spawn (Lage aus Replays)
SPAWN_FIX = {"/game/maps/plummet/plummet": {"attack": (300, 5900), "defense": (12600, 6450)}}
# Fracture: Angreifer kommen von zwei Seiten, eine einzelne Grenze gibt es dort nicht
SKIP = {"/game/maps/canyon/canyon"}


class Halves:
    """lead(map, x, y) in Metern: positiv = näher am Spawn der Angreifer. None = unbekannt."""

    def __init__(self, content, log=print):
        self.content, self.log = content, log
        self.maps: dict = {}
        self.lock = threading.Lock()

    def lead(self, map_id: str, x, y) -> float | None:
        if x is None or y is None:
            return None
        key = (map_id or "").lower()
        if key not in self.maps:
            with self.lock:
                if key not in self.maps:
                    try:
                        self.maps[key] = self._load(key)
                    except Exception as e:
                        self.log(f"Map-Hälften nicht verfügbar ({key}): {e}")
                        self.maps[key] = None
        g = self.maps[key]
        if not g:
            return None
        w, h, xm, ym, xa, ya, data = g
        gx, gy = int((y * xm + xa) * w), int((x * ym + ya) * h)
        for r in range(4):      # Positionen dicht an der Wand: nächste begehbare Zelle
            for dx, dy in ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r), (r, r), (-r, -r), (r, -r), (-r, r)):
                cx, cy = gx + dx, gy + dy
                if 0 <= cx < w and 0 <= cy < h:
                    v = data[cy * w + cx]
                    if v != 255:
                        return v - 127
        return None

    def _load(self, key: str):
        m = self.content.maps.get(key) or {}
        spawns = SPAWN_FIX.get(key) or m.get("spawns")
        if key in SKIP or not m.get("minimap_url") or not spawns or not m.get("xm"):
            return None
        k = (m["xm"], m["ym"], m["xa"], m["ya"])
        name = hashlib.sha1(repr((m["minimap_url"], spawns, k)).encode()).hexdigest()[:20]
        path = os.path.join(self.content.cache_dir, f"half_{name}.bin")
        if os.path.exists(path):
            with open(path, "rb") as f:
                raw = f.read()
            if raw[:4] == FORMAT:
                w, h = struct.unpack("<HH", raw[4:8])
                data = zlib.decompress(raw[8:])
                if len(data) == w * h:
                    return (w, h, *k, data)
        from .passages import Grid
        g = Grid(self.content.image(m["minimap_url"]), *k)
        g.set_spawns(spawns["attack"], spawns["defense"])
        a, d, to_m = g.dist["attack"], g.dist["defense"], 1 / g.scale / 100
        if sum(1 for p, q in zip(a, d) if p >= 0 and q >= 0) < 0.03 * len(a):
            raise ValueError("Spawns nicht verbunden")
        data = bytes(255 if p < 0 or q < 0 else max(0, min(254, round((q - p) * to_m) + 127)) for p, q in zip(a, d))
        with open(path, "wb") as f:
            f.write(FORMAT + struct.pack("<HH", g.w, g.h) + zlib.compress(data))
        return (g.w, g.h, *k, data)


def pushed(ev: dict) -> bool:
    """Als Verteidiger vor dem Plant in der Hälfte der Angreifer."""
    return ev["side"] == "defense" and not ev.get("planted") and (ev.get("lead") or 0) > PUSH_M


def overpeek(ev: dict) -> bool:
    """Als Angreifer nach dem Plant ohne Not gestorben: nicht in Unterzahl und nicht getradet."""
    return ev["side"] == "attack" and bool(ev.get("planted")) and ev.get("own", 0) >= ev.get("foe", 9) and not ev.get("traded")
