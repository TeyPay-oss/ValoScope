"""Parser für den Unreal-Engine-5-Netzwerkstrom in Valorant-Replays.

Ebene 1 (dieses Modul, Teil A): Frames auf Byte-Ebene
  Frame = LevelIndex, Zeit, NetFieldExports (Eigenschaftsnamen), NetGUID-Exporte,
          Streaming-Levels, External Data, Pakete
Ebene 2 (Teil B): Pakete -> Bunches -> Kanäle -> Actor-Spawns + Eigenschaften (Bit-Ebene)

Grundlage: öffentlich bekannter Aufbau des Unreal-Replay-Formats (DemoNetDriver/ReplayHelper),
angepasst an das, was in den Valorant-Dateien tatsächlich steht.
"""
from __future__ import annotations

import struct


class ByteReader:
    __slots__ = ("b", "p", "end")

    def __init__(self, b: bytes, p: int = 0, end: int | None = None):
        self.b, self.p = b, p
        self.end = len(b) if end is None else end

    def u8(self):
        v = self.b[self.p]; self.p += 1; return v

    def u32(self):
        v = struct.unpack_from("<I", self.b, self.p)[0]; self.p += 4; return v

    def i32(self):
        v = struct.unpack_from("<i", self.b, self.p)[0]; self.p += 4; return v

    def u64(self):
        v = struct.unpack_from("<Q", self.b, self.p)[0]; self.p += 8; return v

    def f32(self):
        v = struct.unpack_from("<f", self.b, self.p)[0]; self.p += 4; return v

    def packed(self):
        """FArchive::SerializeIntPacked: 7 Bit je Byte, Bit 0 = weiteres Byte folgt."""
        val, shift = 0, 0
        while True:
            c = self.b[self.p]; self.p += 1
            val |= (c >> 1) << shift
            shift += 7
            if not (c & 1):
                return val

    def fstring(self):
        n = self.i32()
        if n == 0:
            return ""
        if n > 0:
            s = self.b[self.p:self.p + n]; self.p += n
            return s.rstrip(b"\0").decode("latin1")
        s = self.b[self.p:self.p - 2 * n]; self.p += -2 * n
        return s.decode("utf-16-le").rstrip("\0")

    def bytes(self, n):
        s = self.b[self.p:self.p + n]; self.p += n; return s

    def fname(self):
        hardcoded = self.u8()
        if hardcoded:
            return f"#{self.packed()}"
        s = self.fstring()
        num = self.i32()
        return s if num == 0 else f"{s}_{num - 1}"

    @property
    def done(self):
        return self.p >= self.end


class ExportGroup:
    __slots__ = ("path", "count", "fields")

    def __init__(self, path, count):
        self.path, self.count, self.fields = path, count, {}


class FrameReader:
    """Liest Frames aus einem entpackten Replay-Datenblock."""

    def __init__(self):
        self.groups_by_index: dict[int, ExportGroup] = {}   # PathNameIndex -> Gruppe
        self.guid_exports: list[bytes] = []                  # rohe NetGUID-Exportdaten

    def read_net_field_exports(self, r: ByteReader):
        n = r.packed()
        for _ in range(n):
            idx = r.packed()
            exported = r.packed()
            if exported:
                path = r.fstring()
                count = r.packed()
                grp = self.groups_by_index.get(idx)
                if grp is None or grp.path != path:
                    grp = ExportGroup(path, count)
                    self.groups_by_index[idx] = grp
            else:
                grp = self.groups_by_index.get(idx)
            flags = r.u8()
            if flags:
                handle = r.packed()
                _checksum = r.u32()
                name = r.fname()
                if grp is not None:
                    grp.fields[handle] = name

    def read_net_export_guids(self, r: ByteReader):
        n = r.packed()
        for _ in range(n):
            size = r.i32()
            self.guid_exports.append(r.bytes(size))

    def frames(self, data: bytes):
        r = ByteReader(data)
        while not r.done:
            level = r.i32()
            t = r.f32()
            self.read_net_field_exports(r)
            self.read_net_export_guids(r)
            n_levels = r.packed()
            levels = [r.fstring() for _ in range(n_levels)]
            _ext_offset = r.u64()
            # External Data
            while True:
                bits = r.packed()
                if bits == 0:
                    break
                _guid = r.packed()
                r.p += (bits + 7) // 8
            packets = []
            while True:
                _seen_level = r.packed()
                size = r.i32()          # Größe 0 beendet die Paketliste
                if size == 0:
                    break
                packets.append(r.bytes(size))
            yield {"level": level, "time": t, "levels": levels, "packets": packets}


