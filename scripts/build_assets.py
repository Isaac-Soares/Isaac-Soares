"""Generates the SVGs used in the profile README (assets/).

Everything is plain SVG + CSS: no external services, fonts or scripts.
Usage: python scripts/build_assets.py
       python scripts/build_assets.py --avatar render.png   (rebuilds the pixel avatar, needs Pillow)
"""
import base64
import json
import sys
import textwrap
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
AVATAR = Path(__file__).with_name("avatar.json")
PHOTOS = Path(__file__).with_name("photos")

# Pictures that take turns in the terminal: file and the caption under it
FRAMES = [("3d", "isaac.glb"), ("pixel", "isaac_pixel.png"), ("real", "isaac.jpg")]

GREEN, INK, DIM, BG, BAR = "#4af626", "#e6f2e2", "#8fa396", "#080d0a", "#101a13"
MONO = "ui-monospace, SFMono-Regular, 'Cascadia Mono', Menlo, Consolas, 'DejaVu Sans Mono', monospace"

# 5x7 pixel letters, one string per row
LETTERS = {
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "C": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    " ": ("00000",) * 7,
}

FACTS = [
    ("role", "Full Stack Developer (in training)"),
    ("education", "Computer Science @ CEUB"),
    ("location", "Brasília, Brazil"),
    ("backend", "Python · Django · Flask · FastAPI"),
    ("frontend", "JavaScript · Three.js · GSAP"),
    ("database", "PostgreSQL · MongoDB"),
    ("speaks", "Portuguese · English · Spanish"),
    ("status", "● open to opportunities"),
]

PROJECTS = [
    ("looplab", "LoopLab", "Web app", "#36e3ff",
     "Python practice in the browser: 8 tracks, 41 exercises and automatic tests that run your code.",
     ["JavaScript", "Pyodide", "Python"]),
    ("instituto-vitta", "Instituto Vitta", "Full stack", "#4af626",
     "Medical appointment booking where the database itself blocks double bookings.",
     ["Django", "PostgreSQL", "AJAX"]),
    ("stylesync", "StyleSync API", "Back-end", "#00adb5",
     "Product and stock API with JWT auth, CSV import and tests, on the Application Factory pattern.",
     ["Flask", "MongoDB", "JWT", "Pytest"]),
    ("fittrack", "FitTrack", "Full stack · team of 3", "#ff7a59",
     "Workout and progress tracker with its own REST API for personal trainers.",
     ["Django", "DRF", "PostgreSQL"]),
    ("school-api", "School Management API", "Back-end", "#f89820",
     "Student records with one-to-one relations, eager loading and validated schemas.",
     ["FastAPI", "PostgreSQL", "SQLAlchemy"]),
    ("sabor-express", "Sabor Express", "Data + API", "#e63946",
     "ETL pipeline that splits restaurant data into JSON files and serves it through a filterable API.",
     ["Python", "FastAPI", "Requests"]),
]


def runs(rows, x0, y0, cell, color):
    """Merges horizontal neighbours of the same color into a single rect."""
    out = []
    for y, row in enumerate(rows):
        x = 0
        while x < len(row):
            c, end = row[x], x + 1
            while end < len(row) and row[end] == c:
                end += 1
            if color(c):
                out.append(f'<rect x="{x0 + x * cell:g}" y="{y0 + y * cell:g}" width="{(end - x) * cell + 0.3:g}" height="{cell + 0.3:g}" fill="{color(c)}"/>')
            x = end
    return "".join(out)


def pixel_text(text, x, y, cell):
    rows = ["0".join(LETTERS[ch][r] for ch in text) for r in range(7)]
    return runs(rows, x, y, cell, lambda c: GREEN if c == "1" else None)


