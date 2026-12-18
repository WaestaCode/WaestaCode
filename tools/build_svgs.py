"""Static ASCII-animated SVGs for the WaestaCode profile README.

Run:  python tools/build_svgs.py
Everything is drawn with plain ASCII characters on a fixed monospace grid (see common.term).
The live panel (GitHub stats + contribution map) is built by tools/build_live.py in the workflow.
"""

import math
import random

import asciihole as hole
from common import (
    ASCII, ASSETS_DIR, CW, EMBER, LH, MONO, RED, RED_DEEP, TEXT, font_face, gx, gy, t, term, typed, write,
)

ASSETS = ASSETS_DIR


def frame_css(n: int, dur: float, name: str = "fr") -> str:
    """CSS that shows exactly one of n stacked frames at a time."""
    pct = 100 / n
    return (
        f".{name}{{opacity:0;animation:{name} {dur}s steps(1,end) infinite}}"
        f"@keyframes {name}{{0%{{opacity:1}}{pct:.4f}%,100%{{opacity:0}}}}"
    )


def frame_delay(i: int, n: int, dur: float) -> str:
    return f' style="animation-delay:{i * dur / n - dur:.3f}s"'


def grid_lines(rows: list[str], col0: int, row0: int, cls: str = "") -> str:
    """Emit non-empty rows of a char grid, trimmed, as positioned <text> lines."""
    out = []
    for r, line in enumerate(rows):
        s = line.rstrip()
        if s.strip():
            lead = len(s) - len(s.lstrip())
            out.append(t(col0 + lead, row0 + r, s.strip(), cls))
    return "".join(out)


# ----------------------------------------------------------------------------- header
BIG = {  # FIGlet "Big" letters
    "W": ["__          __", "\\ \\        / /", " \\ \\  /\\  / / ", "  \\ \\/  \\/ /  ", "   \\  /\\  /   ", "    \\/  \\/    "],
    "A": ["          ", "    /\\    ", "   /  \\   ", "  / /\\ \\  ", " / ____ \\ ", "/_/    \\_\\"],
    "E": [" ______ ", "|  ____|", "| |__   ", "|  __|  ", "| |____ ", "|______|"],
    "S": ["  _____ ", " / ____|", "| (___  ", " \\___ \\ ", " ____) |", "|_____/ "],
    "T": [" _______ ", "|__   __|", "   | |   ", "   | |   ", "   | |   ", "   |_|   "],
}
BANNER = ["".join(BIG[ch][r] for ch in "WAESTA") for r in range(6)]


