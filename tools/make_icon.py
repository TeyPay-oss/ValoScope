"""Erzeugt das ValoScope-Logo: SVG-Dateien, .ico (Windows-Exe) und .png (Fenster/Favicon).

Motiv: gelbes Zielfernrohr – vier abgeschrägte Ecken, Ring in vier Bögen, Fadenkreuz mit Spitzen zur Mitte,
gestrichelter türkiser Innenring und Mittelpunkt. Kleine Größen (16/24/32 px) nutzen eine vereinfachte Form
mit dickeren Linien und ohne Ringe, damit sie in der Taskleiste scharf bleiben. Die App-Kachel ist eine
dunkle, abgerundete Fläche, damit das Zeichen auch auf heller Taskleiste sichtbar ist.

    pip install cairosvg pillow
    python tools/make_icon.py
"""
import io
import math
import os
import struct
import sys

import cairosvg
from PIL import Image

YELLOW = "#F5D34A"
TEAL = "#45D6C4"


def _arc(r, a0, a1):
    p = lambda a: (50 + r * math.cos(math.radians(a)), 50 + r * math.sin(math.radians(a)))  # noqa: E731
    (x0, y0), (x1, y1) = p(a0), p(a1)
    return f"M{x0:.2f} {y0:.2f} A{r} {r} 0 0 1 {x1:.2f} {y1:.2f}"


def _brackets(w, col, a=9.5, b=35, c=17, cls=""):
    out = []
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        pts = [(50 + sx * (x - 50), 50 + sy * (y - 50)) for x, y in ((b, a), (c, a), (a, c), (a, b))]
        out.append(f'<polyline{cls} points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
                   + f'" fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="miter"/>')
    return "".join(out)


def _spikes(w, col, outer, inner, tip, cls=""):
    """Vier Balken des Fadenkreuzes; Spitze zeigt zur Mitte."""
    h = w / 2
    out = []
    for ang in (0, 90, 180, 270):
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        poly = [(outer, -h), (inner, -h), (inner - tip, 0), (inner, h), (outer, h)]
        pts = [(50 - d * ca + y * sa, 50 - d * sa + y * ca) for d, y in poly]
        out.append(f'<polygon{cls} points="' + " ".join(f"{x:.2f},{y:.2f}" for x, y in pts) + f'" fill="{col}"/>')
    return "".join(out)


def mark(yellow=YELLOW, teal=TEAL, classes=False):
    """Bildzeichen im Raster 0..100 (ohne <svg>-Hülle). classes=True setzt CSS-Klassen für die Startanimation."""
    c = (lambda n: f' class="{n}"') if classes else (lambda n: "")
    ring = "".join(f'<path{c("lg-ring")} d="{_arc(30.5, a + 10, a + 80)}" fill="none" stroke="{yellow}" stroke-width="5"/>'
                   for a in (0, 90, 180, 270))
    inner = "".join(f'<path d="{_arc(22, a + 20, a + 70)}" fill="none" stroke="{teal}" stroke-width="2.4"/>'
                    for a in (0, 90, 180, 270))
    inner = f'<g{c("lg-inner")}>{inner}</g>'
    return (_brackets(5, yellow, cls=c("lg-corner")) + ring + inner + _spikes(5, yellow, 46, 20, 3.2, cls=c("lg-spike"))
            + f'<circle{c("lg-dot")} cx="50" cy="50" r="6" fill="{yellow}"/>')


def mark_small(yellow=YELLOW):
    return (_brackets(9, yellow, a=8.5, b=33, c=18) + _spikes(9, yellow, 47, 25, 0.01)
            + f'<circle cx="50" cy="50" r="9.5" fill="{yellow}"/>')


def svg(inner, size=None):
    wh = f' width="{size}" height="{size}"' if size else ""
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"{wh}>{inner}</svg>'


def tile(size):
    """App-Kachel: dunkle abgerundete Fläche, oben eine feine gelbe Kante, darauf das Zeichen."""
    small = size <= 32
    r = 22 if not small else 18
    inset = 13 if not small else 7
    k = (100 - 2 * inset) / 100
    sym = mark_small() if small else mark()
    edge = "" if small else (f'<path d="M{r} 0.9 H{100 - r}" stroke="{YELLOW}" stroke-opacity=".55" '
                             f'stroke-width="1.8" stroke-linecap="round"/>')
    return svg(
        '<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#26304A"/><stop offset="1" stop-color="#121826"/></linearGradient></defs>'
        f'<rect x="0" y="0" width="100" height="100" rx="{r}" fill="url(#g)"/>'
        f'<rect x=".6" y=".6" width="98.8" height="98.8" rx="{r}" fill="none" stroke="#ffffff" stroke-opacity=".08" stroke-width="1.2"/>'
        + edge + f'<g transform="translate({inset} {inset}) scale({k})">{sym}</g>')


def png(svg_text, size):
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg_text.encode(), output_width=size, output_height=size)))


def _bmp_entry(im: Image.Image) -> bytes:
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


def main(out_dir: str, web_dir: str) -> None:
    os.makedirs(out_dir, exist_ok=True)
    sizes = [16, 24, 32, 48, 64, 128, 256]
    imgs = {sz: png(tile(sz), sz) for sz in sizes}
    write_ico(os.path.join(out_dir, "valoscope.ico"), [imgs[sz] for sz in sizes])
    png(tile(512), 512).save(os.path.join(out_dir, "valoscope.png"))
    # Vektor-Dateien: Zeichen farbig, einfarbig gelb/weiß, Kachel
    files = {"logo.svg": svg(mark()), "logo-yellow.svg": svg(mark(YELLOW, YELLOW)),
             "logo-white.svg": svg(mark("#FFFFFF", "#FFFFFF")), "logo-small.svg": svg(mark_small()),
             "app-icon.svg": tile(512)}
    for name, text in files.items():
        with open(os.path.join(out_dir, name), "w", encoding="utf8") as f:
            f.write(text)
    # Für die Oberfläche: Favicon und Zeichen ohne Kachel (Teilen-Bild)
    imgs[64].save(os.path.join(web_dir, "favicon.png"))
    imgs[64].save(os.path.join(out_dir, "favicon.png"))
    png(svg(mark()), 256).save(os.path.join(web_dir, "logo.png"))
    # Vorschau aller Größen nebeneinander
    prev = Image.new("RGBA", (sum(sizes) + 20 * len(sizes) + 20, 300), (18, 24, 38, 255))
    x = 20
    for sz in sizes:
        prev.paste(imgs[sz], (x, 150 - sz // 2), imgs[sz])
        x += sz + 20
    prev.save(os.path.join(out_dir, "icon-preview.png"))
    print("geschrieben:", out_dir, web_dir)


if __name__ == "__main__":
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(root, "assets"), os.path.join(root, "web"))