# ====================================================================== Ebene 2: Bit-Ebene
class BitReader:
    """Liest Bits LSB-zuerst wie Unreals FBitReader (über ein bytes-Objekt, ohne Kopien)."""
    __slots__ = ("b", "pos", "end")

    def __init__(self, data: bytes, bits: int | None = None, pos: int = 0):
        self.b = data
        self.pos = pos
        self.end = len(data) * 8 if bits is None else bits

    @classmethod
    def packet(cls, data: bytes):
        last = data[-1]
        if last == 0:
            raise ValueError("Paket ohne Abschluss-Bit")
        return cls(data, (len(data) - 1) * 8 + last.bit_length() - 1)

    def bit(self) -> int:
        p = self.pos
        if p >= self.end:
            raise EOFError("Bit hinter dem Ende")
        self.pos = p + 1
        return (self.b[p >> 3] >> (p & 7)) & 1

    def bits(self, n: int) -> int:
        if n == 0:
            return 0
        p = self.pos
        if p + n > self.end:
            raise EOFError(f"lese {n} Bits bei {p}/{self.end}")
        i = p >> 3
        j = (p + n + 7) >> 3
        v = int.from_bytes(self.b[i:j], "little") >> (p & 7)
        self.pos = p + n
        return v & ((1 << n) - 1)

    def read_int(self, max_value: int) -> int:
        value, mask = 0, 1
        while value + mask < max_value and mask:
            if self.bit():
                value |= mask
            mask <<= 1
        return value

    def packed(self) -> int:
        value, shift = 0, 0
        while True:
            byte = self.bits(8)
            value |= (byte >> 1) << shift
            shift += 7
            if not (byte & 1):
                return value

    def u8(self):
        return self.bits(8)

    def u16(self):
        return self.bits(16)

    def u32(self):
        return self.bits(32)

    def i32(self):
        v = self.bits(32)
        return v - (1 << 32) if v & 0x80000000 else v

    def f32(self):
        return struct.unpack("<f", self.bits(32).to_bytes(4, "little"))[0]

    def f64(self):
        return struct.unpack("<d", self.bits(64).to_bytes(8, "little"))[0]

    def fstring(self) -> str:
        n = self.i32()
        if n == 0:
            return ""
        if n > 0:
            if n > 4096:
                raise ValueError("FString zu lang")
            return self.bits(8 * n).to_bytes(n, "little").rstrip(b"\0").decode("latin1")
        n = -n
        if n > 4096:
            raise ValueError("FString zu lang")
        return self.bits(16 * n).to_bytes(2 * n, "little").decode("utf-16-le", "replace").rstrip("\0")

    def fname(self) -> str:
        if self.bit():
            return f"#{self.packed()}"
        s = self.fstring()
        num = self.i32()
        return s if num == 0 else f"{s}_{num - 1}"

    def sub(self, nbits: int) -> "BitReader":
        if self.pos + nbits > self.end:
            raise EOFError("Unterbereich hinter dem Ende")
        r = BitReader(self.b, self.pos + nbits, self.pos)
        self.pos += nbits
        return r

    def take(self, nbits: int) -> tuple[int, int]:
        """Gibt (Wert, Bitanzahl) zum Zusammensetzen von Teil-Bunches zurück."""
        return self.bits(nbits), nbits

    @property
    def left(self):
        return self.end - self.pos

    @property
    def at_end(self):
        return self.pos >= self.end