def header() -> None:
    cols, rows = 145, 33
    n, dur = 48, 8.0
    # black hole region
    hc0, hr0, hw, hh = 56, 1, 88, 31
    hcol, hrow = 102, 18
    grid = hole.trace(hw, hh, cell_aspect=LH / CW, fov=1.95, elev=0.17, ss=3, cx=(hcol - hc0) / hw, cy=(hrow - hr0) / hh)
    vals = hole.frames(grid, n)
    bc0, br0 = 4, 4
    bw = max(len(x) for x in BANNER)

    def text_zone(r: int, c: int) -> bool:
        return (br0 - 1 <= r <= br0 + 8 and c < bc0 + bw + 2) or (r >= 13 and c < 58)

    frames_svg = []
    for f in range(n):
        hl = []
        for r in range(hh):
            hl.append("".join(" " if text_zone(hr0 + r, hc0 + c) else hole.to_char(vals[f][r][c]) for c in range(hw)))
        frames_svg.append(
            f'<g class="fr"{frame_delay(f, n, dur)}>'
            f'<g fill="url(#hg)">{grid_lines(hl, hc0, hr0, "hz")}</g></g>'
        )
    banner = f'<g fill="url(#bng)" filter="url(#bglow)">{grid_lines(BANNER, bc0, br0, "hz")}</g>'

    # stars where the hole never lights up
    rng = random.Random(4)
    peak = [[max(vals[f][r][c] for f in range(0, n, 6)) for c in range(hw)] for r in range(hh)]
    st = []
    for _ in range(150):
        r, c = rng.randrange(1, rows - 1), rng.randrange(2, cols - 2)
        if text_zone(r, c):
            continue
        if hc0 <= c < hc0 + hw and hr0 <= r < hr0 + hh and peak[r - hr0][c - hc0] > 0.02:
            continue
        ch = rng.choice(".....'`+*")
        st.append(t(c, r, ch, "st", f' style="animation-delay:-{rng.uniform(0, 5):.2f}s;animation-duration:{rng.uniform(2.5, 6):.1f}s"'))

    # typed roles cycling on one line
    roles = ["backend systems & developer tools", "taking binary formats apart", "c++ / rust / typescript", "shipping one project a week"]
    cyc = 4.5 * len(roles)
    role_svg = [t(3, 14, ">", "r")]
    for i, s in enumerate(roles):
        k = len(s)
        values, times = ["0"], ["0"]
        for j in range(1, k + 1):
            values.append(f"{j * CW:.1f}")
            times.append(f"{j * 1.4 / k / cyc:.4f}")
        values += ["0", "0"]
        times += [f"{4.2 / cyc:.4f}", "1"]
        cid = f"role{i}"
        role_svg.append(
            f'<clipPath id="{cid}"><rect x="{gx(5):.1f}" y="{gy(14) - LH:.1f}" width="0" height="{LH + 4}">'
            f'<animate attributeName="width" values="{";".join(values)}" keyTimes="{";".join(times)}" calcMode="discrete" '
            f'dur="{cyc}s" begin="{i * 4.5}s" repeatCount="indefinite"/></rect></clipPath>' + t(5, 14, s, "w", f' clip-path="url(#{cid})"')
        )
    info = [
        ("status", "online", "r"),
        ("focus", "reverse engineering / tooling", ""),
        ("langs", "c++  rust  typescript  c#", ""),
        ("site", "waesta.xyz", "e"),
    ]
    info_svg = []
    for i, (k, v, cls) in enumerate(info):
        r = 17 + i * 2
        info_svg.append(t(3, r, "::", "k") + t(6, r, k, "d") + typed(16, r, v, cls, 0.6 + i * 0.5))
    info_svg.append(t(23, 17, "*", "r cur"))
    spin = "".join(
        f'<text x="{gx(4):.1f}" y="{gy(28):.1f}" class="r sp" style="animation-delay:{i * 0.15 - 0.6:.2f}s">{esc_ch(ch)}</text>' for i, ch in enumerate("|/-\\")
    )
    rays = hw * hh * 9
    foot = t(3, 28, "[ ]", "k") + spin + t(8, 28, f"raytracing {rays:,} photons :: schwarzschild", "d")

    css = (
        frame_css(n, dur)
        + ".st{fill:#c9c1c5;animation:tw ease-in-out infinite}@keyframes tw{0%,100%{opacity:.12}50%{opacity:.8}}"
        + ".sp{opacity:0;animation:sp .6s steps(1,end) infinite}@keyframes sp{0%{opacity:1}25%,100%{opacity:0}}"
        + ".hz{fill:inherit}"
    )
    hx, hy = gx(hcol), gy(hrow) - 4
    defs = (
        f'<radialGradient id="hg" gradientUnits="userSpaceOnUse" cx="{hx:.0f}" cy="{hy:.0f}" r="330">'
        f'<stop offset="0" stop-color="#fff6f2"/><stop offset=".2" stop-color="#ffd2c7"/><stop offset=".38" stop-color="#ff6a5c"/>'
        f'<stop offset=".62" stop-color="{RED}"/><stop offset="1" stop-color="{RED_DEEP}"/></radialGradient>'
        f'<linearGradient id="bng" gradientUnits="userSpaceOnUse" x1="{gx(bc0):.0f}" x2="{gx(bc0 + bw):.0f}" y1="0" y2="0" spreadMethod="repeat">'
        f'<stop offset="0" stop-color="#ffffff"/><stop offset=".35" stop-color="#ffd6d1"/><stop offset=".5" stop-color="{RED}"/><stop offset=".65" stop-color="#ffd6d1"/><stop offset="1" stop-color="#ffffff"/>'
        f'<animateTransform attributeName="gradientTransform" type="translate" values="-{bw * CW:.0f} 0;{bw * CW:.0f} 0" dur="5s" repeatCount="indefinite"/></linearGradient>'
        f'<filter id="bglow" x="-5%" y="-30%" width="110%" height="160%"><feGaussianBlur stdDeviation="2.5" result="b"/><feColorMatrix in="b" values="0 0 0 0 1  0 0 0 0 .17  0 0 0 0 .24  0 0 0 .8 0"/><feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
        f'<radialGradient id="glow" gradientUnits="userSpaceOnUse" cx="{hx:.0f}" cy="{hy:.0f}" r="300"><stop offset="0" stop-color="{RED}" stop-opacity=".16"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></radialGradient>'
    )
    body = (
        f"<defs>{defs}</defs><rect width='1000' height='600' fill='url(#glow)'/>"
        + "".join(st) + "".join(frames_svg) + banner + "".join(role_svg) + "".join(info_svg) + foot
    )
    write(ASSETS / "header.svg", term(cols, rows, "waesta@void: ~", body, css, "WAESTA: an ASCII black hole, raytraced", right="ascii raytracer"))


