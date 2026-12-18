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

import random

from common import CW, LH, RED, UA, gx, gy, t, term, typed, write

LOGIN = "WaestaCode"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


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
    cal = [[d["contributionCount"] for d in w["contributionDays"]] for w in u["contributionsCollection"]["contributionCalendar"]["weeks"]]
    return {
        "total": u["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        "streak": streak,
        "longest": longest,
        "repos": u["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in repos),
        "followers": u["followers"]["totalCount"],
        "langs": sorted(langs.items(), key=lambda kv: -kv[1]),
        "calendar": cal[-53:],
        "active": sum(1 for d in days if d["contributionCount"]),
    }


def scramble(col: float, row: int, final: str, cls: str, begin: float, rng: random.Random, k: int = 9, step: float = 0.07) -> str:
    """A value that flickers through random digits before settling (discrete SMIL)."""
    out = []
    total = (k + 1) * step
    for i in range(k):
        fake = "".join(rng.choice("0123456789") if ch.isdigit() else ch for ch in final)
        out.append(
            f'<g opacity="0"><animate attributeName="opacity" values="0;1;0" keyTimes="0;{i / (k + 1):.4f};{(i + 1) / (k + 1):.4f}" '
            f'calcMode="discrete" dur="{total:.2f}s" begin="{begin:.2f}s" fill="freeze"/>{t(col, row, fake, "k")}</g>'
        )
    out.append(
        f'<g opacity="0"><animate attributeName="opacity" values="0;1" keyTimes="0;{k / (k + 1):.4f}" calcMode="discrete" '
        f'dur="{total:.2f}s" begin="{begin:.2f}s" fill="freeze"/>{t(col, row, final, cls)}</g>'
    )
    return "".join(out)


def bar(col: float, row: int, width: int, frac: float, begin: float, uid: str) -> str:
    n = max(1, round(width * frac)) if frac > 0 else 0
    vals = ";".join(f"{j * CW:.1f}" for j in range(n + 1))
    times = ";".join(f"{j / (n + 1):.4f}" for j in range(n + 1))
    return (
        t(col, row, "[", "k") + t(col + 1, row, "-" * width, "k") + t(col + 1 + width, row, "]", "k")
        + f'<clipPath id="{uid}"><rect x="{gx(col + 1):.1f}" y="{gy(row) - LH:.1f}" width="0" height="{LH + 4}">'
        f'<animate attributeName="width" values="{vals}" keyTimes="{times}" calcMode="discrete" dur="{0.04 * (n + 1):.2f}s" begin="{begin:.2f}s" fill="freeze"/></rect></clipPath>'
        + f'<rect x="{gx(col + 1):.1f}" y="{gy(row) - 10:.1f}" width="{n * CW:.1f}" height="13" fill="#09090b" clip-path="url(#{uid})"/>'
        + t(col + 1, row, "#" * n, "r", f' clip-path="url(#{uid})"')
    )


def stats_svg(s: dict, out: Path) -> None:
    cols, rows = 145, 21
    rng = random.Random(1)
    updated = fmt_date(dt.date.today())
    body = []
    cmd = f"$ gh api graphql -f login={LOGIN}"
    body.append(typed(3, 2, cmd, "d", 0.1, cps=40) + t(3 + len(cmd) + 1, 2, "_", "r cur"))
    body.append(t(cols - 4 - len(f"updated {updated}"), 2, f"updated {updated}", "k"))
    # key numbers
    tiles = [
        ("contributions", f"{s['total']}", "last 12 months"),
        ("streak", f"{s['streak']} day{'' if s['streak'] == 1 else 's'}", f"best {s['longest']}"),
        ("repos", f"{s['repos']}", f"{s['followers']} follower{'' if s['followers'] == 1 else 's'}"),
        ("stars", f"{s['stars']}", "across all repos"),
    ]
    for i, (k, v, sub) in enumerate(tiles):
        r = 4 + i * 2
        body.append(t(3, r, "::", "r") + t(6, r, k, "d") + scramble(21, r, v, "w", 0.9 + i * 0.18, rng) + t(32, r, sub, "k"))
    # languages
    total = sum(v for _, v in s["langs"]) or 1
    body.append(t(3, 13, "languages", "k"))
    for i, (name, size) in enumerate(s["langs"][:5]):
        r = 14 + i
        frac = size / total
        body.append(t(3, r, name.lower(), "d") + bar(16, r, 36, frac, 1.6 + i * 0.12, f"lb{i}") + t(56, r, f"{frac * 100:5.1f}%", "w"))
    # contribution map, one column per week
    cal = s["calendar"]
    c0, r0 = 80, 5
    body.append(t(74, 4 - 0, "contributions :: last 12 months", "k"))
    peak = max((v for w in cal for v in w), default=0) or 1
    levels = [[0 if v == 0 else min(4, 1 + int(4 * v / (peak + 1))) for v in w] for w in cal]
    chars = ".:*#@"
    for lv in range(5):
        lines = []
        for d in range(7):
            line = "".join(chars[lv] if d < len(levels[w]) and levels[w][d] == lv else " " for w in range(len(levels)))
            lines.append(line)
        for d, line in enumerate(lines):
            if line.strip():
                lead = len(line) - len(line.lstrip())
                body.append(t(c0 + lead, r0 + d, line.strip(), f"l{lv}"))
    for d, nm in ((0, "sun"), (2, "tue"), (4, "thu"), (6, "sat")):
        body.append(t(74, r0 + d, nm, "k"))
    # month labels
    today = dt.date.today()
    start = today - dt.timedelta(days=today.weekday() + 1 + 7 * (len(cal) - 1))
    last = -9
    for w in range(len(cal)):
        day = start + dt.timedelta(days=7 * w)
        if day.day <= 7 and w - last >= 4:
            body.append(t(c0 + w, r0 + 8, MONTHS[day.month - 1].lower(), "k"))
            last = w
    # reveal sweep, then a scanner column that keeps running across the map
    n = len(cal)
    vals = ";".join(f"{j * CW:.1f}" for j in range(n + 1))
    times = ";".join(f"{j / (n + 1):.4f}" for j in range(n + 1))
    body.insert(0, f'<defs><clipPath id="rv"><rect x="{gx(c0):.1f}" y="0" width="0" height="999"><animate attributeName="width" values="{vals}" keyTimes="{times}" calcMode="discrete" dur="1.6s" begin="0.4s" fill="freeze"/></rect></clipPath></defs>')
    map_start = len(body)
    scan_pos = ";".join(f"{gx(c0 + j) - 1:.1f}" for j in range(n))
    scan = (
        f'<rect y="{gy(r0) - 11:.1f}" width="{CW + 2:.1f}" height="{7 * LH + 2}" fill="{RED}" fill-opacity=".22">'
        f'<animate attributeName="x" values="{scan_pos}" calcMode="discrete" dur="{n * 0.12:.2f}s" begin="2s" repeatCount="indefinite"/></rect>'
    )
    active = s["active"]
    foot = (
        t(c0, r0 + 10, "less", "k") + t(c0 + 5, r0 + 10, ".", "l0") + t(c0 + 7, r0 + 10, ":", "l1") + t(c0 + 9, r0 + 10, "*", "l2")
        + t(c0 + 11, r0 + 10, "#", "l3") + t(c0 + 13, r0 + 10, "@", "l4") + t(c0 + 15, r0 + 10, "more", "k")
        + t(c0, r0 + 12, f"active days {active}  ::  busiest day {peak}", "d")
    )
    body.append(foot)
    map_parts = [x for x in body[map_start:] if 'class="l' in x and "less" not in x]
    body = [x for x in body if x not in map_parts]
    body.append(f'<g clip-path="url(#rv)">{scan}{"".join(map_parts)}</g>')
    css = (
        ".l0{fill:#3a2a2e}.l1{fill:#8a0f1f}.l2{fill:#d1162b}.l3{fill:#ff2b3d}.l4{fill:#ffb199}"
    )
    label = f"GitHub: {s['total']} contributions in the last year, {s['streak']} day streak, {s['repos']} public repos, {s['stars']} stars"
    write(out / "stats.svg", term(cols, rows, "github :: live", "".join(body), css, label, right=f"@{LOGIN}"))


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "dist")
    stats_svg(github(), out)
