"""Static animated SVGs for the WaestaCode profile README (header, stack orbit, footer, buttons).

Run:  python tools/build_svgs.py
Live panels (GitHub stats, latest videos) are built by tools/build_live.py in the workflow.
Logos in tools/icons/ come from Simple Icons (CC0).
"""

import random
import re

from common import (
    DIM, DISPLAY, DISPLAY6, EMBER, INK, MONO, PANEL, RED, RED_DEEP, RED_HOT, STAR_CSS, TEXT, TOOLS,
    esc, fonts, frame, stars, write,
)

ASSETS = TOOLS.parent / "assets"


# ----------------------------------------------------------------------------- header
def header() -> None:
    W, H = 1000, 420
    rng = random.Random(7)
    cx, cy = 738, 214
    tilt = -9
    roles = [
        "backend systems & developer tools",
        "taking binary formats apart",
        "C++ · Rust · TypeScript",
        "shipping one project a week",
    ]

    role_svg = []
    cw = 12.62  # JetBrains Mono advance at 21px
    for i, r in enumerate(roles):
        values, times = ["0"], ["0"]
        for k in range(1, len(r) + 1):
            values.append(f"{k * cw:.1f}")
            times.append(f"{k * 1.2 / len(r) / 16:.4f}")
        values += ["0", "0"]
        times += [f"{3.6 / 16:.4f}", "1"]
        role_svg.append(
            f'<clipPath id="c{i}"><rect x="86" y="250" width="0" height="34">'
            f'<animate attributeName="width" values="{";".join(values)}" keyTimes="{";".join(times)}" calcMode="discrete" '
            f'dur="16s" begin="{i * 4}s" repeatCount="indefinite"/></rect></clipPath>'
            f'<text x="86" y="276" class="role" clip-path="url(#c{i})">{esc(r)}</text>'
        )

    # Disk rings, outermost first: (rx, opacity, width, dash, flow seconds)
    rings = [(262, 0.32, 3, "4 22", 3.8), (228, 0.5, 6, "30 14", 2.6), (194, 0.82, 9, "60 10", 2.0), (160, 1.0, 7, "90 6", 1.6), (132, 0.9, 4, "20 8", 1.2)]

    def disk(front: bool) -> str:
        out = [f'<g clip-path="url(#{"front" if front else "back"})"><g transform="rotate({tilt} {cx} {cy})">']
        out.append(f'<ellipse cx="{cx}" cy="{cy}" rx="215" ry="36" fill="none" stroke="url(#band)" stroke-width="44" opacity=".35" filter="url(#blur6)"/>')
        for rx, op, sw, dash, dur in rings:
            out.append(
                f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{rx * 0.18:.1f}" fill="none" stroke="url(#diskg)" stroke-width="{sw}" '
                f'opacity="{op}" stroke-dasharray="{dash}" stroke-linecap="round" filter="url(#soft)">'
                f'<animate attributeName="stroke-dashoffset" from="0" to="-200" dur="{dur}s" repeatCount="indefinite"/></ellipse>'
            )
        out.append("</g></g>")
        return "".join(out)

    # Matter orbiting in the disk plane; drawn twice, clipped behind / in front of the horizon.
    parts = []
    for _ in range(16):
        rx = rng.uniform(140, 250)
        dur = 3 + (rx - 140) / 110 * 5 + rng.uniform(-0.4, 0.4)
        r = rng.choice([1.4, 1.8, 2.2, 2.8])
        col = rng.choice([EMBER, "#ffffff", RED_HOT])
        path = f"M{cx + rx:.1f} {cy} A{rx:.1f} {rx * 0.18:.1f} 0 1 1 {cx - rx:.1f} {cy} A{rx:.1f} {rx * 0.18:.1f} 0 1 1 {cx + rx:.1f} {cy}"
        parts.append(
            f'<circle r="{r}" fill="{col}" filter="url(#pglow)"><animateMotion dur="{dur:.2f}s" repeatCount="indefinite" '
            f'begin="-{rng.uniform(0, dur):.2f}s" path="{path}"/></circle>'
        )
    particles = f'<g id="parts" transform="rotate({tilt} {cx} {cy})">{"".join(parts)}</g>'

    st = stars(rng, 190, W, H, avoid=lambda x, y: (x - cx) ** 2 / 5 + (y - cy) ** 2 < 100**2)
    css = fonts(display="WAESTA", mono="".join(roles) + ">WAESTA.XYZ·GITHUB") + STAR_CSS + f"""
.title{{{DISPLAY}font-size:108px;letter-spacing:14px}}
.role{{{MONO}font-size:21px;fill:{TEXT}}}
.prompt{{{MONO}font-size:21px;fill:{RED}}}
.meta{{{MONO}font-size:13px;fill:{DIM};letter-spacing:3px}}
.breathe{{transform-origin:{cx}px {cy}px;animation:breathe 4s ease-in-out infinite}}
@keyframes breathe{{0%,100%{{opacity:.7;transform:scale(1)}}50%{{opacity:1;transform:scale(1.05)}}}}
.spin{{transform-origin:{cx}px {cy}px;animation:spin 10s linear infinite}}
.spin2{{transform-origin:{cx}px {cy}px;animation:spin 16s linear infinite reverse}}
@keyframes spin{{to{{transform:rotate(360deg)}}}}
.jet{{transform-origin:{cx}px {cy}px;animation:jet 2.8s ease-in-out infinite}}
@keyframes jet{{0%,100%{{opacity:.25;transform:scaleY(.85)}}50%{{opacity:.7;transform:scaleY(1.08)}}}}
.neb{{animation:drift 18s ease-in-out infinite alternate}}
@keyframes drift{{to{{transform:translate(40px,-14px)}}}}
.scan{{animation:scan 7s cubic-bezier(.6,0,.4,1) infinite}}
@keyframes scan{{0%{{transform:translateX(-320px)}}100%{{transform:translateX({W + 320}px)}}}}
.rise{{animation:rise 1.6s cubic-bezier(.16,1,.3,1) both}}
@keyframes rise{{from{{opacity:0;transform:translateY(22px)}}to{{opacity:1;transform:none}}}}
.gl{{animation:glitch 7s steps(1) infinite}}
@keyframes glitch{{0%,91%,100%{{transform:none;opacity:0}}92%{{transform:translate(-6px,1px);opacity:.8}}94%{{transform:translate(5px,-2px);opacity:.6}}96%{{transform:translate(-2px,0);opacity:.7}}98%{{opacity:0}}}}
.underline{{transform-origin:64px 0;animation:ul 3s cubic-bezier(.65,0,.35,1) infinite alternate}}
@keyframes ul{{from{{transform:scaleX(.3)}}to{{transform:scaleX(1)}}}}
"""
    svg = f"""
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="WAESTA: backend systems, developer tools and reverse engineering">
<defs>
<style>{css}</style>
<radialGradient id="bg" cx="74%" cy="52%" r="78%"><stop offset="0" stop-color="#300308"/><stop offset=".42" stop-color="#110204"/><stop offset="1" stop-color="{INK}"/></radialGradient>
<linearGradient id="diskg" x1="0" x2="1"><stop offset="0" stop-color="{RED_DEEP}"/><stop offset=".3" stop-color="{RED}"/><stop offset=".5" stop-color="#ffe2d9"/><stop offset=".7" stop-color="{RED}"/><stop offset="1" stop-color="{RED_DEEP}"/></linearGradient>
<linearGradient id="band" x1="0" x2="1"><stop offset="0" stop-color="{RED}" stop-opacity="0"/><stop offset=".5" stop-color="{RED_HOT}"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></linearGradient>
<linearGradient id="lens" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffe2d9"/><stop offset=".55" stop-color="{RED}"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></linearGradient>
<linearGradient id="jetg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{RED}" stop-opacity="0"/><stop offset=".5" stop-color="{EMBER}" stop-opacity=".9"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></linearGradient>
<linearGradient id="tg" x1="0" x2="1"><stop offset="0" stop-color="#fff"/><stop offset=".42" stop-color="#ffd6d1"/><stop offset=".5" stop-color="{RED}"/><stop offset=".58" stop-color="#ffd6d1"/><stop offset="1" stop-color="#fff"/>
<animateTransform attributeName="gradientTransform" type="translate" values="-1 0;1 0" dur="5s" repeatCount="indefinite"/></linearGradient>
<radialGradient id="halo"><stop offset=".45" stop-color="{RED}" stop-opacity=".6"/><stop offset=".7" stop-color="{RED}" stop-opacity=".14"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></radialGradient>
<radialGradient id="nebg"><stop offset="0" stop-color="{RED}" stop-opacity=".22"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></radialGradient>
<linearGradient id="scan" x1="0" x2="1"><stop offset="0" stop-color="{RED}" stop-opacity="0"/><stop offset=".5" stop-color="{RED}" stop-opacity=".9"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></linearGradient>
<filter id="soft" x="-20%" y="-200%" width="140%" height="500%"><feGaussianBlur stdDeviation="1.1"/></filter>
<filter id="blur6" x="-30%" y="-300%" width="160%" height="700%"><feGaussianBlur stdDeviation="9"/></filter>
<filter id="pglow" x="-300%" y="-300%" width="700%" height="700%"><feGaussianBlur stdDeviation="1.6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="7" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<filter id="tglow" x="-10%" y="-40%" width="120%" height="180%"><feGaussianBlur stdDeviation="11" result="b"/><feColorMatrix in="b" values="0 0 0 0 1  0 0 0 0 .17  0 0 0 0 .24  0 0 0 .75 0"/><feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<clipPath id="back"><rect x="0" y="0" width="{W}" height="{cy}"/></clipPath>
<clipPath id="front"><rect x="0" y="{cy}" width="{W}" height="{H}"/></clipPath>
<clipPath id="lensclip"><rect x="0" y="0" width="{W}" height="{cy + 6}"/></clipPath>
<clipPath id="frame"><rect width="{W}" height="{H}" rx="22"/></clipPath>
{particles}
</defs>
<g clip-path="url(#frame)">
<rect width="{W}" height="{H}" fill="url(#bg)"/>
<g class="neb"><ellipse cx="560" cy="90" rx="260" ry="90" fill="url(#nebg)"/><ellipse cx="900" cy="360" rx="220" ry="80" fill="url(#nebg)"/></g>
{st}
<circle cx="{cx}" cy="{cy}" r="175" fill="url(#halo)" class="breathe"/>
<g class="jet"><rect x="{cx - 3}" y="{cy - 210}" width="6" height="420" fill="url(#jetg)" filter="url(#soft)"/><rect x="{cx - 10}" y="{cy - 180}" width="20" height="360" fill="url(#jetg)" opacity=".25" filter="url(#blur6)"/></g>
{disk(False)}
<use href="#parts" xlink:href="#parts" clip-path="url(#back)"/>
<g clip-path="url(#lensclip)" filter="url(#glow)" class="breathe">
<ellipse cx="{cx}" cy="{cy - 4}" rx="104" ry="96" fill="none" stroke="url(#lens)" stroke-width="7" opacity=".85"/>
<ellipse cx="{cx}" cy="{cy - 2}" rx="90" ry="84" fill="none" stroke="#ffe2d9" stroke-width="1.6" opacity=".9"/>
</g>
<g class="spin"><ellipse cx="{cx}" cy="{cy}" rx="118" ry="110" fill="none" stroke="{RED}" stroke-width="1.2" stroke-dasharray="2 10" opacity=".6"/></g>
<g class="spin2"><ellipse cx="{cx}" cy="{cy}" rx="138" ry="126" fill="none" stroke="{RED_HOT}" stroke-width="1" stroke-dasharray="46 140" opacity=".45"/></g>
<circle cx="{cx}" cy="{cy}" r="80" fill="none" stroke="{EMBER}" stroke-width="2.4" filter="url(#glow)" class="breathe"/>
<circle cx="{cx}" cy="{cy}" r="76" fill="#000"/>
<path d="M{cx - 76} {cy + 6} a76 76 0 0 0 152 0" fill="none" stroke="{RED}" stroke-width="2" opacity=".5" filter="url(#glow)"/>
{disk(True)}
<use href="#parts" xlink:href="#parts" clip-path="url(#front)"/>
<g class="rise">
<text x="58" y="190" class="title gl" fill="{RED}" opacity="0">WAESTA</text>
<text x="58" y="190" class="title" fill="url(#tg)" filter="url(#tglow)">WAESTA</text>
</g>
<text x="64" y="276" class="prompt">&gt;</text>
{''.join(role_svg)}
<rect x="64" y="318" width="160" height="2" fill="{RED}" class="underline"/>
<text x="64" y="350" class="meta">WAESTA.XYZ · GITHUB</text>
<g class="scan"><rect x="0" y="{H - 2}" width="320" height="2" fill="url(#scan)"/></g>
{frame(W, H, 22)}
</g>
</svg>"""
    write(ASSETS / "header.svg", svg)


# ----------------------------------------------------------------------------- stack orbit
STACK = [
    # (ring, simple-icons file, label)
    (0, "rust", "Rust"), (0, "cplusplus", "C++"), (0, "typescript", "TypeScript"), (0, "dotnet", "C# · .NET"), (0, "python", "Python"),
    (1, "nodedotjs", "Node.js"), (1, "nestjs", "NestJS"), (1, "postgresql", "PostgreSQL"), (1, "redis", "Redis"), (1, "docker", "Docker"),
    (2, "nextdotjs", "Next.js"), (2, "react", "React"), (2, "tailwindcss", "Tailwind"), (2, "webgl", "WebGL"), (2, "githubactions", "Actions"),
]
RINGS = [("LANGUAGES", 172, 48), ("BACKEND", 298, 48), ("FRONTEND · TOOLING", 424, 48)]


def icon_path(name: str) -> str:
    raw = (TOOLS / "icons" / f"{name}.svg").read_text(encoding="utf-8")
    return re.search(r'<path d="([^"]+)"', raw).group(1)


def stack() -> None:
    W, H = 1000, 560
    cx, cy = 500, 292
    ratio = 0.45
    labels = "".join(l for _, _, l in STACK) + "".join(r for r, _, _ in RINGS) + "TECH STACK"
    css = fonts(display600="What I build with", mono=labels) + STAR_CSS + f"""
.lbl{{{MONO}font-size:11.5px;fill:{TEXT}}}
.k{{{MONO}font-size:12px;fill:{RED};letter-spacing:3px}}
.leg{{{MONO}font-size:11px;fill:{DIM};letter-spacing:2px}}
.h{{{DISPLAY6}font-size:28px;fill:{TEXT}}}
.core{{transform-origin:{cx}px {cy}px;animation:core 3.5s ease-in-out infinite}}
@keyframes core{{0%,100%{{transform:scale(1);opacity:.8}}50%{{transform:scale(1.12);opacity:1}}}}
.ring{{stroke-dasharray:3 9;animation:rd 30s linear infinite}}
@keyframes rd{{to{{stroke-dashoffset:-240}}}}
"""
    rng = random.Random(3)
    out = [f'<rect width="{W}" height="{H}" fill="url(#bg)"/>', stars(rng, 90, W, H)]
    out.append(f'<text x="34" y="52" class="k">TECH STACK</text><text x="34" y="88" class="h">What I build with</text>')
    for i, (name, _, _) in enumerate(RINGS):
        y = 52 + i * 22
        out.append(f'<circle cx="{W - 210}" cy="{y - 4}" r="{3 + i}" fill="none" stroke="{RED}" stroke-opacity="{0.9 - i * 0.25:.2f}"/><text x="{W - 196}" y="{y}" class="leg">{name}</text>')
    for i, (_, rx, _) in enumerate(RINGS):
        out.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{rx * ratio:.1f}" fill="none" stroke="{RED}" stroke-opacity="{0.55 - i * 0.12:.2f}" class="ring"/>')
    flow = '<animate attributeName="stroke-dashoffset" from="0" to="-96" dur="1.6s" repeatCount="indefinite"/>'
    out.append(
        f'<circle cx="{cx}" cy="{cy}" r="70" fill="url(#coreglow)" class="core"/>'
        f'<ellipse cx="{cx}" cy="{cy}" rx="58" ry="10" fill="none" stroke="url(#diskg)" stroke-width="5" stroke-dasharray="18 6">{flow}</ellipse>'
        f'<circle cx="{cx}" cy="{cy}" r="24" fill="#000" stroke="{EMBER}" stroke-width="1.6"/>'
        f'<path d="M{cx - 58} {cy} a58 10 0 0 0 116 0" fill="none" stroke="url(#diskg)" stroke-width="5" stroke-dasharray="18 6">{flow}</path>'
    )
    for ring in range(3):
        items = [s for s in STACK if s[0] == ring]
        rx = RINGS[ring][1]
        ry = rx * ratio
        dur = RINGS[ring][2]
        path = f"M{cx + rx} {cy} A{rx} {ry:.1f} 0 1 1 {cx - rx} {cy} A{rx} {ry:.1f} 0 1 1 {cx + rx} {cy}"
        for j, (_, file, label) in enumerate(items):
            begin = -dur * (j / len(items) + ring / (2 * len(items)))
            out.append(
                f'<g><animateMotion dur="{dur}s" repeatCount="indefinite" begin="{begin:.2f}s" path="{path}"/>'
                f'<circle r="25" fill="{PANEL}" stroke="{RED}" stroke-width="1.5" filter="url(#ig)"/>'
                f'<g transform="translate(-12 -12)"><path d="{icon_path(file)}" fill="{TEXT}"/></g>'
                f'<text y="44" class="lbl" text-anchor="middle">{esc(label)}</text></g>'
            )
    out.append(frame(W, H))
    svg = f"""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Tech stack: {esc(', '.join(l for _, _, l in STACK))}">
<defs><style>{css}</style><clipPath id="f"><rect width="{W}" height="{H}" rx="18"/></clipPath>
<radialGradient id="bg" cx="50%" cy="55%" r="70%"><stop offset="0" stop-color="#22040a"/><stop offset="1" stop-color="{INK}"/></radialGradient>
<radialGradient id="coreglow"><stop offset=".3" stop-color="{RED}" stop-opacity=".55"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></radialGradient>
<linearGradient id="diskg" x1="0" x2="1"><stop offset="0" stop-color="{RED_DEEP}"/><stop offset=".5" stop-color="#ffe2d9"/><stop offset="1" stop-color="{RED_DEEP}"/></linearGradient>
<filter id="ig" x="-50%" y="-50%" width="200%" height="200%"><feDropShadow dx="0" dy="0" stdDeviation="5" flood-color="{RED}" flood-opacity=".55"/></filter></defs>
<g clip-path="url(#f)">{''.join(out)}</g>
</svg>"""
    write(ASSETS / "stack.svg", svg)


# ----------------------------------------------------------------------------- hex dump
HEX_FIELDS = [
    # (offset, length, name, decoded value)
    (0x00, 6, "magic", '"RTTXTR"'),
    (0x06, 2, "version", "1"),
    (0x08, 4, "height", "256 px"),
    (0x0C, 4, "width", "256 px"),
    (0x10, 4, "format", "GL_UNSIGNED_BYTE"),
    (0x1C, 2, "alpha · packed", "yes · no"),
]


def hexdump() -> None:
    W, H = 1000, 380
    rng = random.Random(11)
    data = bytearray(b"RTTXTR" + bytes([1, 0]) + (256).to_bytes(4, "little") * 2 + (5121).to_bytes(4, "little")
                     + (256).to_bytes(4, "little") * 2 + bytes([1, 0, 0, 0]))
    data += bytes(rng.randrange(256) for _ in range(16 * 8 - len(data)))
    rows = 8
    x_off, x_hex, x_asc, cw, aw = 34, 112, 616, 30, 9.6
    y0, rh = 140, 26
    loop = len(HEX_FIELDS) * 1.8
    names = "".join(n + v for _, _, n, v in HEX_FIELDS)
    css = [fonts(display600="Taking formats apart", mono="0123456789ABCDEFabcdef.: " + names + "REVERSE ENGINEERINGOFFSETPARSEDtexture.rttex" + "".join(chr(c) for c in range(32, 127)))]
    css.append(f"""
.k{{{MONO}font-size:12px;fill:{RED};letter-spacing:3px}}
.h{{{DISPLAY6}font-size:28px;fill:{TEXT}}}
.u{{{MONO}font-size:11px;fill:{DIM};letter-spacing:1px}}
.off{{{MONO}font-size:14px;fill:#5b5157}}
.hx{{{MONO}font-size:14px;fill:#c9c1c5}}
.as{{{MONO}font-size:14px;fill:#7d7479}}
.fn{{{MONO}font-size:12.5px;fill:{DIM}}}
.fv{{{MONO}font-size:13px;fill:{TEXT}}}
.scan{{animation:scan 4s linear infinite}}
@keyframes scan{{from{{transform:translateY(-40px)}}to{{transform:translateY({rows * rh + 40}px)}}}}
.fl{{animation:fl 3s steps(1) infinite}}
@keyframes fl{{0%,100%{{opacity:1}}50%{{opacity:.35}}}}
.cur{{animation:blink 1s steps(1) infinite}}
@keyframes blink{{50%{{opacity:0}}}}
""")
    body = [f'<rect width="{W}" height="{H}" fill="url(#bg)"/>']
    body.append(f'<text x="34" y="52" class="k">REVERSE ENGINEERING</text><text x="34" y="88" class="h">Taking formats apart</text>')
    body.append(f'<text x="{W - 34}" y="52" class="u" text-anchor="end">texture.rttex</text>')
    body.append(f'<text x="{x_off}" y="{y0 - 18}" class="u">OFFSET</text>')
    for c in range(16):
        body.append(f'<text x="{x_hex + c * cw + 9}" y="{y0 - 18}" class="u">{c:X}</text>')
    # field highlights (behind the bytes); each one lights up in its own slot of the loop
    for i, (off, ln, _, _) in enumerate(HEX_FIELDS):
        r, c = divmod(off, 16)
        a, b = i / len(HEX_FIELDS) * 100, (i + 1) / len(HEX_FIELDS) * 100
        name = f"hf{i}"
        css.append(f".{name}{{animation:{name} {loop}s infinite}}@keyframes {name}{{0%,{max(a - .01, 0):.2f}%{{opacity:0}}{a:.2f}%,{b - 1:.2f}%{{opacity:1}}{b:.2f}%,100%{{opacity:0}}}}")
        y = y0 + r * rh - 18
        body.append(
            f'<g class="{name}"><rect x="{x_hex + c * cw - 4}" y="{y}" width="{ln * cw - 2}" height="24" rx="5" fill="{RED}" fill-opacity=".18" stroke="{RED}"/>'
            f'<rect x="{x_asc + c * aw - 2}" y="{y}" width="{ln * aw + 4:.1f}" height="24" rx="4" fill="{RED}" fill-opacity=".18" stroke="{RED}" stroke-opacity=".6"/></g>'
        )
    for r in range(rows):
        y = y0 + r * rh
        body.append(f'<text x="{x_off}" y="{y}" class="off">{r * 16:08X}</text>')
        for c in range(16):
            v = data[r * 16 + c]
            flick = ' class="hx fl"' if r >= 2 and rng.random() < 0.12 else ' class="hx"'
            delay = f' style="animation-delay:-{rng.uniform(0, 3):.2f}s"' if "fl" in flick else ""
            body.append(f'<text x="{x_hex + c * cw}" y="{y}"{flick}{delay}>{v:02X}</text>')
        asc = "".join(chr(b) if 32 <= b < 127 else "." for b in data[r * 16 : r * 16 + 16])
        for c, ch in enumerate(asc):
            body.append(f'<text x="{x_asc + c * aw:.1f}" y="{y}" class="as">{esc(ch)}</text>')
    body.append(f'<g class="scan"><rect x="{x_hex - 8}" y="{y0 - 20}" width="{x_asc + 16 * aw - x_hex + 16:.0f}" height="26" fill="url(#scang)"/></g>')
    # parsed fields panel: each row brightens when its bytes are highlighted, then stays revealed
    px = 806
    body.append(f'<path d="M{px - 22} {y0 - 30} V{y0 + rows * rh - 10}" stroke="{RED}" stroke-opacity=".25" stroke-dasharray="2 6"/>')
    body.append(f'<text x="{px}" y="{y0 - 18}" class="u">PARSED</text>')
    for i, (off, ln, n, v) in enumerate(HEX_FIELDS):
        a = i / len(HEX_FIELDS) * 100
        b = (i + 1) / len(HEX_FIELDS) * 100
        name = f"pf{i}"
        css.append(
            f".{name}{{animation:{name} {loop}s infinite}}"
            f"@keyframes {name}{{0%,{max(a - .01, 0):.2f}%{{opacity:.18}}{a:.2f}%{{opacity:1;transform:translateX(0)}}{b - 1:.2f}%{{opacity:1}}{b:.2f}%,96%{{opacity:.6}}100%{{opacity:.18}}}}"
        )
        y = y0 + i * 34
        body.append(
            f'<g class="{name}"><circle cx="{px - 22}" cy="{y - 4}" r="3.5" fill="{RED}"/>'
            f'<text x="{px}" y="{y - 6}" class="fn">{esc(n)}</text><text x="{px}" y="{y + 10}" class="fv">{esc(v)}</text></g>'
        )
    body.append(f'<rect x="{px}" y="{y0 + len(HEX_FIELDS) * 34 - 8}" width="9" height="15" fill="{RED}" class="cur"/>')
    body.append(frame(W, H))
    svg = f"""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Animated hex dump parsing an RTTEX texture header field by field">
<defs><style>{''.join(css)}</style><clipPath id="f"><rect width="{W}" height="{H}" rx="18"/></clipPath>
<radialGradient id="bg" cx="0%" cy="100%" r="100%"><stop offset="0" stop-color="#22040a"/><stop offset=".6" stop-color="{PANEL}"/><stop offset="1" stop-color="{INK}"/></radialGradient>
<linearGradient id="scang" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{RED}" stop-opacity="0"/><stop offset=".5" stop-color="{RED}" stop-opacity=".1"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></linearGradient></defs>
<g clip-path="url(#f)">{''.join(body)}</g>
</svg>"""
    write(ASSETS / "hex.svg", svg)


# ----------------------------------------------------------------------------- footer
def footer() -> None:
    W, H = 1000, 120
    css = fonts(mono="WAESTA.XYZ · SEE YOU IN THE VOID") + f"""
.s{{{MONO}font-size:12px;fill:{DIM};letter-spacing:5px}}
.w1{{animation:wv 7s linear infinite}} .w2{{animation:wv 11s linear infinite reverse}} .w3{{animation:wv 15s linear infinite}}
@keyframes wv{{to{{transform:translateX(-500px)}}}}
"""

    def wave(y: float, amp: float, op: float, cls: str) -> str:
        d = f"M0 {y}"
        for k in range(0, 3):
            x0 = k * 500
            d += f" C{x0 + 125} {y - amp} {x0 + 125} {y - amp} {x0 + 250} {y} S{x0 + 375} {y + amp} {x0 + 500} {y}"
        return f'<path d="{d} V{H} H0 Z" fill="{RED}" fill-opacity="{op}" class="{cls}"/>'

    svg = f"""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="waesta.xyz">
<defs><style>{css}</style><clipPath id="f"><rect width="{W}" height="{H}" rx="18"/></clipPath></defs>
<g clip-path="url(#f)"><rect width="{W}" height="{H}" fill="{INK}"/>
{wave(78, 10, .12, "w3")}{wave(86, 14, .2, "w2")}{wave(96, 9, .4, "w1")}
<text x="{W / 2}" y="50" class="s" text-anchor="middle">WAESTA.XYZ · SEE YOU IN THE VOID</text>
{frame(W, H)}</g>
</svg>"""
    write(ASSETS / "footer.svg", svg)


# ----------------------------------------------------------------------------- buttons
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
    write(ASSETS / f"btn-{slug}.svg", svg)


if __name__ == "__main__":
    for old in ASSETS.glob("*.svg"):
        old.unlink()
    header()
    stack()
    hexdump()
    footer()
    button("site", "waesta.xyz", '<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15 15 0 0 1 0 20M12 2a15 15 0 0 0 0 20"/>')