def esc_ch(ch: str) -> str:
    return {"<": "&lt;", ">": "&gt;", "&": "&amp;"}.get(ch, ch)


# ----------------------------------------------------------------------------- stack orbit
STACK = [
    (0, "rust"), (0, "c++"), (0, "typescript"), (0, "c#"), (0, "python"),
    (1, "node.js"), (1, "nestjs"), (1, "postgres"), (1, "redis"), (1, "docker"),
    (2, "next.js"), (2, "react"), (2, "tailwind"), (2, "webgl"), (2, "gh-actions"), (2, "dear imgui"),
]
RINGS = [("languages", 26, 30), ("backend", 46, 45), ("frontend / tooling", 66, 60)]


def stack() -> None:
    cols, rows = 145, 31
    ccol, crow = 72, 16
    ratio = 0.36  # ellipse squash in real pixels
    steps = 120
    body = []
    back, front = {}, {}
    for i, (_, rx, _) in enumerate(RINGS):
        ry = rx * CW * ratio / LH
        for k in range(1440):
            a = k / 1440 * 2 * math.pi
            c, r = round(ccol + rx * math.cos(a)), round(crow + ry * math.sin(a))
            (back if math.sin(a) < 0 else front)[(r, c)] = "."
    mh_w, mh_h = 36, 11
    g = hole.trace(mh_w, mh_h, cell_aspect=LH / CW, fov=1.9, elev=0.2, ss=3)
    n, dur = 24, 6.0
    mv = hole.frames(g, n)
    hc0, hr0 = ccol - mh_w // 2, crow - mh_h // 2
    peak = [[max(mv[f][r][c] for f in range(0, n, 4)) for c in range(mh_w)] for r in range(mh_h)]

    def covered(r: int, c: int) -> bool:
        return hr0 <= r < hr0 + mh_h and hc0 <= c < hc0 + mh_w and (peak[r - hr0][c - hc0] > 0.03 or abs(c - ccol) < 6)

    for layer, cls in ((back, "rb"), (front, "rf")):
        rl = [[" "] * cols for _ in range(rows)]
        for (r, c), ch in layer.items():
            if 1 <= r < rows - 1 and 1 <= c < cols - 1 and not covered(r, c):
                rl[r][c] = ch
        body.append(f'<g class="{cls}">{grid_lines(["".join(x) for x in rl], 0, 0)}</g>')
    fr = []
    for f in range(n):
        lines = ["".join(hole.to_char(v) for v in row) for row in mv[f]]
        fr.append(f'<g class="fr"{frame_delay(f, n, dur)} fill="url(#mg)">{grid_lines(lines, hc0, hr0, "hz")}</g>')
    body.append("".join(fr))
    for ring in range(3):
        items = [s for s in STACK if s[0] == ring]
        rx = RINGS[ring][1]
        ry = rx * CW * ratio / LH
        period = RINGS[ring][2]
        for j, (_, name) in enumerate(items):
            label = f"[ {name} ]"
            phase = j / len(items) + ring * 0.13
            pos, ops = [], []
            for k in range(steps):
                a = 2 * math.pi * (phase + k / steps)
                c = round(ccol + rx * math.cos(a) - len(label) / 2)
                r = round(crow + ry * math.sin(a))
                pos.append(f"{c * CW:.1f} {r * LH:.1f}")
                behind = math.sin(a) < 0 and abs(math.cos(a)) * rx < mh_w / 2 + len(label) / 2 and abs(r - crow) <= mh_h // 2
                ops.append("0" if behind else ("0.45" if math.sin(a) < 0 else "1"))
            cls = "lf" if ring == 0 else "lm" if ring == 1 else "lo"
            body.append(
                f'<g><animateTransform attributeName="transform" type="translate" calcMode="discrete" dur="{period}s" repeatCount="indefinite" values="{";".join(pos)}"/>'
                f'<animate attributeName="opacity" calcMode="discrete" dur="{period}s" repeatCount="indefinite" values="{";".join(ops)}"/>'
                + t(0, 0, label, cls) + "</g>"
            )
    body.append(t(3, 2, "$ ls ~/stack --orbit", "d"))
    for i, (name, _, _) in enumerate(RINGS):
        body.append(t(cols - 26, 2 + i, "[#]", ["lf", "lm", "lo"][i]) + t(cols - 22, 2 + i, name, "d"))
    css = frame_css(n, dur) + f".hz{{fill:inherit}}.rb text{{fill:{RED};fill-opacity:.22}}.rf text{{fill:{RED};fill-opacity:.55}}.lf{{fill:#fff}}.lm{{fill:{EMBER}}}.lo{{fill:{RED}}}"
    defs = (
        f'<defs><radialGradient id="mg" gradientUnits="userSpaceOnUse" cx="{gx(ccol):.0f}" cy="{gy(crow) - 4:.0f}" r="90">'
        f'<stop offset="0" stop-color="#fff6f2"/><stop offset=".4" stop-color="#ff6a5c"/><stop offset="1" stop-color="{RED}"/></radialGradient></defs>'
    )
    label = "Tech stack: " + ", ".join(nm for _, nm in STACK)
    write(ASSETS / "stack.svg", term(cols, rows, "stack", defs + "".join(body), css, label, right=f"{len(STACK)} tools in orbit"))


