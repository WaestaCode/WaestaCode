"""Live panel for the profile README: a brick breaker played on the contribution calendar.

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

from common import CW, LH, UA, gx, gy, t, term, write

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


def breaker_svg(s: dict, out: Path) -> None:
    """A self-playing ASCII brick breaker whose bricks are the last year of contributions."""
    cols, rows = 145, 27
    tps = 30  # ticks per second
    cal = s["calendar"]
    nw = len(cal)
    bc0, br0 = (cols - nw * 2) // 2, 5
    pr = 23  # paddle row
    top = 3.6
    peak = max((v for w in cal for v in w), default=0) or 1
    bricks = {}
    for w, week in enumerate(cal):
        for d, v in enumerate(week):
            lv = 0 if v == 0 else min(4, 1 + int(4 * v / (peak + 1)))
            bricks[(d, w)] = {"v": v, "lv": lv, "t": None}

    # ---- simulation (pierce ball, paddle that aims at what is left)
    rng = random.Random(len(bricks) * 31 + s["total"])
    x, y, vx, vy = cols / 2, pr - 1.0, 0.9, -1.0
    px = cols / 2
    lo, hi = 1.6, cols - 2.6
    ball, pad = [], []
    alive = len(bricks)
    tick = 0

    def reflect(v: float) -> float:
        span = hi - lo
        m = (v - lo) % (2 * span)
        return lo + (m if m <= span else 2 * span - m)

    prev = (x, y)
    while alive and tick < 5000:
        if vy > 0:
            want = reflect(x + vx * (pr - 1 - y) / vy)
        else:
            want = x
        px += max(-2.4, min(2.4, want - px))
        prev = (x, y)
        x += vx
        y += vy
        if x < lo or x > hi:
            x = reflect(x)
            vx = -vx
        if y < top:
            y = 2 * top - y
            vy = -vy
        if vy > 0 and y >= pr - 1:
            y = 2 * (pr - 1) - y
            vy = -vy
            # aim at the nearest week that still has bricks, entering the wall from below
            weeks = sorted({w for (d, w), b in bricks.items() if b["t"] is None}, key=lambda w: abs(bc0 + w * 2 + 1 - x) + rng.uniform(0, 3))
            w = weeks[0]
            # reach it on the way up or after the top bounce, straight or off a side wall
            tc = bc0 + w * 2 + 1
            up = (y - (br0 + 3)) / abs(vy)
            down = ((y - top) + (br0 + 3 - top)) / abs(vy)
            cands = [(img - x) / tk for tk in (up, down) for img in (tc, 2 * lo - tc, 2 * hi - tc)]
            cands = [v for v in cands if abs(v) <= 2.6]
            vx = min(cands, key=abs) if cands else max(-2.6, min(2.6, (tc - x) / up))
        # sweep the segment since last tick so fast diagonals cannot skip bricks
        n_sub = 6
        for j in range(1, n_sub + 1):
            sx = prev[0] + (x - prev[0]) * j / n_sub if abs(x - prev[0]) < 4 else x
            sy = prev[1] + (y - prev[1]) * j / n_sub if abs(y - prev[1]) < 4 else y
            r, c = round(sy), int(sx)
            k = (r - br0, (c - bc0) // 2)
            if c >= bc0 and k in bricks and bricks[k]["t"] is None:
                bricks[k]["t"] = tick
                alive -= 1
        ball.append((round(x), round(y)))
        pad.append(round(px))
        tick += 1
    for b in bricks.values():  # safety net: never leave a brick standing
        if b["t"] is None:
            b["t"] = tick - 1
    play = tick
    total = play + tps * 4  # hold on the cleared board
    T = total / tps

    def kt(tk: float) -> str:
        return f"{min(tk, total - 1) / total:.5f}"

    body = []
    # HUD
    langs = s["langs"]
    lang_total = sum(v for _, v in langs) or 1
    top_lang = f"{langs[0][0].lower()} {langs[0][1] / lang_total * 100:.0f}%" if langs else "-"
    hud = [
        ("streak", f"{s['streak']}d (best {s['longest']})"),
        ("repos", str(s["repos"])),
        ("stars", str(s["stars"])),
        ("lang", top_lang),
    ]
    col = 3
    body.append(t(col, 2, "score", "d"))
    col += 6
    # score steps: one text per distinct value, shown in its time window
    events = sorted((b["t"], b["v"]) for b in bricks.values() if b["v"])
    score, steps = 0, [(0, 0)]
    for tk, v in events:
        score += v
        steps.append((tk, score))
    width = len(str(s["total"]))
    for i, (tk, val) in enumerate(steps):
        end = steps[i + 1][0] if i + 1 < len(steps) else total
        txt = f"{val:0{width}d}/{s['total']}"
        if i == 0:
            vals, times = "1;0", f"0;{kt(end)}"
        elif end >= total:
            vals, times = "0;1", f"0;{kt(tk)}"
        else:
            vals, times = "0;1;0", f"0;{kt(tk)};{kt(end)}"
        body.append(
            f'<g opacity="{1 if i == 0 else 0}"><animate attributeName="opacity" values="{vals}" keyTimes="{times}" calcMode="discrete" '
            f'dur="{T:.2f}s" repeatCount="indefinite"/>{t(col, 2, txt, "w")}</g>'
        )
    col += len(txt) + 4
    for k, v in hud:
        body.append(t(col, 2, k, "d") + t(col + len(k) + 1, 2, v, "e"))
        col += len(k) + len(v) + 5
    upd = f"updated {fmt_date(dt.date.today())}"
    body.append(t(cols - 3 - len(upd), 2, upd, "k"))
    body.append(t(1, 3.6, "-" * (cols - 2), "k", ' fill-opacity=".5"'))
    # bricks
    chars = ["[]", "[]", "[]", "[]", "[]"]
    for (d, w), b in bricks.items():
        bx = bc0 + w * 2
        body.append(
            f'<text x="{gx(bx):.1f}" y="{gy(br0 + d):.1f}" class="l{b["lv"]}">{chars[b["lv"]]}'
            f'<animate attributeName="opacity" values="1;0" keyTimes="0;{kt(b["t"])}" calcMode="discrete" dur="{T:.2f}s" repeatCount="indefinite"/></text>'
        )
        if b["v"]:
            body.append(
                f'<text x="{gx(bx):.1f}" y="{gy(br0 + d):.1f}" class="pop" opacity="0">+{b["v"]}'
                f'<animate attributeName="opacity" values="0;1;0" keyTimes="0;{kt(b["t"])};{kt(b["t"] + 20)}" calcMode="discrete" dur="{T:.2f}s" repeatCount="indefinite"/></text>'
            )
    # day labels and walls
    for d, nm in ((0, "sun"), (3, "wed"), (6, "sat")):
        body.append(t(bc0 - 5, br0 + d, nm, "k"))

    vis = f'<animate attributeName="opacity" values="1;0" keyTimes="0;{kt(play)}" calcMode="discrete" dur="{T:.2f}s" repeatCount="indefinite"/>'
    # ball + two-step trail; positions run for `play` ticks then the ball hides
    for lag, (ch, cls) in enumerate((("@", "w"), ("*", "k"))):
        seq = ball[:1] * lag + ball[: len(ball) - lag] if lag else ball
        vals = ";".join(f"{c * CW:.1f} {r * LH:.1f}" for c, r in seq)
        body.append(
            f'<g><animateTransform attributeName="transform" type="translate" calcMode="discrete" dur="{play / tps:.2f}s" begin="0s;bl.end" values="{vals}"/>'
            f'{vis}{t(0, 0, ch, cls)}</g>'
        )
    pv = ";".join(f"{(p - 4) * CW:.1f} {pr * LH:.1f}" for p in pad)
    body.append(
        f'<g><animateTransform attributeName="transform" type="translate" calcMode="discrete" dur="{play / tps:.2f}s" begin="0s;bl.end" values="{pv}"/>'
        f'{t(0, 0, "<=======>", "r")}</g>'
    )
    # global loop clock that restarts ball and paddle in sync with the bricks
    body.append(f'<rect width="0" height="0"><animate id="bl" attributeName="x" from="0" to="1" dur="{T:.2f}s" begin="0s;bl.end"/></rect>')
    msg = f"cleared :: {s['total']} contributions :: {s['active']} active days"
    body.append(
        f'<g opacity="0"><animate attributeName="opacity" values="0;1" keyTimes="0;{kt(play + 4)}" calcMode="discrete" dur="{T:.2f}s" repeatCount="indefinite"/>'
        f'{t((cols - len(msg)) // 2, 16, msg, "w cur")}</g>'
    )
    body.append(t(3, pr + 2, "contribution breaker :: every brick is one day :: autopilot", "k"))
    css = ".l0{fill:#4a1a22}.l1{fill:#b3132a}.l2{fill:#ff2b3d}.l3{fill:#ff8a7a}.l4{fill:#fff}.pop{fill:#fff}"
    label = (
        f"Self-playing ASCII brick breaker built from {LOGIN}'s contribution calendar: {s['total']} contributions, "
        f"{s['streak']} day streak, {s['repos']} public repos, {s['stars']} stars"
    )
    write(out / "stats.svg", term(cols, rows, "contribution breaker", "".join(body), css, label, right=f"@{LOGIN}"))
    print(f"  breaker: {len(bricks)} bricks cleared in {play / tps:.1f}s")


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "dist")
    breaker_svg(github(), out)
