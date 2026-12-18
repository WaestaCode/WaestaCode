"""Live panels for the profile README: GitHub activity and the latest YouTube uploads.

Run by .github/workflows/profile.yml every few hours:
    GITHUB_TOKEN=... python tools/build_live.py dist
"""

import base64
import datetime as dt
import json
import os
import re
import sys
import urllib.request
from html import unescape
from pathlib import Path

from common import DIM, DISPLAY, DISPLAY6, EMBER, INK, MONO, PANEL, RED, RED_DEEP, STAR_CSS, TEXT, UA, compact, esc, fonts, frame, odometer, write

LOGIN = "WaestaCode"
CHANNEL = "UCXCKpYsvLuRVYibq5bHKOYw"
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


# ----------------------------------------------------------------------------- YouTube
def clean_title(t: str) -> str:
    t = unescape(t)
    t = "".join(ch for ch in t if ord(ch) < 0x2190 or 0x2190 <= ord(ch) < 0x2300)  # drop emoji and pictographs
    t = re.sub(r"(\s*#\S+)+\s*$", "", t)  # trailing hashtags
    return re.sub(r"\s+", " ", t).strip()


def wrap(t: str, n: int, lines: int = 2) -> list[str]:
    words, out, cur = t.split(), [], ""
    for w in words:
        if len(cur) + len(w) + (1 if cur else 0) <= n:
            cur = f"{cur} {w}".strip()
        else:
            out.append(cur)
            cur = w
    out.append(cur)
    if len(out) > lines:
        out = out[:lines]
        out[-1] = out[-1][: n - 1].rstrip() + "…"
    return out


def youtube() -> list[dict]:
    xml = get(f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL}").decode()
    vids = []
    for e in re.findall(r"<entry>(.*?)</entry>", xml, re.S)[:3]:
        vid = re.search(r"<yt:videoId>(.*?)<", e).group(1)
        thumb = get(f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg")
        vids.append(
            {
                "title": clean_title(re.search(r"<title>(.*?)</title>", e).group(1)),
                "views": int(re.search(r'views="(\d+)"', e).group(1)),
                "date": dt.date.fromisoformat(re.search(r"<published>(.*?)<", e).group(1)[:10]),
                "thumb": base64.b64encode(thumb).decode(),
            }
        )
    return vids


def videos_svg(vids: list[dict], out: Path) -> None:
    W, H = 1000, 384
    cw, gap = 300, 16
    th = round(cw * 9 / 16)
    titles = [wrap(v["title"], 33) for v in vids]
    metas = [f"{compact(v['views'])} views · {fmt_date(v['date'])}" for v in vids]
    text_all = "".join("".join(t) for t in titles) + "".join(metas)
    css = fonts(display600="Latest uploads" + text_all, mono="YOUTUBE · @WAESTAANEWyoutube.com/@Waestaa" + "".join(metas)) + f"""
.k{{{MONO}font-size:12px;fill:{RED};letter-spacing:3px}}
.h{{{DISPLAY6}font-size:28px;fill:{TEXT}}}
.u{{{MONO}font-size:11px;fill:{DIM};letter-spacing:1px}}
.vt{{{DISPLAY6}font-size:15.5px;fill:{TEXT}}}
.vm{{{MONO}font-size:11.5px;fill:{DIM}}}
.nw{{{MONO}font-size:10px;fill:#fff;letter-spacing:2px}}
.card{{animation:fade .9s cubic-bezier(.16,1,.3,1) both}}
@keyframes fade{{from{{opacity:0;transform:translateY(14px)}}}}
.ring{{transform-box:fill-box;transform-origin:center;animation:ring 2s ease-out infinite}}
@keyframes ring{{from{{transform:scale(1);opacity:.8}}to{{transform:scale(1.9);opacity:0}}}}
.pan{{animation:pan 12s ease-in-out infinite alternate}}
@keyframes pan{{to{{transform:scale(1.08) translate(-8px,-4px)}}}}
"""
    body = [f'<rect width="{W}" height="{H}" fill="url(#bg)"/>']
    body.append(f'<text x="34" y="52" class="k">YOUTUBE · @WAESTAA</text><text x="34" y="88" class="h">Latest uploads</text>')
    body.append(f'<text x="{W - 34}" y="52" class="u" text-anchor="end">youtube.com/@Waestaa</text>')
    defs = []
    for i, v in enumerate(vids):
        x = 34 + i * (cw + gap)
        y = 112
        defs.append(f'<clipPath id="th{i}"><rect x="{x}" y="{y}" width="{cw}" height="{th}" rx="12"/></clipPath>')
        g = [f'<g class="card" style="animation-delay:{0.15 + i * 0.15:.2f}s">']
        g.append(
            f'<g clip-path="url(#th{i})"><g class="pan" style="transform-origin:{x + cw / 2}px {y + th / 2}px">'
            f'<image href="data:image/jpeg;base64,{v["thumb"]}" x="{x}" y="{y}" width="{cw}" height="{th}" preserveAspectRatio="xMidYMid slice"/></g>'
            f'<rect x="{x}" y="{y}" width="{cw}" height="{th}" fill="url(#shade)"/></g>'
            f'<rect x="{x + .5}" y="{y + .5}" width="{cw - 1}" height="{th - 1}" rx="11.5" fill="none" stroke="#fff" stroke-opacity=".12"/>'
        )
        px, py = x + cw / 2, y + th / 2
        g.append(
            f'<circle cx="{px}" cy="{py}" r="22" fill="none" stroke="{RED}" stroke-width="2" class="ring" style="animation-delay:{i * 0.5:.1f}s"/>'
            f'<circle cx="{px}" cy="{py}" r="22" fill="{RED}" fill-opacity=".92"/><path d="M{px - 6} {py - 9} L{px + 10} {py} L{px - 6} {py + 9} Z" fill="#fff"/>'
        )
        if i == 0:
            g.append(f'<rect x="{x + 12}" y="{y + 12}" width="46" height="20" rx="10" fill="{RED}"/><text x="{x + 35}" y="{y + 26}" class="nw" text-anchor="middle">NEW</text>')
        for k, line in enumerate(titles[i]):
            g.append(f'<text x="{x + 2}" y="{y + th + 30 + k * 21}" class="vt">{esc(line)}</text>')
        g.append(f'<text x="{x + 2}" y="{y + th + 82}" class="vm">{esc(metas[i])}</text></g>')
        body.append("".join(g))
    body.append(frame(W, H))
    svg = f"""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Latest YouTube uploads: {esc('; '.join(v['title'] for v in vids))}">
<defs><style>{css}</style><clipPath id="f"><rect width="{W}" height="{H}" rx="18"/></clipPath>{''.join(defs)}
<radialGradient id="bg" cx="0%" cy="0%" r="100%"><stop offset="0" stop-color="#26040a"/><stop offset=".6" stop-color="{PANEL}"/><stop offset="1" stop-color="{INK}"/></radialGradient>
<linearGradient id="shade" x1="0" y1="0" x2="0" y2="1"><stop offset=".45" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".55"/></linearGradient></defs>
<g clip-path="url(#f)">{''.join(body)}</g>
</svg>"""
    write(out / "videos.svg", svg)


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "dist")
    stats_svg(github(), out)
    videos_svg(youtube(), out)
