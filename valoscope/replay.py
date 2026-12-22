"""Liest Valorant-Replay-Dateien (.vrf, ab Patch 11.06).

Aufbau (selbst analysiert, nicht offiziell dokumentiert):
  * Kopf: Magic 0x43F4EFDD, Versionen, UTF-16-Match-ID (= Riot-Match-ID), Aufnahmezeit (.NET-Ticks)
  * JSON-Metadaten (Loadouts …)
  * Unreal-Engine-Replay-Chunks: [u32 Typ][i32 Größe][Daten]
      Typ 1 = Replay-Daten (Oodle-komprimierter Netzwerkstrom)
      Typ 2 = Checkpoint, Typ 3 = Ereignis (Kills, Rundenstart, Ulti, Spike …)
Entpacken braucht das Paket „pyooz“ (Open-Source-Oodle-Dekompressor, GPLv3).
"""
from __future__ import annotations

import datetime
import os
import re
import struct
import subprocess

MAGIC = 0x43F4EFDD
EVENT_GROUPS = {
    "roundStarted": "round_start", "characterDeath": "death", "characterUltimateUsed": "ultimate",
    "spikePlanted": "plant", "spikeDefused": "defuse", "spikeExploded": "explode", "switchTeams": "switch_sides",
}


def demos_dir() -> str:
    return os.path.join(os.getenv("LOCALAPPDATA") or os.path.expanduser("~"), "VALORANT", "Saved", "Demos")


def _fstr(b: bytes, o: int):
    n = struct.unpack_from("<i", b, o)[0]
    o += 4
    if n >= 0:
        return b[o:o + n].rstrip(b"\0").decode("latin1"), o + n
    return b[o:o - 2 * n].decode("utf-16-le").rstrip("\0 "), o - 2 * n