def slideshow(x, y, size, hold=4.3, wipe=0.7, delay=4):
    """Pictures wiped in from top to bottom by a green scan line. Returns (css, svg)."""
    n, total = len(FRAMES), len(FRAMES) * (hold + wipe)
    pct = lambda s: f"{s / total * 100:.2f}%"
    start = [i * (hold + wipe) + hold for i in range(n)]  # when each wipe begins
    timing = f"{total:g}s linear {delay}s infinite both"
    hidden, shown, gone = "inset(0 0 100% 0)", "inset(0 0 0 0)", "inset(100% 0 0 0)"
    css, svg = [], []
    for i, (name, caption) in enumerate(FRAMES):
        data = base64.b64encode((PHOTOS / f"{name}.jpg").read_bytes()).decode()
        svg.append(f'<image class="f{i}" x="{x}" y="{y}" width="{size}" height="{size}" href="data:image/jpeg;base64,{data}"/>')
        a = start[i - 1] + wipe / 2 if i else 0
        b = start[i] + wipe / 2
        first = f"{pct(b)} {{ opacity: 0; }} {pct(start[-1] + wipe / 2)} {{ opacity: 1; }}" if i == 0 else f"{pct(a)} {{ opacity: 1; }} {pct(b)} {{ opacity: 0; }}"
        css.append(f".c{i} {{ animation: c{i} {total:g}s steps(1) {delay}s infinite both; }} @keyframes c{i} {{ 0% {{ opacity: {int(i == 0)}; }} {first} }}")
        if i:
            css.append(f".f{i} {{ animation: f{i} {timing}; }} @keyframes f{i} {{ 0%, {pct(start[i - 1])} {{ clip-path: {hidden}; }} "
                       f"{pct(start[i - 1] + wipe)}, {pct(start[-1])} {{ clip-path: {shown}; }} 100% {{ clip-path: {gone}; }} }}")
    scan = "".join(f"{pct(s)} {{ opacity: 0; transform: translateY(0); }} {pct(s + .01)} {{ opacity: 1; transform: translateY(0); }} "
                   f"{pct(s + wipe - .01)} {{ opacity: 1; transform: translateY({size}px); }} {pct(s + wipe)} {{ opacity: 0; transform: translateY({size}px); }} " for s in start)
    css.append(f".scan {{ animation: scan {timing}; }} @keyframes scan {{ 0% {{ opacity: 0; }} {scan} }}")
    still = ", ".join([".scan"] + [f".{k}{i}" for i in range(1, n) for k in "fc"])
    css.append(f"@media (prefers-reduced-motion: reduce) {{ .c0 {{ animation: none; }} {still} {{ animation: none; opacity: 0; }} }}")
    svg.append(f'<rect class="scan" x="{x}" y="{y - 2}" width="{size}" height="4" fill="#b9ff9f" opacity="0"/>')
    return "\n".join(css), "".join(svg)


def terminal():
    W, H = 840, 452
    avatar = json.loads(AVATAR.read_text())
    size = len(avatar["rows"])
    cell = 252 / size
    slides_css, slides = slideshow(28, 76, 252)
    captions = "".join(f'<text class="c{i}" x="28" y="354" fill="{DIM}"><tspan fill="{GREEN}">❯</tspan> {c}</text>' for i, (_, c) in enumerate(FRAMES))
    face = runs(avatar["rows"], 28, 76, cell, lambda c: avatar["palette"].get(c))
    x = 310
    step = lambda i: f'class="in" style="animation-delay:{i:.2f}s"'
    lines = []
    for i, (key, value) in enumerate(FACTS):
        y = 186 + i * 25
        fill = GREEN if key == "status" else INK
        lines.append(f'<g {step(1.5 + i * 0.13)}><text x="{x}" y="{y}" fill="{GREEN}">{key}</text><text x="{x + 104}" y="{y}" fill="{fill}">{escape(value)}</text></g>')
    swatches = "".join(f'<rect x="{x + i * 30}" y="384" width="30" height="14" fill="{c}"/>'
                       for i, c in enumerate(["#1d6b12", GREEN, "#7b4dff", "#36e3ff", "#f89820", "#e63946", INK]))
    label = "Isaac Soares. " + ". ".join(f"{k}: {v}" for k, v in FACTS)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{escape(label)}">
