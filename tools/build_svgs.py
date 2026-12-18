"""Builds the animated red SVGs in assets/ for the WaestaCode profile README.

Run:  python tools/build_svgs.py
Fonts (Exo, JetBrains Mono; SIL OFL) are subset per SVG through the Google Fonts `text=` API
and embedded as base64 so every visitor sees the same type. Subsets are cached in tools/fonts/.
"""

import base64
import hashlib
import math
import random
import re
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
CACHE = Path(__file__).resolve().parent / "fonts"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"

RED = "#ff2b3d"
RED_HOT = "#ff6a5c"
RED_DEEP = "#7a0010"
EMBER = "#ffb199"
INK = "#08080a"
PANEL = "#0d0d10"
TEXT = "#f4f1f2"
DIM = "#9b9398"


# ----------------------------------------------------------------------------- fonts
def font_face(family: str, weight: int, text: str, css_name: str) -> str:
    chars = "".join(sorted(set(text + " ")))
    key = hashlib.sha1(f"{family}{weight}{chars}".encode()).hexdigest()[:12]
    path = CACHE / f"{css_name}-{weight}-{key}.woff2"
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        q = urllib.parse.urlencode({"family": f"{family}:wght@{weight}", "text": chars})
        req = urllib.request.Request(f"https://fonts.googleapis.com/css2?{q}", headers={"User-Agent": UA})
        css = urllib.request.urlopen(req).read().decode()
        url = re.search(r"url\((https://[^)]+)\)", css).group(1)
        path.write_bytes(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA})).read())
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


DISPLAY = "font-family:'WExo','Segoe UI',Helvetica,Arial,sans-serif;font-weight:800;"
DISPLAY6 = "font-family:'WExo6','Segoe UI',Helvetica,Arial,sans-serif;font-weight:600;"
MONO = "font-family:'WMono',Consolas,'SFMono-Regular',Menlo,monospace;font-weight:500;"


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def stars(rng: random.Random, n: int, w: int, h: int, avoid=None) -> str:
    out = []
    for i in range(n):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        if avoid and avoid(x, y):
            continue
        r = rng.choice([0.6, 0.8, 1.0, 1.3])
        d = rng.uniform(2.5, 6.0)
        delay = rng.uniform(0, 6)
        tint = rng.choice(["#ffffff", "#ffd9d4", "#ffb3aa"])
        out.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{tint}" class="tw" '
            f'style="animation-duration:{d:.2f}s;animation-delay:-{delay:.2f}s"/>'
        )
    return "".join(out)


def write(name: str, svg: str) -> None:
    ASSETS.mkdir(exist_ok=True)
    svg = re.sub(r">\s+<", "><", svg.strip())
    (ASSETS / name).write_text(svg, encoding="utf-8")
    print(f"{name:28} {len(svg.encode()) / 1024:6.1f} KB")


