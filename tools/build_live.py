"""Live panel for the profile README: GitHub activity.

Run by .github/workflows/profile.yml every few hours:
    GITHUB_TOKEN=... python tools/build_live.py dist
"""

import datetime as dt
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

from common import DIM, DISPLAY, DISPLAY6, EMBER, INK, MONO, PANEL, RED, RED_DEEP, STAR_CSS, TEXT, UA, compact, esc, fonts, frame, odometer, write

LOGIN = "WaestaCode"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
LANG_SHADES = [RED, "#ff6a5c", "#ffb199", "#c4122a", "#7a0010", "#5b5157"]


def fmt_date(d: dt.date) -> str:
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def get(url: str, data: bytes | None = None, headers: dict | None = None) -> bytes:
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, **(headers or {})})
    return urllib.request.urlopen(req, timeout=30).read()


# ----------------------------------------------------------------------------- GitHub
QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    repositories(ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false, first: 100) {
      totalCount
      nodes { name stargazerCount languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } } }
    }
    contributionsCollection {
      contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } }
    }
  }
}"""


def github() -> dict:
    token = os.environ["GITHUB_TOKEN"]
    body = json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode()
    res = json.loads(get("https://api.github.com/graphql", body, {"Authorization": f"bearer {token}", "Content-Type": "application/json"}))
    if "errors" in res:
        raise SystemExit(res["errors"])
    u = res["data"]["user"]
    repos = u["repositories"]["nodes"]
    langs: dict[str, int] = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    days = [d for w in u["contributionsCollection"]["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    days.sort(key=lambda d: d["date"])
    today = dt.date.today().isoformat()
    days = [d for d in days if d["date"] <= today]
    # Current streak: today may still be empty, so start from yesterday in that case.
    streak = 0
    seq = days[::-1]
    if seq and seq[0]["contributionCount"] == 0:
        seq = seq[1:]
    for d in seq:
        if d["contributionCount"] == 0:
            break
        streak += 1
    longest = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] else 0
        longest = max(longest, run)
    weeks = []
    for i in range(0, len(days), 7):
        weeks.append(sum(d["contributionCount"] for d in days[i : i + 7]))
    return {
        "total": u["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        "streak": streak,
        "longest": longest,
        "repos": u["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in repos),
        "followers": u["followers"]["totalCount"],
        "langs": sorted(langs.items(), key=lambda kv: -kv[1]),
        "weeks": weeks[-12:],
    }


def stats_svg(s: dict, out: Path) -> None:
    W, H = 1000, 400
    tiles = [
        ("CONTRIBUTIONS", s["total"], "last 12 months"),
        ("CURRENT STREAK", s["streak"], f"days · best {s['longest']}"),
        ("PUBLIC REPOS", s["repos"], f"{s['followers']} follower{'' if s['followers'] == 1 else 's'}"),
        ("STARS EARNED", s["stars"], "across all repos"),
    ]
    total_bytes = sum(v for _, v in s["langs"]) or 1
    langs = s["langs"][:6]
    updated = fmt_date(dt.date.today())
    text_all = "".join(t[0] + t[2] for t in tiles) + "".join(n for n, _ in langs) + "GITHUB · LIVELANGUAGESWEEKLY CONTRIBUTIONS · LAST 12 WEEKSupdated% 0123456789.peak"
    css = [fonts(display600="Activity on GitHub", mono=text_all + updated) + STAR_CSS]
    css.append(f"""
