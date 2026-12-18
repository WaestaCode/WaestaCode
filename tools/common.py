"""Shared palette, fonts and helpers for the profile SVGs."""

import base64
import hashlib
import random
import re
import urllib.parse
import urllib.request
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
CACHE = TOOLS / "fonts"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"

RED = "#ff2b3d"
RED_HOT = "#ff6a5c"
RED_DEEP = "#7a0010"
EMBER = "#ffb199"
INK = "#08080a"
PANEL = "#0d0d10"
TEXT = "#f4f1f2"
DIM = "#9b9398"

DISPLAY = "font-family:'WExo','Segoe UI',Helvetica,Arial,sans-serif;font-weight:800;"
DISPLAY6 = "font-family:'WExo6','Segoe UI',Helvetica,Arial,sans-serif;font-weight:600;"
MONO = "font-family:'WMono',Consolas,'SFMono-Regular',Menlo,monospace;font-weight:500;"


def font_face(family: str, weight: int, text: str, css_name: str) -> str:
    """Google Fonts subset (only the glyphs in `text`), embedded as base64. Exo and JetBrains Mono are SIL OFL."""
    chars = "".join(sorted(set(text + " ")))
    key = hashlib.sha1(f"{family}{weight}{chars}".encode()).hexdigest()[:12]
    path = CACHE / f"{css_name}-{weight}-{key}.woff2"
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        q = urllib.parse.urlencode({"family": f"{family}:wght@{weight}", "text": chars})
        req = urllib.request.Request(f"https://fonts.googleapis.com/css2?{q}", headers={"User-Agent": UA})
        css = urllib.request.urlopen(req, timeout=30).read().decode()
        url = re.search(r"url\((https://[^)]+)\)", css).group(1)
        path.write_bytes(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30).read())
    data = base64.b64encode(path.read_bytes()).decode()
    return f"@font-face{{font-family:'{css_name}';font-weight:{weight};src:url(data:font/woff2;base64,{data}) format('woff2');}}"


def fonts(display: str = "", display600: str = "", mono: str = "") -> str:
    out = []
    if display:
        out.append(font_face("Exo", 800, display, "WExo"))
    if display600:
        out.append(font_face("Exo", 600, display600, "WExo6"))
    if mono:
        out.append(font_face("JetBrains Mono", 500, mono, "WMono"))
    return "".join(out)


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def stars(rng: random.Random, n: int, w: int, h: int, avoid=None) -> str:
    out = []
    for _ in range(n):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        if avoid and avoid(x, y):
            continue
        r = rng.choice([0.5, 0.7, 0.9, 1.2, 1.5])
        d = rng.uniform(2.5, 6.5)
        delay = rng.uniform(0, 6)
        tint = rng.choice(["#ffffff", "#ffd9d4", "#ffb3aa", "#ffffff"])
        out.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{tint}" class="tw" '
            f'style="animation-duration:{d:.2f}s;animation-delay:-{delay:.2f}s"/>'
        )
    return "".join(out)


STAR_CSS = ".tw{animation:tw ease-in-out infinite}@keyframes tw{0%,100%{opacity:.15}50%{opacity:1}}"


def frame(w: int, h: int, r: int = 18, opacity: float = 0.28) -> str:
    return f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="{r - 0.5}" fill="none" stroke="{RED}" stroke-opacity="{opacity}"/>'