# ----------------------------------------------------------------------------- header
def header() -> None:
    W, H = 1000, 380
    rng = random.Random(7)
    roles = [
        "backend systems & developer tools",
        "taking binary formats apart",
        "C++ · Rust · TypeScript",
        "shipping one project a week",
    ]
    cx, cy = 742, 196
    st = stars(rng, 140, W, H, avoid=lambda x, y: (x - cx) ** 2 / 4 + (y - cy) ** 2 < 95**2)

    # Each role gets the same 16 s loop, offset by 4 s: typed in character by character, held, wiped.
    # SMIL (not CSS) drives the clip width so Safari animates it too.
    role_css = []
    role_txt = []
    cw = 12.62  # JetBrains Mono advance at 21px
    for i, r in enumerate(roles):
        chars = len(r)
        values, times = ["0"], ["0"]
        for k in range(1, chars + 1):
            values.append(f"{k * cw:.1f}")
            times.append(f"{k * 1.2 / chars / 16:.4f}")
        values += ["0", "0"]
        times += [f"{3.6 / 16:.4f}", "1"]
        role_txt.append(
            f'<clipPath id="c{i}"><rect x="64" y="236" width="0" height="34">'
            f'<animate attributeName="width" values="{";".join(values)}" keyTimes="{";".join(times)}" calcMode="discrete" '
            f'dur="16s" begin="{i * 4}s" repeatCount="indefinite"/></rect></clipPath>'
            f'<text x="64" y="262" class="role" clip-path="url(#c{i})">{esc(r)}</text>'
        )

    css = fonts(display="WAESTA", mono="".join(roles) + "> _waesta.xyzDiscordGitHub·") + f"""
.tw{{animation:tw ease-in-out infinite}}
@keyframes tw{{0%,100%{{opacity:.15}}50%{{opacity:1}}}}
.title{{{DISPLAY}font-size:104px;letter-spacing:14px}}
.role{{{MONO}font-size:21px;fill:{TEXT}}}
.prompt{{{MONO}font-size:21px;fill:{RED}}}
.meta{{{MONO}font-size:13px;fill:{DIM};letter-spacing:3px}}
.caret{{animation:blink 1s steps(1) infinite}}
@keyframes blink{{50%{{opacity:0}}}}

{''.join(role_css)}
.spin{{transform-origin:{cx}px {cy}px;animation:spin 9s linear infinite}}
.spin2{{transform-origin:{cx}px {cy}px;animation:spin 14s linear infinite reverse}}
@keyframes spin{{to{{transform:rotate(360deg)}}}}
.flow{{animation:flow 2.4s linear infinite}}
.flow2{{animation:flow 3.6s linear infinite}}
@keyframes flow{{to{{stroke-dashoffset:-200}}}}
.breathe{{transform-origin:{cx}px {cy}px;animation:breathe 4s ease-in-out infinite}}
@keyframes breathe{{0%,100%{{opacity:.75;transform:scale(1)}}50%{{opacity:1;transform:scale(1.04)}}}}
.scan{{animation:scan 7s cubic-bezier(.6,0,.4,1) infinite}}
@keyframes scan{{0%{{transform:translateX(-320px)}}100%{{transform:translateX({W + 320}px)}}}}
.rise{{animation:rise 1.4s cubic-bezier(.16,1,.3,1) both}}
@keyframes rise{{from{{opacity:0;transform:translateY(18px)}}to{{opacity:1;transform:none}}}}
"""
    disk = []
    # Accretion disk: back half (behind the horizon), then the hole, then the front half.
    for k, (rx, ry, sw, op, cls, dash) in enumerate(
        [
            (250, 44, 3, 0.35, "flow2", "4 22"),
            (215, 38, 6, 0.55, "flow", "30 14"),
            (180, 31, 9, 0.85, "flow", "60 10"),
            (148, 25, 7, 1.0, "flow2", "90 6"),
        ]
    ):
        disk.append((rx, ry, sw, op, cls, dash))

    def disk_half(front: bool) -> str:
        clip = "url(#front)" if front else "url(#back)"
        parts = [f'<g clip-path="{clip}" filter="url(#soft)">']
        for rx, ry, sw, op, cls, dash in disk:
            parts.append(
                f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="url(#diskg)" stroke-width="{sw}" '
                f'opacity="{op}" stroke-dasharray="{dash}" class="{cls}" transform="rotate(-8 {cx} {cy})"/>'
            )
        parts.append(
            f'<ellipse cx="{cx}" cy="{cy}" rx="200" ry="34" fill="none" stroke="{RED}" stroke-width="22" opacity=".22" '
            f'transform="rotate(-8 {cx} {cy})"/>'
        )
        parts.append("</g>")
        return "".join(parts)

    svg = f"""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Waesta: backend systems, developer tools and reverse engineering">
<defs>
<style>{css}</style>
<radialGradient id="bg" cx="74%" cy="50%" r="75%"><stop offset="0" stop-color="#2a0307"/><stop offset=".45" stop-color="#0d0204"/><stop offset="1" stop-color="{INK}"/></radialGradient>
<linearGradient id="diskg" x1="0" x2="1"><stop offset="0" stop-color="{RED_DEEP}"/><stop offset=".35" stop-color="{RED}"/><stop offset=".55" stop-color="{EMBER}"/><stop offset=".75" stop-color="{RED}"/><stop offset="1" stop-color="{RED_DEEP}"/></linearGradient>
<linearGradient id="tg" x1="0" x2="1"><stop offset="0" stop-color="#fff"/><stop offset=".42" stop-color="#ffd6d1"/><stop offset=".5" stop-color="{RED}"/><stop offset=".58" stop-color="#ffd6d1"/><stop offset="1" stop-color="#fff"/>
<animateTransform attributeName="gradientTransform" type="translate" values="-1 0;1 0" dur="5s" repeatCount="indefinite"/></linearGradient>
<radialGradient id="halo"><stop offset=".55" stop-color="{RED}" stop-opacity=".55"/><stop offset=".72" stop-color="{RED}" stop-opacity=".12"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></radialGradient>
<linearGradient id="scan" x1="0" x2="1"><stop offset="0" stop-color="{RED}" stop-opacity="0"/><stop offset=".5" stop-color="{RED}" stop-opacity=".9"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></linearGradient>
<filter id="soft" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="1.2"/></filter>
<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="7" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<filter id="tglow" x="-10%" y="-40%" width="120%" height="180%"><feGaussianBlur stdDeviation="10" result="b"/><feColorMatrix in="b" values="0 0 0 0 1  0 0 0 0 .17  0 0 0 0 .24  0 0 0 .7 0"/><feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<clipPath id="back"><rect x="0" y="0" width="{W}" height="{cy}"/></clipPath>
<clipPath id="front"><rect x="0" y="{cy}" width="{W}" height="{H}"/></clipPath>
<clipPath id="frame"><rect width="{W}" height="{H}" rx="22"/></clipPath>
</defs>
<g clip-path="url(#frame)">
<rect width="{W}" height="{H}" fill="url(#bg)"/>
{st}
<circle cx="{cx}" cy="{cy}" r="150" fill="url(#halo)" class="breathe"/>
{disk_half(False)}
<g filter="url(#glow)"><circle cx="{cx}" cy="{cy}" r="74" fill="none" stroke="{EMBER}" stroke-width="2.5" class="breathe"/></g>
<g class="spin"><ellipse cx="{cx}" cy="{cy}" rx="96" ry="88" fill="none" stroke="{RED}" stroke-width="1.4" stroke-dasharray="2 9" opacity=".7"/></g>
<g class="spin2"><ellipse cx="{cx}" cy="{cy}" rx="118" ry="104" fill="none" stroke="{RED_HOT}" stroke-width="1" stroke-dasharray="40 120" opacity=".5"/></g>
<circle cx="{cx}" cy="{cy}" r="70" fill="#000"/>
<path d="M{cx - 70} {cy} a70 70 0 0 1 140 0" fill="none" stroke="{RED}" stroke-width="5" opacity=".55" filter="url(#glow)" class="breathe"/>
{disk_half(True)}
<g class="rise">
<text x="56" y="178" class="title" fill="url(#tg)" filter="url(#tglow)">WAESTA</text>
</g>
<text x="64" y="262" class="prompt">&gt;</text>
<g transform="translate(22 0)">{''.join(role_txt)}</g>
<rect x="64" y="300" width="56" height="2" fill="{RED}"/>
<text x="134" y="306" class="meta">WAESTA.XYZ · DISCORD · GITHUB</text>
<g class="scan"><rect x="0" y="{H - 2}" width="320" height="2" fill="url(#scan)"/></g>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="21.5" fill="none" stroke="{RED}" stroke-opacity=".28"/>
</g>
</svg>"""
    write("header.svg", svg)