.k{{{MONO}font-size:12px;fill:{RED};letter-spacing:3px}}
.h{{{DISPLAY6}font-size:28px;fill:{TEXT}}}
.u{{{MONO}font-size:11px;fill:{DIM};letter-spacing:1px}}
.tl{{{MONO}font-size:11px;fill:{DIM};letter-spacing:2.5px}}
.ts{{{MONO}font-size:11.5px;fill:{DIM}}}
.od{{{MONO}font-size:44px;fill:{TEXT}}}
.ln{{{MONO}font-size:12px;fill:{TEXT}}}
.lp{{{MONO}font-size:12px;fill:{DIM}}}
.bar{{transform-box:fill-box;transform-origin:bottom;animation:grow .9s cubic-bezier(.2,.8,.2,1) both}}
@keyframes grow{{from{{transform:scaleY(0)}}}}
.tile{{animation:fade .8s ease both}}
@keyframes fade{{from{{opacity:0;transform:translateY(10px)}}}}
.live{{animation:live 1.6s ease-in-out infinite}}
@keyframes live{{50%{{opacity:.25}}}}
""")
    body = [f'<rect width="{W}" height="{H}" fill="url(#bg)"/>']
    body.append(f'<circle cx="40" cy="48" r="4" fill="{RED}" class="live"/><text x="52" y="52" class="k">GITHUB · LIVE</text>')
    body.append(f'<text x="34" y="88" class="h">Activity on GitHub</text><text x="{W - 34}" y="52" class="u" text-anchor="end">updated {updated}</text>')
    # tiles
    for i, (label, value, sub) in enumerate(tiles):
        tx = 34 + (i % 2) * 222
        ty = 116 + (i // 2) * 130
        body.append(
            f'<g class="tile" style="animation-delay:{i * 0.12:.2f}s"><rect x="{tx}" y="{ty}" width="210" height="116" rx="14" fill="#ffffff" fill-opacity=".03" stroke="{RED}" stroke-opacity=".22"/>'
            f'<rect x="{tx}" y="{ty + 18}" width="3" height="22" rx="1.5" fill="{RED}"/>'
            f'<text x="{tx + 18}" y="{ty + 34}" class="tl">{label}</text>'
            f'<text x="{tx + 18}" y="{ty + 100}" class="ts">{esc(sub)}</text></g>'
        )
        mk, c = odometer(value, tx + 18, ty + 80, 44, f"t{i}", 0.3 + i * 0.15)
        body.append(mk)
        css.append(c)
    # weekly chart
    gx, gy, gw, gh = 500, 132, 466, 110
    body.append(f'<text x="{gx}" y="{gy - 16}" class="tl">WEEKLY CONTRIBUTIONS · LAST 12 WEEKS</text>')
    weeks = s["weeks"] or [0]
    peak = max(weeks) or 1
    bw = gw / len(weeks)
    for i, v in enumerate(weeks):
        h = max(2.0, v / peak * gh)
        body.append(
            f'<rect x="{gx + i * bw + 1.5:.1f}" y="{gy + gh - h:.1f}" width="{bw - 3:.1f}" height="{h:.1f}" rx="2" '
            f'fill="url(#barg)" class="bar" style="animation-delay:{0.4 + i * 0.03:.2f}s"/>'
        )
    body.append(f'<path d="M{gx} {gy + gh + .5} H{gx + gw}" stroke="{RED}" stroke-opacity=".35"/>')
    body.append(f'<text x="{gx + gw}" y="{gy - 16}" class="u" text-anchor="end">peak {peak}</text>')
    # languages
    ly = 290
    body.append(f'<text x="{gx}" y="{ly}" class="tl">LANGUAGES</text>')
    x = gx
    segs = []
    for i, (name, size) in enumerate(langs):
        w = size / total_bytes * gw
        segs.append(f'<rect x="{x:.1f}" y="{ly + 14}" width="{max(w, 1):.1f}" height="12" fill="{LANG_SHADES[i]}"/>')
        x += w
    body.append(
        f'<clipPath id="lc"><rect x="{gx}" y="{ly + 14}" width="0" height="12" rx="6">'
        f'<animate attributeName="width" from="0" to="{gw}" dur="1.4s" begin="0.6s" fill="freeze" calcMode="spline" keySplines=".2 .8 .2 1" keyTimes="0;1"/></rect></clipPath>'
        f'<rect x="{gx}" y="{ly + 14}" width="{gw}" height="12" rx="6" fill="#ffffff" fill-opacity=".06"/>'
        f'<g clip-path="url(#lc)">{"".join(segs)}</g>'
    )
    for i, (name, size) in enumerate(langs):
        col = i % 3
        row = i // 3
        lx = gx + col * (gw / 3)
        yy = ly + 52 + row * 24
        pct = size / total_bytes * 100
        body.append(
            f'<circle cx="{lx + 5}" cy="{yy - 4}" r="5" fill="{LANG_SHADES[i]}"/><text x="{lx + 16}" y="{yy}" class="ln">{esc(name)}</text>'
            f'<text x="{lx + gw / 3 - 14:.1f}" y="{yy}" class="lp" text-anchor="end">{pct:.1f}%</text>'
        )
    body.append(frame(W, H))
    svg = f"""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="GitHub: {s['total']} contributions in the last year, {s['streak']} day streak, {s['repos']} public repos, {s['stars']} stars">
<defs><style>{''.join(css)}</style><clipPath id="f"><rect width="{W}" height="{H}" rx="18"/></clipPath>
<radialGradient id="bg" cx="100%" cy="0%" r="100%"><stop offset="0" stop-color="#26040a"/><stop offset=".6" stop-color="{PANEL}"/><stop offset="1" stop-color="{INK}"/></radialGradient>
<linearGradient id="barg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{EMBER}"/><stop offset=".35" stop-color="{RED}"/><stop offset="1" stop-color="{RED_DEEP}"/></linearGradient></defs>
<g clip-path="url(#f)">{''.join(body)}</g>
</svg>"""
    write(out / "stats.svg", svg)


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "dist")
    stats_svg(github(), out)