def join_bits(parts: list[tuple[int, int]]) -> BitReader:
    v, n = 0, 0
    for val, cnt in parts:
        v |= val << n
        n += cnt
    return BitReader(v.to_bytes((n + 7) // 8 or 1, "little"), n)


MAX_PACKET_BITS = 2048 * 8   # MAX_DEMO_READ_WRITE_BUFFER * 8
CLOSE_REASON_MAX = 15


def read_bunches(packet: bytes, partial_custom_final: bool = False, extra_bit: bool = True):
    """Zerlegt ein Paket in Bunches (Köpfe + Daten-Leser)."""
    r = BitReader.packet(packet)
    while not r.at_end:
        b = {}
        control = r.bit()
        b["open"] = r.bit() if control else 0
        b["close"] = r.bit() if control else 0
        b["close_reason"] = r.read_int(CLOSE_REASON_MAX) if b["close"] else None
        b["paused"] = r.bit()
        b["reliable"] = r.bit()
        b["ch"] = r.packed()
        b["exports"] = r.bit()
        b["must_map"] = r.bit()
        b["partial"] = r.bit()
        if b["partial"]:
            b["p_initial"] = r.bit()
            b["p_final"] = r.bit()
            if partial_custom_final:
                b["p_custom_final"] = r.bit()
        if extra_bit:                       # Valorant/UE5.3: zusätzliches Flag nach dem Partial-Block
            b["x"] = r.bit()
        b["name"] = r.fname() if (b["reliable"] or b["open"]) else None
        nbits = r.read_int(MAX_PACKET_BITS)
        b["nbits"] = nbits
        b["data"] = r.sub(nbits)
        yield b


def parse_guid_export(r, cache: dict, depth: int = 0):
    """InternalLoadObject im Export-Modus: GUID, Flags, [Outer, Name, Checksumme]."""
    guid = r.packed()
    if guid == 0 or depth > 16:
        return guid
    flags = r.u8()
    if flags & 1:
        outer = parse_guid_export(r, cache, depth + 1)
        name = r.fstring()
        if flags & 4:
            r.u32()
        cache[guid] = (outer, name)
    return guid


def guid_path(cache, guid, limit=12):
    parts = []
    while guid and guid in cache and limit:
        outer, name = cache[guid]
        parts.append(name)
        guid = outer
        limit -= 1
    return ".".join(reversed(parts))


def read_quantized_vector(r: BitReader, scale: int = 10):
    """UE5 UE::Net::ReadQuantizedVector (FVector_NetQuantize10 & Co.)."""
    info = r.read_int(1 << 7)
    bits = info & 63
    extra = info >> 6
    if bits:
        sign = 1 << (bits - 1)
        x = (r.bits(bits) ^ sign) - sign
        y = (r.bits(bits) ^ sign) - sign
        z = (r.bits(bits) ^ sign) - sign
        if extra:
            return (x / scale, y / scale, z / scale)
        return (float(x), float(y), float(z))
    if extra:
        return (r.f64(), r.f64(), r.f64())
    return (r.f32(), r.f32(), r.f32())


def read_cond_vector(r: BitReader, scale=10):
    """ConditionallySerializeQuantizedVector: [Quantisiert-Bit] + Vektor."""
    if r.bit():
        return read_quantized_vector(r, scale)
    return (r.f64(), r.f64(), r.f64())


def read_rotator(r: BitReader):
    out = []
    for _ in range(3):
        out.append(r.bits(16) * 360.0 / 65536 if r.bit() else 0.0)
    return tuple(out)


def read_spawn_info(r: BitReader):
    info = {}
    if r.bit():
        info["loc"] = read_cond_vector(r)
    if r.bit():
        info["rot"] = read_rotator(r)
    if r.bit():
        info["scale"] = read_cond_vector(r)
    if r.bit():
        info["vel"] = read_cond_vector(r)
    return info


def read_content_blocks(r: BitReader):
    """Liest Content-Blöcke bis zum Bunch-Ende; liefert Liste (ist_actor, objekt_guid, klasse_guid, payload)."""
    blocks = []
    while not r.at_end:
        has_rep_layout = r.bit()
        is_actor = r.bit()
        obj = cls = None
        if not is_actor:
            obj = r.packed()
            stably_named = r.bit()
            if not stably_named:
                cls = r.packed()
                r.bit()                  # Valorant: 1 Flag-Bit, keine Outer-GUID
        nbits = r.packed()
        blocks.append((has_rep_layout, is_actor, obj, cls, r.sub(nbits)))
    return blocks


def is_dynamic(guid: int) -> bool:
    return guid > 0 and not guid & 1


def read_properties(payload: BitReader, group: ExportGroup | None, wanted: set | None = None):
    """ReceiveProperties_BackwardsCompatible: (Handle+1, Bitanzahl, Daten) bis Handle 0."""
    out = {}
    if payload.at_end:
        return out
    payload.bit()                       # bDoChecksum
    while not payload.at_end:
        h = payload.packed()
        if h == 0:
            break
        nbits = payload.packed()
        data = payload.sub(nbits)
        name = group.fields.get(h - 1, f"#{h - 1}") if group else f"#{h - 1}"
        if wanted is None or name in wanted:
            out[name] = data
    return out


class ActorTracker:
    """Verfolgt Actor-Kanäle: Spawn (Archetyp, Position, Zeit), Eigenschaften, Schließen."""

    def __init__(self, want_archetype=None, want_props=("Owner", "Instigator")):
        self.frames = FrameReader()
        self.cache: dict[int, tuple] = {}
        self._exports_done = 0
        self.channels: dict[int, dict] = {}     # ch -> laufender Actor
        self.partial: dict[int, list] = {}
        self.actors: list[dict] = []
        self.want_archetype = want_archetype or (lambda name: True)
        self.want_props = set(want_props) if want_props else None
        self.errors = 0
        self.time = 0.0

    # ------------------------------------------------------------------ Hilfen
    def path(self, guid):
        return guid_path(self.cache, guid)

    def group_for(self, arch_path: str):
        # "/Game/X/Foo.Default__Foo_C" -> Gruppe "/Game/X/Foo.Foo_C"
        if ".Default__" in arch_path:
            pkg, obj = arch_path.split(".Default__", 1)
            cls_path = f"{pkg}.{obj}"
            for g in self.frames.groups_by_index.values():
                if g.path == cls_path:
                    return g
        return None

    # ------------------------------------------------------------------ Ablauf
    def feed_block(self, data: bytes):
        for f in self.frames.frames(data):
            self.time = f["time"]
            ex = self.frames.guid_exports
            for raw in ex[self._exports_done:]:
                try:
                    parse_guid_export(BitReader(raw), self.cache)
                except Exception:
                    self.errors += 1
            self._exports_done = len(ex)
            for p in f["packets"]:
                try:
                    for b in read_bunches(p):
                        self._bunch(b)
                except Exception:
                    self.errors += 1

    def finish(self):
        for act in self.channels.values():
            act["closed"] = None
        self.channels.clear()

    def _bunch(self, b):
        ch = b["ch"]
        if b["partial"]:
            if b["p_final"]:                     # zweites Partial-Bit = Anfang
                self.partial[ch] = [b, [b["data"].take(b["data"].left)]]
                if not b["x"]:
                    return
            elif ch in self.partial:
                self.partial[ch][1].append(b["data"].take(b["data"].left))
                if not b["x"]:                   # Zusatzbit = Ende
                    return
            else:
                return
            first, parts = self.partial.pop(ch)
            merged = dict(first)
            merged["data"] = join_bits(parts)
            merged["close"] = b["close"]
            self._process(merged)
        else:
            self._process(b)

    def _process(self, b):
        ch = b["ch"]
        d = b["data"]
        if b["open"] and b["name"] == "#102":
            self._open_actor(ch, d)
        elif ch in self.channels and not d.at_end:
            act = self.channels[ch]
            if act.get("track"):
                self._read_blocks(act, d)
        if b["close"] and ch in self.channels:
            act = self.channels.pop(ch)
            act["closed"] = self.time

    def _open_actor(self, ch, d):
        try:
            guid = d.packed()
            arch = level = None
            spawn = {}
            if is_dynamic(guid):
                arch = d.packed()
                level = d.packed()
                spawn = read_spawn_info(d)
        except Exception:
            self.errors += 1
            return
        arch_path = self.path(arch) if arch else self.path(guid)
        name = arch_path.rsplit(".", 1)[-1].replace("Default__", "")
        act = {"ch": ch, "guid": guid, "archetype": name, "path": arch_path, "t": self.time,
               "loc": spawn.get("loc"), "rot": spawn.get("rot"), "closed": None, "props": {}}
        self.channels[ch] = act
        if self.want_archetype(name):
            act["track"] = True
            act["group"] = self.group_for(arch_path)
            self.actors.append(act)
            self._read_blocks(act, d)

    def _read_blocks(self, act, d):
        try:
            while not d.at_end:
                has_rep = d.bit()
                is_actor = d.bit()
                if not is_actor:
                    return                     # Unterobjekte brauchen wir nicht
                nbits = d.packed()
                payload = d.sub(nbits)
                if has_rep:
                    props = read_properties(payload, act["group"], self.want_props)
                    for k, v in props.items():
                        act["props"].setdefault(k, v)
        except Exception:
            self.errors += 1