# ----------------------------------------------------------------------------- section title
def section(name: str, label: str, index: str) -> None:
    W, H = 1000, 70
    css = fonts(display600=label, mono=index + "/ ") + f"""
.t{{{DISPLAY6}font-size:30px;fill:{TEXT};letter-spacing:1px}}
.i{{{MONO}font-size:14px;fill:{RED};letter-spacing:3px}}
.line{{stroke-dasharray:640;animation:draw 3.2s cubic-bezier(.65,0,.35,1) infinite}}
@keyframes draw{{0%{{stroke-dashoffset:640}}45%,70%{{stroke-dashoffset:0}}100%{{stroke-dashoffset:-640}}}}
.dot{{animation:pulse 1.6s ease-in-out infinite}}
@keyframes pulse{{0%,100%{{opacity:.35;r:4px}}50%{{opacity:1;r:6px}}}}
"""
    svg = f"""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(label)}">
<defs><style>{css}</style>
<linearGradient id="lg" x1="0" x2="1"><stop offset="0" stop-color="{RED}"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></linearGradient>
<filter id="g" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>
<circle cx="10" cy="38" r="5" fill="{RED}" class="dot" filter="url(#g)"/>
<text x="30" y="48" class="t">{esc(label)}</text>
<text x="{W - 4}" y="46" class="i" text-anchor="end">{esc(index)}</text>
<path d="M{40 + len(label) * 17} 38 H{W - 80}" stroke="url(#lg)" stroke-width="1.5" class="line"/>
</svg>"""
    write(name, svg)