def write(path: Path, svg: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    svg = re.sub(r">\s+<", "><", svg.strip())
    path.write_text(svg, encoding="utf-8")
    print(f"{path.name:24} {len(svg.encode()) / 1024:6.1f} KB")


def odometer(value: int, x: float, y: float, size: float, uid: str, delay: float, anchor_end: bool = False) -> tuple[str, str]:
    """Digits that roll into place like a mechanical counter. Returns (markup, css)."""
    s = f"{value:,}".replace(",", ".")
    cw = size * 0.62
    lh = size * 1.2
    total_w = len(s) * cw
    x0 = x - total_w if anchor_end else x
    parts = [f'<clipPath id="oc{uid}"><rect x="{x0 - 2:.1f}" y="{y - size:.1f}" width="{total_w + 4:.1f}" height="{lh:.1f}"/></clipPath><g clip-path="url(#oc{uid})">']
    css = []
    for i, ch in enumerate(s):
        cx = x0 + i * cw
        if not ch.isdigit():
            parts.append(f'<text x="{cx:.1f}" y="{y:.1f}" class="od">{ch}</text>')
            continue
        d = int(ch)
        spins = 10 + d  # roll through a full turn before settling
        col = "".join(f'<text x="{cx:.1f}" y="{y + k * lh:.1f}" class="od">{k % 10}</text>' for k in range(spins + 1))
        name = f"r{uid}_{i}"
        css.append(
            f".{name}{{animation:{name} {1.6 + i * 0.12:.2f}s cubic-bezier(.2,.8,.2,1) {delay + i * 0.06:.2f}s both}}"
            f"@keyframes {name}{{from{{transform:translateY(0)}}to{{transform:translateY({-spins * lh:.1f}px)}}}}"
        )
        parts.append(f'<g class="{name}">{col}</g>')
    parts.append("</g>")
    return "".join(parts), "".join(css)


def compact(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M".replace(".0M", "M")
    if n >= 1_000:
        return f"{n / 1_000:.1f}K".replace(".0K", "K")
    return str(n)


# ----------------------------------------------------------------------------- ASCII terminal grid
FS, CW, LH, PAD = 11, 6.6, 13, 20  # JetBrains Mono advance is 0.6em
COLS = 145
ASCII = "".join(chr(c) for c in range(32, 127))


def gx(col: float) -> float:
    return PAD + col * CW


def gy(row: float) -> float:
    """Baseline of a grid row."""
    return PAD + row * LH + 9.6


def t(col: float, row: float, s: str, cls: str = "", extra: str = "") -> str:
    c = f' class="{cls}"' if cls else ""
    return f'<text x="{gx(col):.1f}" y="{gy(row):.1f}"{c}{extra}>{esc(s)}</text>'


def typed(col: float, row: float, s: str, cls: str, begin: float, cps: float = 28, repeat: str = "") -> str:
    """Text that appears one character at a time (discrete clip)."""
    uid = f"ty{abs(hash((col, row, s))) % 10**8}"
    n = len(s)
    dur = n / cps
    vals = ";".join(f"{k * CW:.1f}" for k in range(n + 1))
    times = ";".join(f"{k / (n + 1):.4f}" for k in range(n + 1))
    return (
        f'<clipPath id="{uid}"><rect x="{gx(col):.1f}" y="{gy(row) - LH:.1f}" width="0" height="{LH + 4}">'
        f'<animate attributeName="width" values="{vals}" keyTimes="{times}" calcMode="discrete" dur="{dur:.2f}s" begin="{begin:.2f}s" fill="freeze"/></rect></clipPath>'
        + t(col, row, s, cls, f' clip-path="url(#{uid})"')
    )


def term(cols: int, rows: int, title: str, body: str, css: str, label: str, right: str = "") -> str:
    """A terminal window drawn entirely with ASCII on a fixed character grid."""
    W = 1000
    H = round(PAD * 2 + rows * LH)
    top = f"+--[ {title} ]" + "-" * (cols - len(title) - 7 - (len(right) + 4 if right else 0))
    top += (f"[ {right} ]--+" if right else "-+")
    border = [t(0, 0, top, "b"), t(0, rows - 1, "+" + "-" * (cols - 2) + "+", "b")]
    side = "".join(f'<tspan x="{gx(0):.1f}" y="{gy(r):.1f}">|</tspan>' for r in range(1, rows - 1))
    side2 = "".join(f'<tspan x="{gx(cols - 1):.1f}" y="{gy(r):.1f}">|</tspan>' for r in range(1, rows - 1))
    border.append(f'<text class="b">{side}</text><text class="b">{side2}</text>')
    base_css = (
        font_face("JetBrains Mono", 500, ASCII, "WMono")
        + f"text{{{MONO}font-size:{FS}px;white-space:pre;fill:{TEXT}}}"
        + f".b{{fill:{RED};fill-opacity:.55}}.d{{fill:{DIM}}}.r{{fill:{RED}}}.w{{fill:#fff}}.e{{fill:{EMBER}}}.k{{fill:#5b5157}}"
        + ".cur{animation:cur 1s steps(1) infinite}@keyframes cur{50%{opacity:0}}"
    )
    return f"""
<svg xmlns="http://www.w3.org/2000/svg" xml:space="preserve" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(label)}">
<defs><style>{base_css}{css}</style>
<clipPath id="win"><rect width="{W}" height="{H}" rx="10"/></clipPath>
<pattern id="scanl" width="4" height="3" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#fff" fill-opacity=".028"/></pattern>
<radialGradient id="vig" cx="50%" cy="50%" r="75%"><stop offset=".6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".55"/></radialGradient>
</defs>
<g clip-path="url(#win)"><rect width="{W}" height="{H}" fill="#09090b"/>
{body}
{''.join(border)}
<rect width="{W}" height="{H}" fill="url(#scanl)"/><rect width="{W}" height="{H}" fill="url(#vig)"/></g>
</svg>"""
ASSETS_DIR = TOOLS.parent / "assets"