class ReplayFile:
    def __init__(self, path: str):
        self.path = path
        with open(path, "rb") as f:
            self.data = f.read()
        d = self.data
        magic = struct.unpack_from("<I", d, 0)[0]
        if magic != MAGIC:
            raise ValueError("Keine Valorant-Replay-Datei")
        # Match-ID als UTF-16-String an fester Position
        self.match_id, o = _fstr(d, 0x2C)
        self.match_id = self.match_id.strip().lower()
        ticks = struct.unpack_from("<q", d, o + 4)[0]
        self.recorded_at = datetime.datetime(1, 1, 1, tzinfo=datetime.timezone.utc) + datetime.timedelta(microseconds=ticks // 10)
        head = d[:300_000]
        m = re.search(rb"\+\+Ares-Core\+release-([0-9.]+)", head)
        self.version = m.group(1).decode() if m else ""
        m = re.search(rb"/Game/Maps/[A-Za-z0-9_]+/[A-Za-z0-9_]+", head)
        self.map_id = m.group().decode() if m else ""
        self.chunks = self._find_chunks()

    def _find_chunks(self) -> list[tuple[int, int, int]]:
        """Sucht den Beginn der Chunk-Kette (nach dem JSON) und liest alle Chunks."""
        d = self.data
        start = d.find(b"LinuxServer\0")
        if start < 0:
            raise ValueError("Chunk-Bereich nicht gefunden")
        # Kette beginnt kurz nach dem Servernamen; ersten gültigen Chunk-Kopf suchen
        for off in range(start + 12, start + 64):
            chunks, o = [], off
            while o + 8 <= len(d):
                t, size = struct.unpack_from("<Ii", d, o)
                if t > 3 or size <= 0 or o + 8 + size > len(d):
                    break
                chunks.append((o, t, size))
                o += 8 + size
            if o == len(d) and chunks:
                return chunks
        raise ValueError("Chunk-Kette unvollständig")

    # ------------------------------------------------------------------ Ereignisse
    def events(self) -> list[dict]:
        out = []
        for off, t, size in self.chunks:
            if t != 3:
                continue
            body = self.data[off + 8: off + 8 + size]
            _eid, o = _fstr(body, 0)
            group, o = _fstr(body, o)
            meta, o = _fstr(body, o)
            t1, _t2, dsz = struct.unpack_from("<IIi", body, o)
            o += 12
            payload = body[o:o + dsz]
            ev = {"type": EVENT_GROUPS.get(group, group), "time_ms": t1, "meta": meta}
            if group == "roundStarted":
                ev["round"] = int(meta) + 1 if meta.isdigit() else None
            if group in ("characterDeath", "characterUltimateUsed") and len(payload) >= 12:
                # Netzwerk-IDs der beteiligten Spielfiguren (Zuordnung zu Spielern folgt mit dem Strom-Parser)
                ev["actors"] = list(struct.unpack_from("<II", payload, 4)) if group == "characterDeath" \
                    else [struct.unpack_from("<I", payload, 4)[0]]
            out.append(ev)
        out.sort(key=lambda e: e["time_ms"])
        # Runde zu jedem Ereignis
        rnd = 0
        for e in out:
            if e["type"] == "round_start":
                rnd = e.get("round") or rnd + 1
            e.setdefault("round", rnd)
        return out

    # ------------------------------------------------------------------ Netzwerkstrom
    def stream_blocks(self):
        """Entpackte Replay-Datenblöcke: (start_ms, end_ms, bytes)."""
        import ooz  # pyooz
        for off, t, size in self.chunks:
            if t != 1:
                continue
            body = self.data[off + 8: off + 8 + size]
            start, end, _sz = struct.unpack_from("<IIi", body, 0)
            dec, _dec2, comp = struct.unpack_from("<iii", body, 12)
            yield start, end, ooz.decompress(body[24:24 + comp], dec)

    def player_characters(self) -> dict:
        """subject -> characterId aus den JSON-Metadaten im Kopf (playerLoadouts)."""
        import json
        head = self.data[:2_000_000]
        k = head.find(b'"playerLoadouts"')
        if k < 0:
            return {}
        i = head.rfind(b"{", 0, k)
        try:
            obj, _ = json.JSONDecoder().raw_decode(head[i:].decode("latin1"))
        except ValueError:
            return {}
        return {p.get("subject"): (p.get("characterId") or "").lower() for p in obj.get("playerLoadouts", [])}

    def summary(self) -> dict:
        ev = self.events()
        rounds = max((e["round"] for e in ev), default=0)
        ults = {}
        for e in ev:
            if e["type"] == "ultimate":
                ults.setdefault(e["round"], 0)
                ults[e["round"]] += 1
        return {
            "match_id": self.match_id, "recorded_at": self.recorded_at.isoformat(), "version": self.version,
            "map_id": self.map_id, "rounds": rounds, "size_mb": round(len(self.data) / 1e6, 1),
            "events": {k: sum(1 for e in ev if e["type"] == k) for k in set(e["type"] for e in ev)},
            "ultimates_per_round": ults,
        }


def scan(folder: str | None = None) -> list[dict]:
    """Alle Replays im Ordner: nur Kopf lesen (schnell genug, Dateien sind ~60 MB)."""
    folder = folder or demos_dir()
    out = []
    if not os.path.isdir(folder):
        return out
    for fn in os.listdir(folder):
        if not fn.lower().endswith(".vrf"):
            continue
        p = os.path.join(folder, fn)
        try:
            with open(p, "rb") as f:
                head = f.read(0x300)
            if struct.unpack_from("<I", head, 0)[0] != MAGIC:
                continue
            mid, o = _fstr(head, 0x2C)
            ticks = struct.unpack_from("<q", head, o + 4)[0]
            rec = datetime.datetime(1, 1, 1, tzinfo=datetime.timezone.utc) + datetime.timedelta(microseconds=ticks // 10)
            out.append({"path": p, "match_id": mid.strip().lower(), "recorded_at": rec.isoformat(),
                        "mtime": os.path.getmtime(p), "size": os.path.getsize(p)})
        except Exception:
            continue
    return out


def show_in_folder(path: str) -> bool:
    """Öffnet den Ordner im Explorer und markiert die Datei."""
    if os.name != "nt" or not path or not os.path.isfile(path):
        return False
    # explorer verlangt genau diese Schreibweise; Anführungszeichen sind in Windows-Dateinamen nicht möglich
    subprocess.Popen(f'explorer /select,"{os.path.normpath(path)}"')
    return True


if __name__ == "__main__":
    import json
    import sys
    r = ReplayFile(sys.argv[1])
    print(json.dumps(r.summary(), indent=2, ensure_ascii=False))
    print("Erste Ereignisse:", r.events()[:6])