# ----------------------------------------------------------------------------- about terminal
def about() -> None:
    W, H = 1000, 300
    lines = [
        ("$", "whoami", None),
        (">", "Waesta: backend developer, tool builder, video maker", TEXT),
        ("$", "cat focus.txt", None),
        (">", "backend systems · developer tools · reverse engineering", TEXT),
        (">", "everything tested, benchmarked, documented, with CI", TEXT),
        ("$", "echo $SHIPPING", None),
        (">", "one project a week  ▮", RED),
    ]
    all_text = "".join(a + b for a, b, _ in lines) + "waesta@void:~ zsh●"
    css = fonts(mono=all_text) + f"""
.l{{{MONO}font-size:17px}}
.p{{fill:{RED}}} .c{{fill:{TEXT}}} .o{{fill:{DIM}}}
.bar{{{MONO}font-size:13px;fill:{DIM};letter-spacing:1px}}
.line{{opacity:0;animation:in 14s infinite}}
@keyframes in{{0%{{opacity:0;transform:translateX(-6px)}}3%,92%{{opacity:1;transform:none}}96%,100%{{opacity:0}}}}
.cur{{animation:blink 1s steps(1) infinite}}
@keyframes blink{{50%{{opacity:0}}}}
.sweep{{animation:sweep 5s linear infinite}}
@keyframes sweep{{from{{transform:translateY(-60px)}}to{{transform:translateY({H + 60}px)}}}}
"""
    rows = []
    for i, (sym, txt, col) in enumerate(lines):
        y = 92 + i * 28
        cls_txt = "c" if sym == "$" else "o"
        fill = f' style="fill:{col}"' if col and sym == ">" and col == RED else ""
        rows.append(
            f'<g class="line" style="animation-delay:{i * 1.1:.1f}s"><text x="40" y="{y}" class="l p">{esc(sym)}</text>'
            f'<text x="64" y="{y}" class="l {cls_txt}"{fill}>{esc(txt)}</text></g>'
        )
    svg = f"""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="About Waesta: backend developer and tool builder, shipping one project a week">
<defs><style>{css}</style>
<linearGradient id="sw" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{RED}" stop-opacity="0"/><stop offset=".5" stop-color="{RED}" stop-opacity=".07"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></linearGradient>
<clipPath id="f"><rect width="{W}" height="{H}" rx="18"/></clipPath>
<radialGradient id="bg" cx="90%" cy="0%" r="90%"><stop offset="0" stop-color="#1f0306"/><stop offset="1" stop-color="{PANEL}"/></radialGradient></defs>
<g clip-path="url(#f)">
<rect width="{W}" height="{H}" fill="url(#bg)"/>
<rect width="{W}" height="44" fill="#ffffff" fill-opacity=".03"/>
<circle cx="28" cy="22" r="6" fill="{RED}"/><circle cx="48" cy="22" r="6" fill="#ff8a5c" opacity=".7"/><circle cx="68" cy="22" r="6" fill="#ffffff" opacity=".18"/>
<text x="{W / 2}" y="27" class="bar" text-anchor="middle">waesta@void:~ — zsh</text>
{''.join(rows)}
<rect x="0" y="0" width="{W}" height="60" fill="url(#sw)" class="sweep"/>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="17.5" fill="none" stroke="{RED}" stroke-opacity=".3"/>
</g>
</svg>"""
    write("about.svg", svg)


