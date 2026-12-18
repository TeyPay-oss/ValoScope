"""Erzeugt das ValoScope-Logo als .ico (Windows-Exe) und .png (Fenster/Favicon).

Motiv: gelbes Fadenkreuz auf Schieferblau, abgeschrägte Ecken wie die App-Panels.
Kleine Größen (16/24/32 px) werden vereinfacht und mit dickeren Linien gezeichnet,
damit sie in der Taskleiste scharf bleiben.

    pip install cairocffi pillow
    python tools/make_icon.py
"""
import io
import math
import os
import struct
import sys

import cairocffi as cairo
from PIL import Image

SLATE_TOP = (0x24 / 255, 0x30 / 255, 0x4d / 255)
SLATE_BOTTOM = (0x14 / 255, 0x1a / 255, 0x2a / 255)
SIGNAL = (0xf5 / 255, 0xd3 / 255, 0x4a / 255)
ENEMY = (0xff / 255, 0x5d / 255, 0x73 / 255)


def render(size: int) -> Image.Image:
    s = size
    small = size <= 32
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, s, s)
    c = cairo.Context(surf)
    c.set_antialias(cairo.ANTIALIAS_BEST)

    # Grundform mit abgeschrägten Ecken (oben rechts, unten links)
    cut = s * (0.16 if not small else 0.2)
    pad = 0 if small else s * 0.02
    c.move_to(pad, pad)
    c.line_to(s - pad - cut, pad)
    c.line_to(s - pad, pad + cut)
    c.line_to(s - pad, s - pad)
    c.line_to(pad + cut, s - pad)
    c.line_to(pad, s - pad - cut)
    c.close_path()
    g = cairo.LinearGradient(0, 0, 0, s)
    g.add_color_stop_rgb(0, *SLATE_TOP)
    g.add_color_stop_rgb(1, *SLATE_BOTTOM)
    c.set_source(g)
    c.fill_preserve()
    if not small:  # feine gelbe Kante oben
        c.save()
        c.clip()
        c.set_source_rgba(*SIGNAL, 0.9)
        c.rectangle(0, 0, s, s * 0.035)
        c.fill()
        c.restore()
    c.new_path()

    cx = cy = s / 2
    lw = max(1.6, s * (0.085 if small else 0.068 if size <= 64 else 0.055))
    r = s * (0.27 if small else 0.25)
    c.set_source_rgb(*SIGNAL)
    c.set_line_width(lw)
    c.set_line_cap(cairo.LINE_CAP_BUTT)

    # Ring (oben rechts mit Lücke, wirkt wie Zielfernrohr-Skala)
    if small:
        c.arc(cx, cy, r, 0, 2 * math.pi)
        c.stroke()
    else:
        gap = math.radians(17)  # Lücken dort, wo die Striche durchlaufen
        for start in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
            c.arc(cx, cy, r, start + gap, start + math.pi / 2 - gap)
            c.stroke()

    # Fadenkreuz-Striche von außen nach innen
    outer = s * (0.43 if small else 0.40)
    inner = r + lw * (0.2 if small else -0.2)
    inner_end = s * (0.12 if small else 0.15)
    for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        c.move_to(cx + dx * outer, cy + dy * outer)
        c.line_to(cx + dx * (inner_end if not small else inner), cy + dy * (inner_end if not small else inner))
        c.stroke()

    # Zielpunkt in Gegner-Rot
    c.set_source_rgb(*ENEMY)
    c.arc(cx, cy, max(1.2, s * (0.075 if small else 0.045)), 0, 2 * math.pi)
    c.fill()

    buf = io.BytesIO()
    surf.write_to_png(buf)
    return Image.open(io.BytesIO(buf.getvalue())).convert("RGBA")


def _bmp_entry(im: Image.Image) -> bytes:
    """32-Bit-BMP (BGRA + AND-Maske) – das klassische Format, das auch .NET/WinForms lädt."""
    w, h = im.size
    px = im.convert("RGBA").transpose(Image.FLIP_TOP_BOTTOM).tobytes("raw", "BGRA")
    header = struct.pack("<IiiHHIIiiII", 40, w, h * 2, 1, 32, 0, len(px), 0, 0, 0, 0)
    mask_row = ((w + 31) // 32) * 4
    return header + px + b"\x00" * (mask_row * h)


def write_ico(path: str, images: list) -> None:
    """ICO mit BMP-Einträgen bis 128 px und PNG nur für 256 px (Vista-Standard)."""
    entries = []
    for im in images:
        if im.size[0] >= 256:
            buf = io.BytesIO()
            im.save(buf, format="PNG")
            entries.append((im.size[0], buf.getvalue()))
        else:
            entries.append((im.size[0], _bmp_entry(im)))
    offset = 6 + 16 * len(entries)
    out = struct.pack("<HHH", 0, 1, len(entries))
    for size, data in entries:
        dim = 0 if size >= 256 else size
        out += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
    with open(path, "wb") as f:
        f.write(out + b"".join(d for _, d in entries))


def main(out_dir: str) -> None:
    os.makedirs(out_dir, exist_ok=True)
    sizes = [16, 24, 32, 48, 64, 128, 256]
    imgs = {sz: render(sz) for sz in sizes}
    write_ico(os.path.join(out_dir, "valoscope.ico"), [imgs[sz] for sz in sizes])
    render(512).save(os.path.join(out_dir, "valoscope.png"))
    imgs[64].save(os.path.join(out_dir, "favicon.png"))
    # Vorschau aller Größen nebeneinander
    prev = Image.new("RGBA", (sum(sizes) + 20 * len(sizes) + 20, 300), (18, 24, 38, 255))
    x = 20
    for sz in sizes:
        prev.paste(imgs[sz], (x, 150 - sz // 2), imgs[sz])
        x += sz + 20
    prev.save(os.path.join(out_dir, "icon-preview.png"))
    print("Icons geschrieben nach", out_dir)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "assets"))
