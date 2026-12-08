"""Text formats: ASCII trees and kolam codes.

ASCII tree (square layout)::

    o-o-o
    |   |
    o o-o
    | |
    o o-o

'o' is a dot; '-' and '|' are tree edges. Staggered layouts use '/' and '\\'.

Kolam code: a short, stable string that stores the layout and the edges,
for example "K1.AQcHf_8B...". Version 1 format (base64url, no padding):

    byte    version (1)
    byte    kind (0 square, 1 staggered)
    varints min x, min y (zigzag), width, height
    bits    dot mask, row by row
    bits    one bit per lattice edge between dots, in Layout.edges() order
"""

from __future__ import annotations

import base64
from typing import List, Sequence, Tuple

from .layout import Dot, Edge, Layout, LayoutError, norm_edge


class CodeError(ValueError):
    """A kolam code or ASCII tree cannot be read."""


# ------------------------------------------------------------------ ASCII
def _scale(layout_kind: str) -> int:
    return 1 if layout_kind == "square" else 2


def to_ascii(layout: Layout, edges: Sequence[Edge]) -> str:
    D = {d: layout._doubled(d) for d in layout.dots}
    s = _scale(layout.kind)
    mx = min(p[0] for p in D.values())
    my = min(p[1] for p in D.values())
    pos = {d: ((p[0] - mx) * s, (p[1] - my) * s) for d, p in D.items()}
    W = max(c for c, _ in pos.values()) + 1
    H = max(r for _, r in pos.values()) + 1
    grid = [[" "] * W for _ in range(H)]
    for c, r in pos.values():
        grid[r][c] = "o"
    for a, b in edges:
        (c1, r1), (c2, r2) = pos[a], pos[b]
        c, r = (c1 + c2) // 2, (r1 + r2) // 2
        dc, dr = c2 - c1, r2 - r1
        grid[r][c] = "-" if dr == 0 else "|" if dc == 0 else ("\\" if dc * dr > 0 else "/")
    return "\n".join("".join(row).rstrip() for row in grid)


def from_ascii(text: str) -> Tuple[Layout, List[Edge]]:
    lines = text.strip("\n").splitlines()
    staggered = any(ch in "/\\" for ln in lines for ch in ln)
    cells = [(c, r) for r, ln in enumerate(lines) for c, ch in enumerate(ln) if ch in "oO●*"]
    if not cells:
        raise CodeError("no dots ('o') found")
    c0 = min(c for c, _ in cells)
    r0 = min(r for _, r in cells)
    def lattice(c, r):
        c, r = c - c0, r - r0
        if not staggered:
            if c % 2 or r % 2:
                raise CodeError(f"dot at column {c + c0}, line {r + r0 + 1} is off the grid; "
                                "put dots on every other column and line")
            return (c // 2, r // 2)
        if c % 2 or r % 2:
            raise CodeError("in a staggered ASCII tree, dots must sit on even columns and lines")
        X, Y = c // 2, r // 2
        if (X + Y) % 2:
            X += 1   # keep the lattice parity of the first dot
        return ((X + Y) // 2, (Y - X) // 2)
    dot_at = {}
    for c, r in cells:
        dot_at[(c, r)] = lattice(c, r)
    kind = "staggered" if staggered else "square"
    layout = Layout.from_dots(dot_at.values(), kind=kind, name="ascii")
    edges = []
    dirs = ((2, 2, "\\"), (-2, 2, "/")) if staggered else ((2, 0, "-"), (0, 2, "|"))
    for (c, r), d in dot_at.items():
        for dc, dr, chars in dirs:
            cc, rr = c + dc // 2, r + dr // 2
            if 0 <= rr < len(lines) and 0 <= cc < len(lines[rr]) and lines[rr][cc] in chars:
                other = dot_at.get((c + dc, r + dr))
                if other is None:
                    raise CodeError(f"edge at column {cc}, line {rr + 1} does not end at a dot")
                edges.append(norm_edge(d, other))
    return layout, sorted(set(edges))


# ------------------------------------------------------------------ codes
def _varint(n: int, out: bytearray):
    while True:
        b = n & 0x7F
        n >>= 7
        out.append(b | (0x80 if n else 0))
        if not n:
            return


def _read_varint(buf: bytes, i: int):
    n = shift = 0
    while True:
        if i >= len(buf):
            raise CodeError("the code is cut short")
        b = buf[i]
        i += 1
        n |= (b & 0x7F) << shift
        shift += 7
        if not b & 0x80:
            return n, i


def _zz(n: int) -> int:
    return (n << 1) ^ (n >> 63) if n < 0 else n << 1


def _unzz(n: int) -> int:
    return (n >> 1) ^ -(n & 1)


def _bits_to_bytes(bits: List[int]) -> bytes:
    out = bytearray((len(bits) + 7) // 8)
    for i, b in enumerate(bits):
        if b:
            out[i >> 3] |= 1 << (i & 7)
    return bytes(out)


def encode(layout: Layout, edges: Sequence[Edge]) -> str:
    xs = [d[0] for d in layout.dots]
    ys = [d[1] for d in layout.dots]
    x0, y0 = min(xs), min(ys)
    W, H = max(xs) - x0 + 1, max(ys) - y0 + 1
    buf = bytearray([1, 0 if layout.kind == "square" else 1])
    for v in (_zz(x0), _zz(y0), W, H):
        _varint(v, buf)
    mask = [1 if (x0 + x, y0 + y) in layout.dots else 0 for y in range(H) for x in range(W)]
    es = set(norm_edge(a, b) for a, b in edges)
    ebits = [1 if e in es else 0 for e in layout.edges()]
    buf += _bits_to_bytes(mask) + _bits_to_bytes(ebits)
    return "K1." + base64.urlsafe_b64encode(bytes(buf)).decode().rstrip("=")


def decode(code: str) -> Tuple[Layout, List[Edge]]:
    if not code.startswith("K1."):
        raise CodeError("a kolam code starts with 'K1.'")
    body = code[3:]
    try:
        buf = base64.urlsafe_b64decode(body + "=" * (-len(body) % 4))
    except Exception:
        raise CodeError("the code has characters that are not base64url") from None
    if len(buf) < 2 or buf[0] != 1:
        raise CodeError("unknown kolam code version")
    kind = "square" if buf[1] == 0 else "staggered"
    i = 2
    x0, i = _read_varint(buf, i)
    y0, i = _read_varint(buf, i)
    W, i = _read_varint(buf, i)
    H, i = _read_varint(buf, i)
    x0, y0 = _unzz(x0), _unzz(y0)
    nm = W * H
    mb = (nm + 7) // 8
    if len(buf) < i + mb:
        raise CodeError("the code is cut short")
    mask = buf[i:i + mb]
    i += mb
    dots = [(x0 + k % W, y0 + k // W) for k in range(nm) if mask[k >> 3] >> (k & 7) & 1]
    try:
        layout = Layout.from_dots(dots, kind=kind, name="code")
    except LayoutError as e:
        raise CodeError(f"the code holds a bad layout: {e}") from None
    cand = layout.edges()
    eb = buf[i:]
    if len(eb) < (len(cand) + 7) // 8:
        raise CodeError("the code is cut short")
    edges = [e for k, e in enumerate(cand) if eb[k >> 3] >> (k & 7) & 1]
    return layout, edges