# ----------------------------------------------------------------------------- tech stack
def stack() -> None:
    groups = [
        ("LANGUAGES", ["Rust", "C++", "TypeScript", "C#", "Python", "SQL"]),
        ("BACKEND", ["Node.js", "NestJS", "PostgreSQL", "Redis", "Docker"]),
        ("FRONTEND", ["Next.js", "React", "Tailwind", "WebGL"]),
        ("CRAFT", ["Dear ImGui", "DirectX 11", "Fuzzing", "Benchmarks", "CI"]),
    ]
    W = 1000
    row_h = 62
    H = 40 + row_h * len(groups) + 10
    text_all = "".join(g + "".join(items) for g, items in groups)
    css = fonts(display600=text_all, mono=text_all) + f"""
.g{{{MONO}font-size:12px;fill:{RED};letter-spacing:3px}}
.chip text{{{DISPLAY6}font-size:16px;fill:{TEXT}}}
.chip rect{{fill:#ffffff;fill-opacity:.035;stroke:#ffffff;stroke-opacity:.1}}
.chip .hl{{fill:none;stroke:{RED};stroke-width:1.5;opacity:0;animation:hl 9s infinite}}
@keyframes hl{{0%,100%{{opacity:0}}4%,10%{{opacity:1}}16%{{opacity:0}}}}
.chip .glow{{fill:{RED};opacity:0;animation:gl 9s infinite}}
@keyframes gl{{0%,100%{{opacity:0}}4%,10%{{opacity:.14}}16%{{opacity:0}}}}
.chip .d{{animation:hl 9s infinite;opacity:0}}
"""
    out = []
    k = 0
    total = sum(len(i) for _, i in groups)
    for gi, (g, items) in enumerate(groups):
        y = 40 + gi * row_h
        out.append(f'<text x="28" y="{y + 25}" class="g">{g}</text>')
        x = 190
        for it in items:
            w = 30 + len(it) * 9.4
            delay = k / total * 9
            out.append(
                f'<g class="chip"><rect x="{x}" y="{y}" width="{w:.0f}" height="38" rx="19"/>'
                f'<rect class="glow" x="{x}" y="{y}" width="{w:.0f}" height="38" rx="19" style="animation-delay:{delay:.2f}s"/>'
                f'<rect class="hl" x="{x}" y="{y}" width="{w:.0f}" height="38" rx="19" style="animation-delay:{delay:.2f}s"/>'
                f'<text x="{x + w / 2:.1f}" y="{y + 25}" text-anchor="middle">{esc(it)}</text></g>'
            )
            x += w + 10
            k += 1
    svg = f"""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Tech stack: {esc(', '.join(i for _, items in groups for i in items))}">
<defs><style>{css}</style><clipPath id="f"><rect width="{W}" height="{H}" rx="18"/></clipPath>
<radialGradient id="bg" cx="0%" cy="100%" r="90%"><stop offset="0" stop-color="#1c0306"/><stop offset="1" stop-color="{PANEL}"/></radialGradient></defs>
<g clip-path="url(#f)"><rect width="{W}" height="{H}" fill="url(#bg)"/>
<path d="M170 30 V{H - 30}" stroke="{RED}" stroke-opacity=".25" stroke-dasharray="2 6"/>
{''.join(out)}
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="17.5" fill="none" stroke="{RED}" stroke-opacity=".28"/></g>
</svg>"""
    write("stack.svg", svg)


# ----------------------------------------------------------------------------- project cards
def icon(kind: str, x: float, y: float) -> str:
    """Small animated emblem drawn at (x, y), roughly 64px."""
    if kind == "hole":
        return f"""<g transform="translate({x} {y})">
<ellipse cx="32" cy="32" rx="30" ry="7" fill="none" stroke="{RED}" stroke-width="3" stroke-dasharray="14 6" class="flow" transform="rotate(-10 32 32)"/>
<circle cx="32" cy="32" r="14" fill="#000" stroke="{EMBER}" stroke-width="1.5" class="pulse"/>
<path d="M2 32 a30 7 0 0 0 60 0" fill="none" stroke="{RED}" stroke-width="3" stroke-dasharray="14 6" class="flow" transform="rotate(-10 32 32)"/></g>"""
    if kind == "hex":
        pts = " ".join(f"{32 + 26 * math.cos(math.radians(a)):.1f},{32 + 26 * math.sin(math.radians(a)):.1f}" for a in range(30, 390, 60))
        return f"""<g transform="translate({x} {y})"><polygon points="{pts}" fill="none" stroke="{RED}" stroke-width="2.5" class="draw"/>
<rect x="21" y="21" width="22" height="22" rx="3" fill="{RED}" opacity=".85" class="spinc"/></g>"""
    if kind == "window":
        return f"""<g transform="translate({x} {y})"><rect x="4" y="8" width="56" height="46" rx="7" fill="none" stroke="{RED}" stroke-width="2.5"/>
<path d="M4 20 H60" stroke="{RED}" stroke-width="2"/><circle cx="12" cy="14" r="2" fill="{RED}"/><circle cx="19" cy="14" r="2" fill="{RED}" opacity=".6"/>
<rect x="12" y="28" width="22" height="5" rx="2.5" fill="{RED}" opacity=".35"/><rect x="12" y="28" width="12" height="5" rx="2.5" fill="{RED}" class="slide"/>
<rect x="12" y="40" width="40" height="5" rx="2.5" fill="#fff" opacity=".12"/><circle cx="50" cy="30.5" r="4" fill="{EMBER}" class="pulse"/></g>"""
    # brain / knowledge
    return f"""<g transform="translate({x} {y})"><circle cx="32" cy="32" r="24" fill="none" stroke="{RED}" stroke-width="2.5" stroke-dasharray="6 5" class="spinc"/>
<circle cx="32" cy="32" r="6" fill="{RED}" class="pulse"/><circle cx="32" cy="8" r="3.5" fill="{EMBER}"/><circle cx="53" cy="44" r="3.5" fill="{EMBER}"/><circle cx="11" cy="44" r="3.5" fill="{EMBER}"/>
<path d="M32 26 V11 M37 35 L50 42 M27 35 L14 42" stroke="{RED}" stroke-width="1.6" opacity=".7"/></g>"""


