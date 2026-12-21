"""Smokes in Durchgängen: schließt der Rauch mit den Kanten ab?

Die Minimap von valorant-api.com ist außerhalb der begehbaren Fläche durchsichtig. Daraus wird ein Raster gebaut
(ohne Bildbibliothek, damit die .exe klein bleibt). Für jede Smoke wird ihr Rand betrachtet: Wo er über begehbaren
Boden läuft, kann ein Gegner herauskommen. Liegt die Smoke bündig in einem Durchgang, ist dieser Bogen auf der
eigenen Seite etwa so breit wie der Durchgang. Ragt sie in den offenen Raum, ist er viel breiter: Der Gegner kann
im Rauch wandern und aus verschiedenen Winkeln kommen.

Welche Seite die eigene ist, ergibt sich aus den Laufwegen: Dort ist der Weg vom eigenen Spawn (verglichen mit dem
gegnerischen) am kürzesten. Ist das nicht eindeutig oder liegt kein Durchgang vor, gibt es keine Bewertung.
"""
from __future__ import annotations

import math
import struct
import zlib
from collections import deque

RAYS = 72
BULGE = 1.8          # Bogen auf der eigenen Seite / engste Stelle, ab hier "ragt heraus"
GOOD = 1.45          # so viel muss der Vorschlag erreichen
MIN_SHIFT = 80       # Einheiten; kleinere Korrekturen sind im Spiel nicht der Rede wert
MAX_WIDTH = 1.85     # Durchgang höchstens so breit (in Radien), sonst deckt ihn keine Smoke ab
SKIP_CODES = {"Wushu"}   # Jett: kurze Bewegungs-Smokes, kein Absperren


