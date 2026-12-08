"""Dot layouts: which dots the kolam uses, and how they sit on the page.

Every layout lives on a square lattice. A dot is a lattice point (x, y),
and two dots are neighbours when they differ by one step in x or in y.

Two kinds of layout:

square     lattice points are drawn as they are (rows line up).
staggered  each row sits half a step to the side of the next, as in
           1-2-3-2-1 kolams. This is the same square lattice turned 45
           degrees, so the 4-gate rules still apply.

Make a layout with Layout.square, Layout.rect, Layout.from_rows,
Layout.from_mask, Layout.from_dots or Layout.preset.
"""

from __future__ import annotations

import math
import textwrap
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Callable, Dict, FrozenSet, Iterable, List, Optional, Sequence, Tuple

Dot = Tuple[int, int]
Edge = Tuple[Dot, Dot]

# gate index k -> lattice step (y points down): 0 E, 1 S, 2 W, 3 N
STEPS: Tuple[Dot, ...] = ((1, 0), (0, 1), (-1, 0), (0, -1))
GATE_NAMES = ("E", "S", "W", "N")

SYMMETRIES = ("none", "mirror", "mirror_y", "c2", "c4", "d2")
# d4 (with diagonal mirrors) is never possible with 4 gates: a diagonal mirror forces a cycle.


class LayoutError(ValueError):
    """The dot layout cannot be used."""


def norm_edge(a: Dot, b: Dot) -> Edge:
    a, b = (int(a[0]), int(a[1])), (int(b[0]), int(b[1]))
    return (a, b) if a <= b else (b, a)


def gate_of(a: Dot, b: Dot) -> int:
    """Gate index of the step from dot a to neighbour b."""
    d = (b[0] - a[0], b[1] - a[1])
    if d not in STEPS:
        raise ValueError(f"{a} and {b} are not neighbours")
    return STEPS.index(d)