def card(slug: str, title: str, desc: list[str], tags: list[str], lang: str, lang_color: str, emblem: str, kicker: str) -> None:
    W, H = 490, 230
    alltext = title + "".join(desc) + "".join(tags) + lang + kicker + "→"
    css = fonts(display=title, display600=" ".join(tags) + kicker, mono=alltext) + f"""
.k{{{MONO}font-size:11px;fill:{RED};letter-spacing:3px}}
.t{{{DISPLAY}font-size:27px;fill:{TEXT}}}
.d{{font-family:'WMono',Consolas,monospace;font-size:13.5px;fill:{DIM}}}
.tag text{{{DISPLAY6}font-size:12px;fill:{EMBER}}}
.tag rect{{fill:{RED};fill-opacity:.1;stroke:{RED};stroke-opacity:.35}}
.lang{{{MONO}font-size:12.5px;fill:{TEXT}}}
.arrow{{{MONO}font-size:20px;fill:{RED};animation:nudge 1.8s ease-in-out infinite}}
@keyframes nudge{{0%,100%{{transform:translateX(0)}}50%{{transform:translateX(5px)}}}}
.border{{stroke-dasharray:180 1300;animation:run 6s linear infinite}}
@keyframes run{{to{{stroke-dashoffset:-1480}}}}
.flow{{animation:flow 2s linear infinite}}
@keyframes flow{{to{{stroke-dashoffset:-40}}}}
.pulse{{animation:pulse 2.4s ease-in-out infinite}}
@keyframes pulse{{0%,100%{{opacity:.55}}50%{{opacity:1}}}}
.spinc{{transform-box:fill-box;transform-origin:center;animation:spin 8s linear infinite}}
@keyframes spin{{to{{transform:rotate(360deg)}}}}
.draw{{stroke-dasharray:160;animation:dr 4s ease-in-out infinite}}
@keyframes dr{{0%{{stroke-dashoffset:160}}50%{{stroke-dashoffset:0}}100%{{stroke-dashoffset:-160}}}}
.slide{{animation:sl 2.6s ease-in-out infinite}}
@keyframes sl{{0%,100%{{width:6px}}50%{{width:22px}}}}
"""
    dlines = "".join(f'<text x="28" y="{108 + i * 21}" class="d">{esc(l)}</text>' for i, l in enumerate(desc))
    tx = 28
    tag_svg = []
    for t in tags:
        w = 18 + len(t) * 7.2
        tag_svg.append(f'<g class="tag"><rect x="{tx}" y="172" width="{w:.0f}" height="26" rx="13"/><text x="{tx + w / 2:.1f}" y="189.5" text-anchor="middle">{esc(t)}</text></g>')
        tx += w + 8
    svg = f"""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(title)}: {esc(' '.join(desc))}">
<defs><style>{css}</style><clipPath id="f"><rect width="{W}" height="{H}" rx="18"/></clipPath>
<radialGradient id="bg" cx="100%" cy="0%" r="100%"><stop offset="0" stop-color="#260408"/><stop offset=".6" stop-color="{PANEL}"/><stop offset="1" stop-color="{PANEL}"/></radialGradient>
<linearGradient id="bd" x1="0" x2="1"><stop offset="0" stop-color="{RED}" stop-opacity="0"/><stop offset=".5" stop-color="{EMBER}"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></linearGradient></defs>
<g clip-path="url(#f)"><rect width="{W}" height="{H}" fill="url(#bg)"/>
<text x="28" y="40" class="k">{esc(kicker)}</text>
<text x="28" y="76" class="t">{esc(title)}</text>
{dlines}
{''.join(tag_svg)}
<circle cx="{W - 120}" cy="186" r="5" fill="{lang_color}"/><text x="{W - 108}" y="190.5" class="lang">{esc(lang)}</text>
<text x="{W - 46}" y="192" class="arrow">→</text>
{icon(emblem, W - 98, 22)}
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="17.5" fill="none" stroke="{RED}" stroke-opacity=".25"/>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="17" fill="none" stroke="url(#bd)" stroke-width="2" class="border"/></g>
</svg>"""
    write(f"card-{slug}.svg", svg)