# ----------------------------------------------------------------------------- hex dump
HEX_FIELDS = [
    # (offset, length, name, decoded value)
    (0x00, 6, "magic", '"RTTXTR"'),
    (0x06, 2, "version", "1"),
    (0x08, 4, "height", "256 px"),
    (0x0C, 4, "width", "256 px"),
    (0x10, 4, "format", "GL_UNSIGNED_BYTE"),
    (0x1C, 1, "has_alpha", "true"),
]


def hexdump() -> None:
    cols, rows = 145, 18
    rng = random.Random(11)
    data = bytearray(b"RTTXTR" + bytes([1, 0]) + (256).to_bytes(4, "little") * 2 + (5121).to_bytes(4, "little")
                     + (256).to_bytes(4, "little") * 2 + bytes([1, 0, 0, 0]))
    data += bytes(rng.randrange(256) for _ in range(16 * 8 - len(data)))
    loop = len(HEX_FIELDS) * 1.8
    r0, c0 = 5, 3

    def bcol(c: int) -> int:
        return c0 + 10 + c * 3 + (1 if c >= 8 else 0)

    def acol(c: int) -> int:
        return c0 + 61 + c

    cmd = "$ hexdump -C texture.rttex | rtparse"
    body = [t(3, 2, cmd, "d"), t(3 + len(cmd) + 1, 2, "_", "r cur")]
    css = [f".hl{{fill:{RED};fill-opacity:.2;stroke:{RED};stroke-opacity:.8}}"]
    for i, (off, ln, _, _) in enumerate(HEX_FIELDS):
        r, c = divmod(off, 16)
        a, b = i / len(HEX_FIELDS) * 100, (i + 1) / len(HEX_FIELDS) * 100
        nm = f"h{i}"
        css.append(f".{nm}{{opacity:0;animation:{nm} {loop}s infinite steps(1,end)}}@keyframes {nm}{{{a:.3f}%{{opacity:1}}{b:.3f}%,100%{{opacity:0}}}}")
        x0, x1 = gx(bcol(c)) - 3, gx(bcol(c + ln - 1) + 2) + 3
        body.append(
            f'<g class="{nm}"><rect class="hl" x="{x0:.1f}" y="{gy(r0 + r) - 11:.1f}" width="{x1 - x0:.1f}" height="15" rx="2"/>'
            f'<rect class="hl" x="{gx(acol(c)) - 2:.1f}" y="{gy(r0 + r) - 11:.1f}" width="{ln * CW + 4:.1f}" height="15" rx="2"/></g>'
        )
    for r in range(8):
        chunk = data[r * 16 : r * 16 + 16]
        hx = " ".join(f"{b:02x}" for b in chunk[:8]) + "  " + " ".join(f"{b:02x}" for b in chunk[8:])
        asc = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        body.append(t(c0, r0 + r, f"{r * 16:08x}", "k") + t(c0 + 10, r0 + r, hx) + t(c0 + 60, r0 + r, f"|{asc}|", "d"))
    pc = 92
    body.append(t(pc, 4, "rtparse v0.3", "r"))
    for i, (off, _, nm, v) in enumerate(HEX_FIELDS):
        a, b = i / len(HEX_FIELDS) * 100, (i + 1) / len(HEX_FIELDS) * 100
        cn = f"p{i}"
        css.append(f".{cn}{{animation:{cn} {loop}s infinite steps(1,end)}}@keyframes {cn}{{0%{{opacity:.3}}{a:.3f}%{{opacity:1}}{b:.3f}%,100%{{opacity:.3}}}}")
        r = 6 + i
        body.append(f'<g class="{cn}">' + t(pc, r, f"0x{off:02x}", "k") + t(pc + 6, r, nm, "d") + t(pc + 17, r, "=", "r") + t(pc + 19, r, v, "w") + "</g>")
    for r in range(4, 13):
        body.append(t(pc - 3, r, "|", "k"))
    body.append(t(3, 15, "ok :: 6 fields :: 32 byte header :: 256x256 rgba", "d"))
    write(
        ASSETS / "hex.svg",
        term(cols, rows, "reverse engineering", "".join(body), "".join(css), "Animated hexdump parsing an RTTEX texture header field by field", right="texture.rttex"),
    )


