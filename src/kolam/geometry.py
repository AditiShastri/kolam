"""Curves for a traced line.

Work happens in lattice units (dot spacing 1, y down); the layout then
maps points to the page (a 45 degree turn for staggered layouts). The map
is a rotation, so curves stay smooth and crossings keep their angles.

Styles
------
smooth  one flowing curve; lines cross at right angles (classic sikku look).
sharp   the hand-drawn tile primitives: straight runs into each crossing,
        a curve at each closed gate.

A segment is ("C", p0, c1, c2, p1), ("Q", p0, c, p1) or ("L", p0, p1).
"""

from __future__ import annotations

import math
from typing import List, Sequence, Tuple

from .layout import Layout, STEPS
from .trace import Move

Point = Tuple[float, float]

RADIUS = 0.3625        # body radius of the smooth curve around a dot
TIP_TENSION = 0.42     # control-arm length near a crossing, as a share of the chord


def _gate_point(d, k, dist=0.5) -> Point:
    dx, dy = STEPS[k]
    return (d[0] + dx * dist, d[1] + dy * dist)


def _rot45(v, sign) -> Point:
    c = math.sqrt(0.5)
    return ((v[0] - sign * v[1]) * c, (sign * v[0] + v[1]) * c)


def loop_segments(moves: Sequence[Move], style: str = "smooth") -> List[tuple]:
    if style == "smooth":
        return _smooth(moves)
    if style == "sharp":
        return _sharp(moves)
    raise ValueError("style must be 'smooth' or 'sharp'")


def _smooth(moves):
    anchors = []      # (point, unit tangent, is_crossing)
    for m in moves:
        d, b, dr = m.dot, m.b, m.dir
        if m.cross:
            # the two strands cross at the gate at right angles
            anchors.append((_gate_point(d, b), _rot45(STEPS[b], dr), True))
        else:
            ux, uy = STEPS[b]
            anchors.append(((d[0] + ux * RADIUS, d[1] + uy * RADIUS), (-uy * dr, ux * dr), False))
    segs = []
    kc = 4 / 3 * math.tan(math.pi / 8) * RADIUS          # exact quarter-circle arm
    n = len(anchors)
    for i in range(n):
        (p, tp, xp), (q, tq, xq) = anchors[i], anchors[(i + 1) % n]
        L = math.hypot(q[0] - p[0], q[1] - p[1]) * TIP_TENSION if (xp or xq) else kc
        segs.append(("C", p, (p[0] + tp[0] * L, p[1] + tp[1] * L), (q[0] - tq[0] * L, q[1] - tq[1] * L), q))
    return segs


def _sharp(moves):
    def waypoint(m):
        a, b = STEPS[m.a], STEPS[m.b]
        return (m.dot[0] + (a[0] + b[0]) / 4, m.dot[1] + (a[1] + b[1]) / 4)

    wps = [waypoint(m) for m in moves]
    segs = []
    n = len(moves)
    for i, m in enumerate(moves):
        p, q = wps[i], wps[(i + 1) % n]
        g = _gate_point(m.dot, m.b)
        if m.cross:
            segs.append(("L", p, g))
            segs.append(("L", g, q))
        else:
            segs.append(("Q", p, g, q))
    return segs


def to_page(layout: Layout, segs: List[tuple]) -> List[tuple]:
    if layout.kind == "square":
        return segs
    f = layout.page_xy
    return [(s[0],) + tuple(f(p) for p in s[1:]) for s in segs]


def _eval(s, t) -> Point:
    u = 1 - t
    if s[0] == "L":
        _, a, b = s
        return (u * a[0] + t * b[0], u * a[1] + t * b[1])
    if s[0] == "Q":
        _, a, c, b = s
        return (u * u * a[0] + 2 * u * t * c[0] + t * t * b[0], u * u * a[1] + 2 * u * t * c[1] + t * t * b[1])
    _, a, c1, c2, b = s
    return (u ** 3 * a[0] + 3 * u * u * t * c1[0] + 3 * u * t * t * c2[0] + t ** 3 * b[0],
            u ** 3 * a[1] + 3 * u * u * t * c1[1] + 3 * u * t * t * c2[1] + t ** 3 * b[1])


def polyline(segs: List[tuple], per_segment: int = 16) -> List[Point]:
    """Points along the closed curve; the last point equals the first."""
    pts: List[Point] = []
    for s in segs:
        k = 1 if s[0] == "L" else per_segment
        for j in range(k):
            pts.append(_eval(s, j / k))
    if pts:
        pts.append(pts[0])
    return pts


def svg_path_data(segs: List[tuple], fmt=lambda v: f"{v:.4f}".rstrip("0").rstrip(".")) -> str:
    out = []
    P = lambda p: f"{fmt(p[0])} {fmt(p[1])}"
    for i, s in enumerate(segs):
        if i == 0:
            out.append(f"M{P(s[1])}")
        if s[0] == "L":
            out.append(f"L{P(s[2])}")
        elif s[0] == "Q":
            out.append(f"Q{P(s[2])} {P(s[3])}")
        else:
            out.append(f"C{P(s[2])} {P(s[3])} {P(s[4])}")
    return "".join(out) + "Z"


def length(pts: Sequence[Point]) -> float:
    return sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))