# ----------------------------------------------------------------------------- roadmap
def roadmap() -> None:
    items = ["authforge", "taskqueue", "pulse-chat", "api-gateway", "minidb", "raft-kv", "searchd", "collab-editor"]
    W, H = 1000, 170
    css = fonts(mono="".join(items) + "NEXTUP·WEEK0123456789") + f"""
.n{{{MONO}font-size:13.5px;fill:{TEXT}}}
.w{{{MONO}font-size:10.5px;fill:{DIM};letter-spacing:2px}}
.track{{stroke-dasharray:6 8;animation:mv 1.2s linear infinite}}
@keyframes mv{{to{{stroke-dashoffset:-14}}}}
.node{{animation:nd 8s infinite;transform-box:fill-box;transform-origin:center}}
@keyframes nd{{0%,100%{{fill:#2a0a0e;transform:scale(1)}}5%{{fill:{RED};transform:scale(1.5)}}14%{{fill:#2a0a0e;transform:scale(1)}}}}
.comet{{animation:cm 8s linear infinite}}
@keyframes cm{{from{{transform:translateX(0)}}to{{transform:translateX({W - 120}px)}}}}
"""
    step = (W - 120) / (len(items) - 1)
    nodes = []
    for i, it in enumerate(items):
        x = 60 + i * step
        up = i % 2 == 0
        ty = 66 if up else 128
        nodes.append(
            f'<circle cx="{x:.1f}" cy="96" r="7" class="node" style="animation-delay:{i / len(items) * 8:.2f}s" stroke="{RED}" stroke-width="1.5"/>'
            f'<path d="M{x:.1f} {88 if up else 104} V{74 if up else 116}" stroke="{RED}" stroke-opacity=".4"/>'
            f'<text x="{x:.1f}" y="{ty - (16 if up else -2)}" class="w" text-anchor="middle">WEEK {i + 1:02d}</text>'
            f'<text x="{x:.1f}" y="{ty if up else ty + 18}" class="n" text-anchor="middle">{esc(it)}</text>'
        )
    svg = f"""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Coming up: {esc(', '.join(items))}">
<defs><style>{css}</style><clipPath id="f"><rect width="{W}" height="{H}" rx="18"/></clipPath>
<radialGradient id="cg"><stop offset="0" stop-color="{EMBER}"/><stop offset=".4" stop-color="{RED}" stop-opacity=".8"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></radialGradient>
<linearGradient id="tail" x1="1" x2="0"><stop offset="0" stop-color="{RED}"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></linearGradient></defs>
<g clip-path="url(#f)"><rect width="{W}" height="{H}" fill="{PANEL}"/>
<path d="M40 96 H{W - 40}" stroke="{RED}" stroke-opacity=".5" stroke-width="2" class="track"/>
<g class="comet"><rect x="-60" y="94.5" width="120" height="3" fill="url(#tail)"/><circle cx="60" cy="96" r="12" fill="url(#cg)"/></g>
{''.join(nodes)}
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="17.5" fill="none" stroke="{RED}" stroke-opacity=".28"/></g>
</svg>"""
    write("roadmap.svg", svg)


# ----------------------------------------------------------------------------- footer
def footer() -> None:
    W, H = 1000, 150
    msg = "thanks for stopping by"
    css = fonts(display600=msg, mono="waesta.xyz · see you in the void") + f"""
.m{{{DISPLAY6}font-size:26px;fill:{TEXT}}}
.s{{{MONO}font-size:12px;fill:{DIM};letter-spacing:4px}}
.w1{{animation:wv 7s linear infinite}} .w2{{animation:wv 11s linear infinite reverse}} .w3{{animation:wv 15s linear infinite}}
@keyframes wv{{to{{transform:translateX(-500px)}}}}
"""

    def wave(y: float, amp: float, op: float, cls: str) -> str:
        d = f"M0 {y}"
        for k in range(0, 3):
            x0 = k * 500
            d += f" C{x0 + 125} {y - amp} {x0 + 125} {y - amp} {x0 + 250} {y} S{x0 + 375} {y + amp} {x0 + 500} {y}"
        d += f" V{H} H0 Z"
        return f'<path d="{d}" fill="{RED}" fill-opacity="{op}" class="{cls}"/>'

    svg = f"""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Thanks for stopping by · waesta.xyz">
<defs><style>{css}</style><clipPath id="f"><rect width="{W}" height="{H}" rx="18"/></clipPath></defs>
<g clip-path="url(#f)"><rect width="{W}" height="{H}" fill="{INK}"/>
{wave(112, 10, .12, "w3")}{wave(120, 14, .18, "w2")}{wave(130, 9, .35, "w1")}
<text x="{W / 2}" y="62" class="m" text-anchor="middle">{msg}</text>
<text x="{W / 2}" y="90" class="s" text-anchor="middle">WAESTA.XYZ · SEE YOU IN THE VOID</text>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="17.5" fill="none" stroke="{RED}" stroke-opacity=".28"/></g>
</svg>"""
    write("footer.svg", svg)