<style>
text {{ font: 15.5px {MONO}; }}
.in {{ animation: in .01s linear both; }}
.cursor {{ animation: in .01s linear 2.8s both, blink 1.1s steps(1) 2.8s infinite; }}
@keyframes in {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
@keyframes blink {{ 50% {{ opacity: 0; }} }}
@media (prefers-reduced-motion: reduce) {{ .in, .cursor {{ animation: none; }} }}
{slides_css}
</style>
<defs>
<linearGradient id="room" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6a45ff"/><stop offset=".5" stop-color="#33257d"/><stop offset="1" stop-color="#15122e"/></linearGradient>
<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="1.4" fill="#000" opacity=".2"/></pattern>
<clipPath id="win"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="12"/></clipPath>
<clipPath id="photo"><rect x="28" y="76" width="252" height="252" rx="8"/></clipPath>
</defs>
<g clip-path="url(#win)">
<rect width="{W}" height="{H}" fill="{BG}"/>
<rect width="{W}" height="36" fill="{BAR}"/>
<circle cx="22" cy="18" r="6" fill="#ff5f57"/><circle cx="42" cy="18" r="6" fill="#febc2e"/><circle cx="62" cy="18" r="6" fill="#28c840"/>
<text x="{W / 2}" y="23" fill="{DIM}" text-anchor="middle">isaac@isaacos: ~</text>
<text x="28" y="62" fill="{DIM}"><tspan fill="{GREEN}">isaac@isaacos</tspan>:~$ <tspan fill="{INK}">neofetch</tspan></text>
<g {step(0.5)}><g clip-path="url(#photo)"><rect x="28" y="76" width="252" height="252" fill="url(#room)"/>{face}{slides}<rect x="28" y="76" width="252" height="252" fill="url(#scan)"/></g>
<rect x="28" y="76" width="252" height="252" rx="8" fill="none" stroke="{GREEN}" stroke-opacity=".45"/>{captions}</g>
<g {step(0.9)}>{pixel_text("ISAAC SOARES", x, 86, 7)}</g>
<rect {step(1.2)} x="{x}" y="152" width="497" height="1" fill="{GREEN}" opacity=".35"/>
{"".join(lines)}
<g {step(2.6)}>{swatches}</g>
<g {step(2.7)}><text x="28" y="430" fill="{DIM}"><tspan fill="{GREEN}">isaac@isaacos</tspan>:~$</text></g>
<rect class="cursor" x="182" y="416" width="9" height="17" fill="{GREEN}"/>
</g>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="12" fill="none" stroke="{GREEN}" stroke-opacity=".4"/>
</svg>
'''


def card(title, kind, accent, text, stack):
    W, H = 400, 186
    body = "".join(f'<text x="20" y="{84 + i * 20}" fill="{DIM}">{escape(l)}</text>' for i, l in enumerate(textwrap.wrap(text, 44)))
    chips, x = [], 20
    for s in stack:
        w = len(s) * 7.3 + 18
        chips.append(f'<rect x="{x:g}" y="146" width="{w:g}" height="22" rx="4" fill="{accent}" fill-opacity=".13" stroke="{accent}" stroke-opacity=".5"/>'
                     f'<text x="{x + w / 2:g}" y="161" text-anchor="middle" fill="{INK}" class="s">{escape(s)}</text>')
        x += w + 8
    assert x < W - 10, title
    assert body.count("<text") <= 3, title
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{escape(f"{title}, {kind}. {text} Stack: {', '.join(stack)}")}">
<style>text {{ font: 13.5px {MONO}; }} .t {{ font-size: 18px; font-weight: 700; }} .s {{ font-size: 12px; }}</style>
<clipPath id="c"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="10"/></clipPath>
<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="{BG}"/><rect width="{W}" height="4" fill="{accent}"/></g>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="10" fill="none" stroke="{accent}" stroke-opacity=".45"/>
<text x="20" y="36" class="t" fill="{INK}">{escape(title)}</text>
<text x="20" y="57" class="s" fill="{accent}">{escape(kind)}</text>
{body}{"".join(chips)}
</svg>
'''


def build_avatar(path, size=64, colors=24):
    """Turns a render with a flat background into rows of palette letters ('.' = transparent)."""
    import colorsys
    from PIL import Image, ImageDraw, ImageFilter
    im = Image.open(path).convert("RGB")
    key, (w, h) = (255, 0, 255), im.size
    for p in [(0, 0), (w - 1, 0), (0, h // 2), (w - 1, h // 2), (2, h - 1), (w - 3, h - 1)]:
        ImageDraw.floodfill(im, p, key, thresh=34)
    box = (int(w * .11), int(h * .1), int(w * .87), int(h * .86))
    im = im.crop(box)
    px = im.load()
    empty = Image.new("L", im.size)
    solid = Image.new("RGB", im.size)
    e, s = empty.load(), solid.load()
    for y in range(im.height):
        for x in range(im.width):
            e[x, y] = 255 if px[x, y] == key else 0
            s[x, y] = (24, 24, 28) if px[x, y] == key else px[x, y]
    empty = empty.resize((size, size), Image.BOX)
    # MinFilter thickens dark details, so the glasses survive the downscale
    small = solid.filter(ImageFilter.MinFilter(5)).resize((size, size), Image.BOX)
    sp = small.load()
    for y in range(size):
        for x in range(size):
            hue, sat, val = colorsys.rgb_to_hsv(*(c / 255 for c in sp[x, y]))
            skin = sat > .3 and val > .3
            sat, val = (min(1, sat * 1.15), min(1, val * 1.18)) if skin else (sat * .4, val * (.62 if val < .42 else 1))
            sp[x, y] = tuple(round(c * 255) for c in colorsys.hsv_to_rgb(hue, sat, val))
    q = small.quantize(colors, method=Image.Quantize.MAXCOVERAGE, dither=Image.Dither.NONE)
    pal, names = q.getpalette(), "abcdefghijklmnopqrstuvwxyz"
    rows = ["".join("." if empty.getpixel((x, y)) > 128 else names[q.getpixel((x, y))] for x in range(size)) for y in range(size)]
    palette = {names[i]: "#%02x%02x%02x" % tuple(pal[i * 3:i * 3 + 3]) for i in range(colors) if any(names[i] in r for r in rows)}
    AVATAR.write_text(json.dumps({"palette": palette, "rows": rows}, indent=1))


if __name__ == "__main__":
    if "--avatar" in sys.argv:
        build_avatar(sys.argv[sys.argv.index("--avatar") + 1])
    ASSETS.mkdir(exist_ok=True)
    files = {"terminal": terminal()} | {f"project-{slug}": card(*rest) for slug, *rest in PROJECTS}
    for name, svg in files.items():
        (ASSETS / f"{name}.svg").write_text(svg, encoding="utf-8", newline="\n")
        print(f"assets/{name}.svg", len(svg) // 1024, "KB")
