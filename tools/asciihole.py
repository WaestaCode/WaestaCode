"""ASCII black hole: a small Schwarzschild ray tracer whose disk rotates in seamless loops.

The camera never moves, so every character cell is traced once (with supersampling); each frame
only re-shades the disk hits with the texture rotated by a whole number of turns per radius.
"""

import math

R_IN, R_OUT = 2.4, 8.0
RAMP = " .'`,:;-~=+*cxoO#%&@"


def _norm(v):
    l = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2)
    return (v[0] / l, v[1] / l, v[2] / l)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _ray(ro, rd):
    """Integrate one photon (units of the Schwarzschild radius). Returns (hits, captured, rmin)."""
    pos = list(ro)
    vel = list(rd)
    h = _cross(pos, vel)
    h2 = h[0] ** 2 + h[1] ** 2 + h[2] ** 2
    hits = []
    rmin = 1e9
    for _ in range(600):
        r2 = pos[0] ** 2 + pos[1] ** 2 + pos[2] ** 2
        r = math.sqrt(r2)
        rmin = min(rmin, r)
        if r < 1.0:
            return hits, True, rmin
        dt = min(max(0.05 * r, 0.015), 0.6)
        k = -1.5 * h2 / (r2 * r2 * r)
        vel = [vel[i] + pos[i] * k * dt for i in range(3)]
        npos = [pos[i] + vel[i] * dt for i in range(3)]
        if pos[1] * npos[1] < 0:
            f = pos[1] / (pos[1] - npos[1])
            cx = pos[0] + (npos[0] - pos[0]) * f
            cz = pos[2] + (npos[2] - pos[2]) * f
            cr = math.sqrt(cx * cx + cz * cz)
            if R_IN < cr < R_OUT:
                ang = math.atan2(cz, cx)
                vn = _norm(vel)
                # disk turns counter-clockwise seen from +y; tangent = (-sin, 0, cos)
                towards = -(-math.sin(ang) * vn[0] + math.cos(ang) * vn[2])
                beta = math.sqrt(0.5 / cr)
                hits.append((cr, ang, 1 + 1.3 * beta * towards))
                if len(hits) >= 2:
                    break
        pos = npos
        if r > 30 and (pos[0] * vel[0] + pos[1] * vel[1] + pos[2] * vel[2]) > 0:
            break
    return hits, False, rmin


def trace(cols, rows, cell_aspect=2.0, dist=14.0, elev=0.15, fov=1.15, ss=3, cx=0.5, cy=0.5):
    """Per cell: list of ss*ss sub-rays."""
    az = -0.35
    ro = (dist * math.sin(az) * math.cos(elev), dist * math.sin(elev), dist * math.cos(az) * math.cos(elev))
    fw = _norm((-ro[0], -ro[1], -ro[2]))
    rt = _norm(_cross(fw, (0.0, 1.0, 0.0)))
    up = _cross(rt, fw)
    roll = -0.14
    rtR = tuple(rt[i] * math.cos(roll) + up[i] * math.sin(roll) for i in range(3))
    upR = tuple(up[i] * math.cos(roll) - rt[i] * math.sin(roll) for i in range(3))
    half_h = rows / 2
    grid = []
    for row in range(rows):
        line = []
        for col in range(cols):
            subs = []
            for sy in range(ss):
                for sx in range(ss):
                    u = (col - cols * cx + (sx + 0.5) / ss) / cell_aspect / half_h
                    v = -(row - rows * cy + (sy + 0.5) / ss) / half_h
                    rd = _norm(tuple(fw[i] * fov + u * rtR[i] + v * upR[i] for i in range(3)))
                    subs.append(_ray(ro, rd))
            line.append(subs)
        grid.append(line)
    return grid


def _turns(r: float) -> int:
    # Inner matter laps more often (Kepler-ish); whole turns keep the loop seamless.
    return max(1, round(2.0 * (R_IN / r) ** 1.5))


def _shade1(ray, t: float) -> float:
    hits, captured, rmin = ray
    if captured:
        return 0.0
    val = 0.0
    alpha = 0.0
    for r, ang, dop in hits:
        tr = (r - R_IN) / (R_OUT - R_IN)
        a = ang - 2 * math.pi * _turns(r) * t
        streak = 0.5 * math.cos(2 * a + r * 2.1) + 0.3 * math.cos(5 * a + r * 4.7 + 1.3) + 0.2 * math.cos(9 * a - r * 3.3)
        base = 0.2 + 0.8 * (1 - tr) ** 1.6
        edge = min(1.0, (r - R_IN) / 0.3) * min(1.0, (R_OUT - r) / 2.0)
        beam = max(dop, 0.2) ** 1.4
        inten = base * (0.4 + 0.6 * streak) * edge * beam * 2.1
        val += inten * (1 - alpha)
        alpha += min(0.92, inten) * (1 - alpha)
    if rmin < 2.2:  # photon ring: light that skimmed the photon sphere
        val += 0.85 * math.exp(-((rmin - 1.5) ** 2) * 18)
    return min(1.0, val)


def shade(cell, t: float) -> float:
    return sum(_shade1(c, t) for c in cell) / len(cell)


def frames(grid, n: int):
    """n frames of brightness values in [0, 1]; frame k is at loop time k/n."""
    return [[[shade(c, f / n) for c in line] for line in grid] for f in range(n)]


def to_char(v: float) -> str:
    v = max(0.0, min(1.0, v)) ** 0.62
    return RAMP[min(len(RAMP) - 1, int(v * (len(RAMP) - 1) + 0.5))]


if __name__ == "__main__":
    import sys
    import time

    t0 = time.time()
    g = trace(96, 38, ss=2)
    fr = frames(g, 1)
    for line in fr[0]:
        print("".join(to_char(v) for v in line))
    print(f"{time.time() - t0:.1f}s", file=sys.stderr)