# ----------------------------------------------------------------------------- footer
def footer() -> None:
    cols, rows = 145, 7
    unit = "._.-~'^'~-."
    pat = unit * 30
    body = [f'<defs><clipPath id="fc"><rect x="{gx(1):.1f}" y="0" width="{gx(cols - 1) - gx(1):.1f}" height="200"/></clipPath></defs>']
    css = []
    for i, (cls, sp) in enumerate([("k", 0.18), ("b", 0.12), ("r", 0.09)]):
        nm = f"wv{i}"
        period = len(unit)
        css.append(
            f".{nm}{{animation:{nm} {sp * period:.2f}s steps({period}) infinite{' reverse' if i == 1 else ''}}}"
            f"@keyframes {nm}{{to{{transform:translateX(-{period * CW:.1f}px)}}}}"
        )
        body.append(f'<g clip-path="url(#fc)"><g class="{nm}">{t(1 + i * 3, 3 + i, pat[: cols + 14], cls)}</g></g>')
    msg = "waesta.xyz :: see you in the void"
    body.append(t((cols - len(msg)) // 2, 1.4, msg, "d"))
    write(ASSETS / "footer.svg", term(cols, rows, "exit", "".join(body), "".join(css), "waesta.xyz"))


# ----------------------------------------------------------------------------- button
def button() -> None:
    W, H = 230, 44
    css = font_face("JetBrains Mono", 500, ASCII, "WMono") + f"text{{{MONO}font-size:14px;white-space:pre}}.cur{{animation:c 1s steps(1) infinite}}@keyframes c{{50%{{opacity:0}}}}"
    svg = f"""
<svg xmlns="http://www.w3.org/2000/svg" xml:space="preserve" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="waesta.xyz">
<defs><style>{css}</style></defs>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="6" fill="#09090b" stroke="{RED}" stroke-opacity=".6"/>
<text x="16" y="27" fill="{RED}">&gt;</text><text x="34" y="27" fill="{TEXT}">open waesta.xyz</text><text x="{34 + 15 * 8.4:.1f}" y="27" fill="{RED}" class="cur">_</text>
</svg>"""
    write(ASSETS / "btn-site.svg", svg)


if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    for old in ASSETS.glob("*.svg"):
        old.unlink()
    header()
    stack()
    hexdump()
    footer()
    button()