@dataclass(frozen=True)
class Layout:
    dots: FrozenSet[Dot]
    kind: str = "square"            # "square" or "staggered"
    name: str = "custom"
    _order: Tuple[Dot, ...] = field(default=(), compare=False, repr=False)

    # ------------------------------------------------------------------ build
    def __post_init__(self):
        if not self.dots:
            raise LayoutError("the layout has no dots")
        if self.kind not in ("square", "staggered"):
            raise LayoutError("kind must be 'square' or 'staggered'")
        order = tuple(sorted(self.dots, key=lambda p: (p[1], p[0])))
        object.__setattr__(self, "_order", order)

    @classmethod
    def square(cls, n: int) -> "Layout":
        return cls.rect(n, n, name=f"square-{n}")

    @classmethod
    def rect(cls, width: int, height: int, name: Optional[str] = None) -> "Layout":
        if width < 1 or height < 1:
            raise LayoutError("width and height must be at least 1")
        dots = frozenset((x, y) for y in range(height) for x in range(width))
        return cls(dots, "square", name or f"rect-{width}x{height}")

    @classmethod
    def from_rows(cls, rows: Sequence, layout: str = "auto", name: Optional[str] = None) -> "Layout":
        """Rows of dots, top to bottom.

        Each row is a length (centred) or a (start, length) pair, where start
        is in half steps from the left edge for staggered layouts and in whole
        steps for square layouts.

        layout="auto" picks square when all row lengths have the same odd/even
        parity, and staggered when they alternate.
        """
        rows = list(rows)
        if not rows:
            raise LayoutError("rows is empty")
        centred = all(isinstance(r, int) for r in rows)
        if centred:
            lengths = [int(r) for r in rows]
            if any(L < 1 for L in lengths):
                raise LayoutError("every row needs at least one dot")
            same = all((L - lengths[0]) % 2 == 0 for L in lengths)
            alt = all((lengths[i] - lengths[i + 1]) % 2 == 1 for i in range(len(lengths) - 1))
            kind = layout
            if layout == "auto":
                if same:
                    kind = "square"
                elif alt:
                    kind = "staggered"
                else:
                    bad = next(i for i in range(1, len(lengths))
                               if (lengths[i] - lengths[i - 1]) % 2 != (lengths[1] - lengths[0]) % 2)
                    raise LayoutError(
                        f"rows {lengths} do not fit a lattice: row {bad + 1} (length {lengths[bad]}) "
                        "breaks the pattern. Use row lengths with the same parity (square, e.g. "
                        "[1,3,5,3,1]) or alternating parity (staggered, e.g. [1,2,3,2,1]).")
            if kind == "square" and not same:
                raise LayoutError("a square layout needs row lengths that are all odd or all even")
            if kind == "staggered" and not alt:
                raise LayoutError("a staggered layout needs row lengths that alternate odd and even")
            width = max(lengths)
            # half-step column c for each dot, centred on column `width - 1`
            cells = []
            for r, L in enumerate(lengths):
                start = (width - L)
                for i in range(L):
                    cells.append((start + 2 * i, r))
        else:
            kind = "square" if layout == "auto" else layout
            cells = []
            for r, row in enumerate(rows):
                start, L = (0, row) if isinstance(row, int) else row
                for i in range(L):
                    cells.append((2 * (start + i) if kind == "square" else start + 2 * i, r))
        if kind == "square":
            dots = frozenset((c // 2, r) for c, r in cells)
        else:
            if (cells[0][0] + cells[0][1]) % 2:          # move the whole shape half a step
                cells = [(c + 1, r) for c, r in cells]
            for c, r in cells:
                if (c + r) % 2:
                    raise LayoutError("staggered rows must shift by half a step from row to row")
            raw = [((c + r) // 2, (r - c) // 2) for c, r in cells]
            u0, v0 = min(p[0] for p in raw), min(p[1] for p in raw)
            dots = frozenset((u - u0, v - v0) for u, v in raw)
        lay = cls(dots, kind, name or "rows-" + "-".join(map(str, rows if centred else range(len(rows)))))
        lay._require_connected()
        return lay

    @classmethod
    def from_mask(cls, mask, name: str = "mask") -> "Layout":
        """A text mask or a 2D list of 0/1 (square layout).

        In a text mask, '.' is a dot and '_' is an empty spot; each line is one
        row, top to bottom. Spaces also count as empty, and the text may be
        indented. Any other character is refused, so a typo cannot silently
        remove a dot.
        """
        if isinstance(mask, str):
            lines = textwrap.dedent(mask.strip("\n")).splitlines()
            for r, ln in enumerate(lines):
                for c, ch in enumerate(ln):
                    if ch not in "._ ":
                        raise LayoutError(
                            f"mask line {r + 1}, column {c + 1} has {ch!r}: use '.' for a dot "
                            "and '_' for an empty spot")
            grid = [[ch == "." for ch in ln] for ln in lines]
        else:
            grid = [[bool(v) for v in row] for row in mask]
        dots = frozenset((x, y) for y, row in enumerate(grid) for x, v in enumerate(row) if v)
        lay = cls(dots, "square", name)
        lay._require_connected()
        return lay

    @classmethod
    def from_dots(cls, dots: Iterable[Dot], kind: str = "square", name: str = "dots") -> "Layout":
        lay = cls(frozenset((int(x), int(y)) for x, y in dots), kind, name)
        lay._require_connected()
        return lay

    @classmethod
    def preset(cls, shape: str, size: int = 5) -> "Layout":
        """A named shape. See PRESETS for the list."""
        if shape not in PRESETS:
            raise LayoutError(f"unknown preset {shape!r}; use one of {sorted(PRESETS)}")
        lay = PRESETS[shape](size)
        return Layout(lay.dots, lay.kind, f"{shape}-{size}")

    # ------------------------------------------------------------- structure
    @property
    def order(self) -> Tuple[Dot, ...]:
        """Dots in reading order (top to bottom, left to right)."""
        return self._order

    def __len__(self) -> int:
        return len(self.dots)

    def neighbours(self, d: Dot) -> List[Dot]:
        return [(d[0] + dx, d[1] + dy) for dx, dy in STEPS if (d[0] + dx, d[1] + dy) in self.dots]

    def edges(self) -> List[Edge]:
        """All lattice edges between dots of the layout, in a fixed order."""
        out = []
        for d in self._order:
            for dx, dy in STEPS[:2]:
                e = (d[0] + dx, d[1] + dy)
                if e in self.dots:
                    out.append((d, e))
        return out

    def components(self) -> List[List[Dot]]:
        seen, comps = set(), []
        for d in self._order:
            if d in seen:
                continue
            comp, todo = [], [d]
            seen.add(d)
            while todo:
                u = todo.pop()
                comp.append(u)
                for v in self.neighbours(u):
                    if v not in seen:
                        seen.add(v)
                        todo.append(v)
            comps.append(sorted(comp, key=lambda p: (p[1], p[0])))
        return comps

    def _require_connected(self):
        comps = self.components()
        if len(comps) > 1:
            sizes = ", ".join(str(len(c)) for c in comps)
            raise LayoutError(
                f"the dots form {len(comps)} separate groups (sizes {sizes}); a one-line kolam "
                "needs every dot connected to the others by neighbour steps")

    # --------------------------------------------------------------- display
    def page_xy(self, p: Tuple[float, float]) -> Tuple[float, float]:
        """Lattice point -> page position (neighbour spacing 1, y down)."""
        x, y = p
        if self.kind == "square":
            return (x, y)
        s = math.sqrt(0.5)
        return ((x - y) * s, (x + y) * s)

    def page_vec(self, v: Tuple[float, float]) -> Tuple[float, float]:
        if self.kind == "square":
            return v
        s = math.sqrt(0.5)
        return ((v[0] - v[1]) * s, (v[0] + v[1]) * s)

    def bounds(self) -> Tuple[float, float, float, float]:
        pts = [self.page_xy(d) for d in self.dots]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return min(xs), min(ys), max(xs), max(ys)

    def _doubled(self, d: Dot) -> Dot:
        """Integer page coordinates (twice the half-step units), exact."""
        if self.kind == "square":
            return (2 * d[0], 2 * d[1])
        return (d[0] - d[1], d[0] + d[1])

    # -------------------------------------------------------------- symmetry
    def symmetry_maps(self, symmetry: str) -> List[Callable[[Dot], Dot]]:
        """Dot maps of a symmetry group that keep this layout in place.

        Raises LayoutError if the shape itself does not have the symmetry.
        """
        if symmetry == "d4":
            raise LayoutError("d4 symmetry is not possible for a one-line 4-gate kolam: a diagonal "
                              "mirror line runs through dots that are not neighbours, so the tree "
                              "would need a cycle. Use c4 or d2.")
        if symmetry not in SYMMETRIES:
            raise LayoutError(f"unknown symmetry {symmetry!r}; use one of {list(SYMMETRIES)}")
        D = {self._doubled(d): d for d in self.dots}
        xs = [p[0] for p in D]
        ys = [p[1] for p in D]
        a2, b2 = min(xs) + max(xs), min(ys) + max(ys)       # twice the centre
        # moves on doubled page coordinates, about the centre
        moves = {
            "id": lambda X, Y: (X, Y),
            "mx": lambda X, Y: (a2 - X, Y),
            "my": lambda X, Y: (X, b2 - Y),
            "r180": lambda X, Y: (a2 - X, b2 - Y),
            "r90": lambda X, Y: (Fraction(a2 + b2, 2) - Y, Fraction(b2 - a2, 2) + X),
            "r270": lambda X, Y: (Fraction(a2 - b2, 2) + Y, Fraction(a2 + b2, 2) - X),
            "t": lambda X, Y: (Fraction(a2 - b2, 2) + Y, Fraction(b2 - a2, 2) + X),
            "at": lambda X, Y: (Fraction(a2 + b2, 2) - Y, Fraction(a2 + b2, 2) - X),
        }
        groups = {
            "none": ["id"], "mirror": ["id", "mx"], "mirror_y": ["id", "my"],
            "c2": ["id", "r180"], "c4": ["id", "r90", "r180", "r270"],
            "d2": ["id", "mx", "my", "r180"],
            "d4": ["id", "r90", "r180", "r270", "mx", "my", "t", "at"],
        }
        maps = []
        for name in groups[symmetry]:
            mv = moves[name]
            table = {}
            for p, d in D.items():
                q = mv(*p)
                q = (Fraction(q[0]), Fraction(q[1]))
                if q[0].denominator != 1 or q[1].denominator != 1 or (int(q[0]), int(q[1])) not in D:
                    raise LayoutError(f"the shape {self.name!r} does not have {symmetry} symmetry")
                table[d] = D[(int(q[0]), int(q[1]))]
            maps.append(table.__getitem__)
        return maps

    def symmetries(self) -> List[str]:
        """Symmetries this shape has that a one-line kolam can also have.

        Two checks beyond the shape itself:
        * Staggered layouts cannot use mirrors: the mirror line runs through
          dots that are not neighbours, which would force a cycle.
        * Every tree has a centre (one dot or one edge) that each symmetry
          must keep in place, so some dot or edge must stay fixed under all
          the moves (for example, a 6 x 6 grid cannot use c2 or c4).
        """
        out = []
        for s in SYMMETRIES:
            if self.kind == "staggered" and s in ("mirror", "mirror_y", "d2"):
                continue
            try:
                maps = self.symmetry_maps(s)
            except LayoutError:
                continue
            fixed_dot = any(all(g(d) == d for g in maps) for d in self.dots)
            fixed_edge = any(all(norm_edge(g(a), g(b)) == (a, b) for g in maps) for a, b in self.edges())
            if fixed_dot or fixed_edge:
                out.append(s)
        return out


# --------------------------------------------------------------------- presets
def _diamond(n):
    k = max(1, n)
    rows = list(range(1, 2 * k, 2)) + list(range(2 * k - 3, 0, -2))
    return Layout.from_rows(rows)


def _staggered_diamond(n):
    k = max(1, n)
    rows = list(range(1, k + 1)) + list(range(k - 1, 0, -1))
    return Layout.from_rows(rows, layout="staggered")


def _plus(n):
    n = max(3, n | 1)
    t = n // 3 | 1
    lo = (n - t) // 2
    mask = [[1 if (lo <= x < lo + t or lo <= y < lo + t) else 0 for x in range(n)] for y in range(n)]
    return Layout.from_mask(mask)


def _hexagon(n):
    k = max(2, n)
    rows = list(range(k, 2 * k)) + list(range(2 * k - 2, k - 1, -1))
    return Layout.from_rows(rows, layout="staggered")


def _circle(n):
    n = max(3, n)
    c = (n - 1) / 2
    r = n / 2
    mask = [[1 if (x - c) ** 2 + (y - c) ** 2 <= r * r - 0.25 else 0 for x in range(n)] for y in range(n)]
    return Layout.from_mask(mask)


def _heart(n):
    n = max(7, n | 1)
    mask = []
    for j in range(n):
        row = []
        for i in range(n):
            x = (i - (n - 1) / 2) / ((n - 1) / 2) * 1.3
            y = -((j - (n - 1) / 2) / ((n - 1) / 2) * 1.3) + 0.15
            row.append(1 if (x * x + y * y - 1) ** 3 - x * x * y ** 3 <= 0 else 0)
        mask.append(row)
    return Layout.from_mask(mask)


def _star(n):
    n = max(5, n | 1)
    c = n // 2
    mask = [[0] * n for _ in range(n)]
    for y in range(n):
        for x in range(n):
            dx, dy = abs(x - c), abs(y - c)
            if dx + dy <= c // 2 + 1 or dx == 0 or dy == 0:
                mask[y][x] = 1
    return Layout.from_mask(mask)


PRESETS: Dict[str, Callable[[int], Layout]] = {
    "square": lambda n: Layout.square(n),
    "diamond": _diamond,
    "staggered-diamond": _staggered_diamond,
    "plus": _plus,
    "hexagon": _hexagon,
    "circle": _circle,
    "heart": _heart,
    "star": _star,
}


def register_preset(name: str, make: Callable[[int], Layout]) -> None:
    """Add your own shape: make(size) must return a Layout."""
    PRESETS[name] = make