def read_png(data: bytes) -> tuple[int, int, list[bytearray]]:
    """Minimaler PNG-Leser für 8-Bit-RGBA ohne Interlacing. Liefert Breite, Höhe und die Zeilen."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("kein PNG")
    pos, idat, head = 8, [], None
    while pos < len(data):
        n, typ = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        if typ == b"IHDR":
            head = struct.unpack(">IIBBBBB", body)
        elif typ == b"IDAT":
            idat.append(body)
        elif typ == b"IEND":
            break
        pos += 12 + n
    if not head or head[2] != 8 or head[3] != 6 or head[6] or head[0] * head[1] > 4096 * 4096:
        raise ValueError("PNG-Format nicht unterstützt")
    w, h = head[0], head[1]
    raw, stride, bpp = zlib.decompress(b"".join(idat)), w * 4, 4
    rows, prev = [], bytearray(stride)
    for y in range(h):
        o = y * (stride + 1)
        f, cur = raw[o], bytearray(raw[o + 1:o + 1 + stride])
        if f == 1:
            for i in range(bpp, stride):
                cur[i] = (cur[i] + cur[i - bpp]) & 255
        elif f == 2:
            cur = bytearray((a + b) & 255 for a, b in zip(cur, prev))
        elif f == 3:
            for i in range(stride):
                cur[i] = (cur[i] + (((cur[i - bpp] if i >= bpp else 0) + prev[i]) >> 1)) & 255
        elif f == 4:
            for i in range(stride):
                a = cur[i - bpp] if i >= bpp else 0
                b, c = prev[i], prev[i - bpp] if i >= bpp else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                cur[i] = (cur[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(cur)
        prev = cur
    return w, h, rows


class Grid:
    """Begehbare Fläche einer Map in halber Bildauflösung."""

    def __init__(self, png: bytes, xm: float, ym: float, xa: float, ya: float):
        w, h, rows = read_png(png)
        self.w, self.h = w // 2, h // 2
        self.xm, self.ym, self.xa, self.ya = xm, ym, xa, ya
        self.scale = abs(xm) * self.w      # Rasterzellen pro Spieleinheit
        self.cells = []
        for y in range(self.h):
            r0, r1, line = rows[2 * y], rows[2 * y + 1], bytearray(self.w)
            for x in range(self.w):
                o, n = 8 * x, 0
                for r in (r0, r1):
                    for p in (o, o + 4):
                        # deckend, keine weiße Wandlinie, keine farbigen Pfeile (Teleporter auf Bind)
                        n += r[p + 3] > 128 and r[p + 2] < 248 and r[p + 1] - r[p] < 40
                line[x] = n >= 3
            self.cells.append(line)
        self.dist = {}

    def to_grid(self, x: float, y: float) -> tuple[float, float]:
        return (y * self.xm + self.xa) * self.w, (x * self.ym + self.ya) * self.h

    def to_game(self, gx: float, gy: float) -> tuple[float, float]:
        return (gy / self.h - self.ya) / self.ym, (gx / self.w - self.xa) / self.xm

    def free(self, gx: float, gy: float) -> bool:
        x, y = int(gx), int(gy)
        return 0 <= x < self.w and 0 <= y < self.h and bool(self.cells[y][x])

    def set_spawns(self, attack, defense) -> None:
        self.dist = {"attack": self._flood(*self.to_grid(*attack)), "defense": self._flood(*self.to_grid(*defense))}

    def _flood(self, gx: float, gy: float) -> list:
        w, h = self.w, self.h
        d = [-1] * (w * h)
        start = None
        for r in range(0, 40):      # nächste freie Zelle am Spawn
            for a in range(0, 360, 15):
                x, y = gx + r * math.cos(math.radians(a)), gy + r * math.sin(math.radians(a))
                if self.free(x, y):
                    start = (int(x), int(y))
                    break
            if start:
                break
        if not start:
            return d
        q = deque([start])
        d[start[1] * w + start[0]] = 0
        while q:
            x, y = q.popleft()
            n = d[y * w + x] + 1
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < w and 0 <= ny < h and self.cells[ny][nx] and d[ny * w + nx] < 0:
                    d[ny * w + nx] = n
                    q.append((nx, ny))
        return d

    def lead(self, gx: float, gy: float, side: str) -> float | None:
        """Je kleiner, desto weiter auf der Seite von `side` (Wegunterschied der beiden Spawns)."""
        i = int(gy) * self.w + int(gx)
        a, b = self.dist["attack"][i], self.dist["defense"][i]
        if a < 0 or b < 0:
            return None
        return a - b if side == "attack" else b - a

    def ray(self, x: float, y: float, dx: float, dy: float, cap: float) -> float:
        s = 0.0
        while s < cap:
            if not self.free(x + dx * s, y + dy * s):
                return s
            s += 0.7
        return cap

    # ---------------------------------------------------------------- eine Smoke
    def _arcs(self, cx, cy, r):
        """Zusammenhängende Stücke des Smoke-Rands über begehbarem Boden, die aus der Mitte erreichbar sind."""
        dirs = [(math.cos(2 * math.pi * i / RAYS), math.sin(2 * math.pi * i / RAYS)) for i in range(RAYS)]
        inside = self._reach(cx, cy, r)
        e = r - 1.0       # eine Zelle innerhalb, sonst reißt der Bogen durch Rundung auf
        open_ = [(int(cx + dx * e), int(cy + dy * e)) in inside for dx, dy in dirs]
        if all(open_):
            return [list(range(RAYS))]
        first = open_.index(False)
        arcs, cur = [], []
        for k in range(1, RAYS + 1):
            i = (first + k) % RAYS
            if open_[i]:
                cur.append(i)
            elif cur:
                arcs.append(cur)
                cur = []
        return [a for a in arcs if len(a) >= 3]

    def _reach(self, cx, cy, r):
        """Zellen in der Smoke, die von ihrer Mitte aus erreichbar sind."""
        start = (int(cx), int(cy))
        if not self.free(*start):
            start = next(((int(cx + s * math.cos(a)), int(cy + s * math.sin(a))) for s in (2, 4, 6)
                          for a in (0, 0.8, 1.6, 2.4, 3.1, 3.9, 4.7, 5.5)
                          if self.free(cx + s * math.cos(a), cy + s * math.sin(a))), None)
            if not start:
                return set()
        seen, todo = {start}, [start]
        while todo:
            x, y = todo.pop()
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if n not in seen and (n[0] + .5 - cx) ** 2 + (n[1] + .5 - cy) ** 2 <= r * r and self.free(*n):
                    seen.add(n)
                    todo.append(n)
        return seen

    def _sides(self, cx, cy, r, side):
        """(eigener Bogen, gegnerischer Bogen) oder None, wenn die Smoke keinen Durchgang absperrt."""
        arcs = self._arcs(cx, cy, r)
        if len(arcs) < 2:
            return None
        res = []
        for a in arcs:
            m = 2 * math.pi * a[len(a) // 2] / RAYS
            x, y = cx + (r - 1) * math.cos(m), cy + (r - 1) * math.sin(m)
            lead = self.lead(x, y, side) if self.free(x, y) else None
            if lead is None:
                return None
            res.append((lead, 2 * math.pi * r * len(a) / RAYS, x, y))
        res.sort()
        lo, hi = res[0][0], res[-1][0]
        if hi - lo < r * 1.2:                   # Seiten nicht eindeutig
            return None
        # Mehrere Öffnungen (Kiste, Pfeiler) je Seite: die größte zählt; dazwischen liegende sind Seitengänge
        own = [q for q in res if q[0] < lo + (hi - lo) * 0.3]
        foe = [q for q in res if q[0] > hi - (hi - lo) * 0.3]
        if len(own) + len(foe) != len(res):
            return None
        return [max(own, key=lambda q: q[1]), max(foe, key=lambda q: q[1])]

    def _narrowest(self, cx, cy, r, own, foe):
        """Engste Stelle in der Smoke zwischen den beiden Seiten."""
        best, step = None, r / 3
        for ix in range(-3, 4):
            for iy in range(-3, 4):
                px, py = cx + ix * step, cy + iy * step
                if math.hypot(px - cx, py - cy) > r * 0.98 or not self.free(px, py):
                    continue
                for k in range(12):
                    dx, dy = math.cos(math.pi * k / 12), math.sin(math.pi * k / 12)
                    s1 = (own[2] - px) * dy - (own[3] - py) * dx
                    s2 = (foe[2] - px) * dy - (foe[3] - py) * dx
                    if s1 * s2 >= 0:            # trennt die beiden Seiten nicht
                        continue
                    cap = 2 * r
                    w = self.ray(px, py, dx, dy, cap) + self.ray(px, py, -dx, -dy, cap)
                    if best is None or w < best:
                        best = w
        return best

    def _bulge(self, cx, cy, r, side):
        s = self._sides(cx, cy, r, side)
        if not s:
            return None
        w = self._narrowest(cx, cy, r, s[0], s[1])
        if not w or w > MAX_WIDTH * r:
            return None
        return s[0][1] / w, s, w

    def rate(self, x: float, y: float, radius: float, side: str) -> dict | None:
        """{"edge": "flush"} oder {"edge": "bulge", "fix": (x, y), "shift": Einheiten}; None = keine Aussage."""
        cx, cy = self.to_grid(x, y)
        r = radius * self.scale
        b = self._bulge(cx, cy, r, side)
        if not b:
            return None
        ratio, (own, foe), width = b
        if ratio < BULGE:
            return {"edge": "flush", "ratio": round(ratio, 2)}
        # Lässt sie sich zum Gegner hin so verschieben, dass sie dicht bleibt und bündig abschließt?
        dx, dy = foe[2] - own[2], foe[3] - own[3]
        n = math.hypot(dx, dy) or 1
        base = math.atan2(dy / n, dx / n)
        best = None
        for k in range(2, 15):
            s = k * r / 12
            for turn in (0, 0.35, -0.35, 0.7, -0.7):
                nx, ny = cx + s * math.cos(base + turn), cy + s * math.sin(base + turn)
                if not self.free(nx, ny):
                    continue
                ns = self._sides(nx, ny, r, side)      # schnell vorsortieren, dann genau prüfen
                if not ns or ns[0][1] > GOOD * 1.15 * width:
                    continue
                nb = self._bulge(nx, ny, r, side)
                if nb and nb[0] <= GOOD:
                    best = (s, nx, ny)
                    break
            if best:
                break
        if not best or best[0] / self.scale < MIN_SHIFT:
            return None
        return {"edge": "bulge", "ratio": round(ratio, 2), "fix": self.to_game(best[1], best[2]),
                "shift": round(best[0] / self.scale)}


def spawns(abilities: list[dict]) -> list[tuple[float, float]] | None:
    """Die beiden Spawns: Dort entstehen zu Beginn der ersten Runde die Fähigkeiten-Objekte beider Teams."""
    pts = [(a["x"], a["y"]) for a in abilities if a["t"] < 30]
    if len(pts) < 4:
        return None
    p0 = pts[0]
    p1 = max(pts, key=lambda p: math.dist(p, p0))
    if math.dist(p0, p1) < 5000:
        return None
    out = []
    for near, far in ((p0, p1), (p1, p0)):
        grp = [p for p in pts if math.dist(p, near) < math.dist(p, far)]
        out.append((sorted(p[0] for p in grp)[len(grp) // 2], sorted(p[1] for p in grp)[len(grp) // 2]))
    return out


def annotate(rep: dict, grid: Grid, radius_of) -> int:
    """Schreibt an jede Smoke die Bewertung für beide Spawns ("edge": [erster, zweiter]). Welcher Spawn zu
    welchem Team gehört, steht erst mit den Match-Daten fest (utility.evaluate)."""
    sp = spawns(rep.get("abilities") or [])
    if not sp:
        return 0
    rep["spawns"] = sp
    grid.set_spawns(sp[0], sp[1])
    n = 0
    for u in rep["util"]:
        if u["cat"] == "smoke" and u["code"] not in SKIP_CODES:
            r = radius_of(u["code"])
            u["edge"] = [grid.rate(u["x"], u["y"], r, "attack"), grid.rate(u["x"], u["y"], r, "defense")]
            n += 1
    return n