# ----------------------------------------------------------------------------- link buttons
def button(slug: str, label: str, glyph: str) -> None:
    W, H = 210, 52
    css = fonts(display600=label) + f"""
.l{{{DISPLAY6}font-size:16px;fill:{TEXT}}}
.sh{{animation:sh 4.5s ease-in-out infinite}}
@keyframes sh{{0%,60%{{transform:translateX(-120px)}}100%{{transform:translateX({W + 60}px)}}}}
"""
    svg = f"""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(label)}">
<defs><style>{css}</style><clipPath id="f"><rect width="{W}" height="{H}" rx="26"/></clipPath>
<linearGradient id="s" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".16"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>
<g clip-path="url(#f)"><rect width="{W}" height="{H}" fill="{PANEL}"/>
<g transform="translate(22 14)" fill="none" stroke="{RED}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{glyph}</g>
<text x="58" y="31.5" class="l">{esc(label)}</text>
<rect x="0" y="0" width="80" height="{H}" fill="url(#s)" class="sh" transform="skewX(-20)"/>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="25.25" fill="none" stroke="{RED}" stroke-opacity=".45" stroke-width="1.5"/></g>
</svg>"""
    write(f"btn-{slug}.svg", svg)


if __name__ == "__main__":
    header()
    about()
    section("title-about.svg", "About", "01 / 05")
    section("title-projects.svg", "Projects", "02 / 05")
    section("title-stack.svg", "Stack", "03 / 05")
    section("title-roadmap.svg", "Coming up", "04 / 05")
    section("title-activity.svg", "Activity", "05 / 05")
    stack()
    card(
        "growtopia-world-toolkit",
        "Growtopia World Toolkit",
        ["Lossless codecs for items.dat (v1–27),", "RTTEX ↔ PNG, worlds, a seeded generator", "and a sprite renderer. Fuzzed."],
        ["codecs", "CLI", "property tests"],
        "Rust",
        "#dea584",
        "hex",
        "OPEN SOURCE",
    )
    card(
        "blackhole",
        "Blackhole Tweak",
        ["A Windows optimizer: more FPS, lower ping.", "Per-game profiles for FiveM, VALORANT", "and CS2. One click, fully reversible."],
        ["Windows", "auto-update", "free"],
        "C++",
        "#f34b7d",
        "hole",
        "APP · WAESTA.XYZ",
    )
    card(
        "imgui",
        "ImGui Showcase",
        ["13 Dear ImGui menus drawn from scratch:", "custom widgets, spring animations,", "a live black hole backdrop."],
        ["Dear ImGui", "DirectX 11", "design"],
        "C++",
        "#f34b7d",
        "window",
        "GALLERY · WAESTA.XYZ",
    )
    card(
        "growtopia-expert-skill",
        "Growtopia Expert Skill",
        ["Veteran-level Growtopia knowledge as a", "Claude Agent Skill: surgery, economy,", "events and a 172-page wiki mirror."],
        ["Agent Skill", "knowledge base"],
        "Python",
        "#3572A5",
        "brain",
        "OPEN SOURCE",
    )
    roadmap()
    footer()
    button("site", "waesta.xyz", '<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15 15 0 0 1 0 20M12 2a15 15 0 0 0 0 20"/>')
    button("youtube", "YouTube", '<rect x="1" y="4" width="22" height="16" rx="5"/><path d="M10 9l5 3-5 3z" fill="#ff2b3d"/>')
    button("discord", "Discord", '<path d="M7 7.5a14 14 0 0 1 10 0M6.5 17c3.3 1.6 7.7 1.6 11 0M8 4.5C5 5.2 3.5 6.5 3.5 6.5S1.5 10 1.8 16c2 1.9 4.6 2.6 4.6 2.6l1.1-1.8M16 4.5c3 .7 4.5 2 4.5 2s2 3.5 1.7 9.5c-2 1.9-4.6 2.6-4.6 2.6l-1.1-1.8"/><circle cx="9" cy="12.5" r="1.4" fill="#ff2b3d"/><circle cx="15" cy="12.5" r="1.4" fill="#ff2b3d"/>')
