"""The Kolam object and the ways to make one."""

from __future__ import annotations

import random
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple, Union

from . import textio
from .geometry import loop_segments, polyline, to_page
from .layout import STEPS, SYMMETRIES, Dot, Edge, Layout, LayoutError, norm_edge
from .tiles import (PRIMITIVES, classify, counts, flags_nesw, open_gates, parse_tiles,
                    repair_plan, tile_code, tiles_to_edges)
from .trace import Move, describe_move, trace
from .tree import TreeError, check_tree, random_tree, symmetric_tree

LayoutLike = Union[Layout, int]


class Kolam:
    """A kolam on a dot layout, made from a set of edges.

    When the edges form a spanning tree of the layout (always true for
    generate()), the kolam is one closed line.
    """

    def __init__(self, layout: Layout, edges: Iterable[Edge], seed: Optional[int] = None,
                 symmetry: str = "none", tile_problems: Sequence[str] = ()):
        self.layout = layout
        allowed = set(layout.edges())
        es = sorted({norm_edge(a, b) for a, b in edges})
        for e in es:
            if e not in allowed:
                raise TreeError(f"{e} is not an edge between two neighbour dots of the layout")
        self.edges: List[Edge] = es
        self.seed = seed
        self.requested_symmetry = symmetry
        self.tile_problems = list(tile_problems)
        self._loops: Optional[List[List[Move]]] = None

    # ------------------------------------------------------------ structure
    @property
    def is_tree(self) -> bool:
        try:
            check_tree(self.layout, self.edges)
            return True
        except TreeError:
            return False

    @property
    def gates(self) -> Dict[Dot, Set[int]]:
        """Open gates for each dot (0 E, 1 S, 2 W, 3 N)."""
        op = open_gates(self.edges)
        return {d: set(op.get(d, ())) for d in self.layout.order}

    @property
    def tiles(self) -> Dict[Dot, str]:
        """Tile code for each dot, e.g. 'b1' (or 'o' for a circle)."""
        return {d: tile_code(g) for d, g in self.gates.items()}

    def tile_grid(self, flags: bool = False) -> str:
        """The tiles as text, one row per line ('_' where there is no dot)."""
        if self.layout.kind != "square":
            raise LayoutError("tile_grid() is for square layouts")
        xs = [d[0] for d in self.layout.dots]
        ys = [d[1] for d in self.layout.dots]
        g = self.gates
        width = 4 if flags else 2
        rows = []
        for y in range(min(ys), max(ys) + 1):
            cells = []
            for x in range(min(xs), max(xs) + 1):
                if (x, y) in g:
                    cells.append(flags_nesw(g[(x, y)]) if flags else tile_code(g[(x, y)]))
                else:
                    cells.append("_")
            rows.append(" ".join(c.ljust(width) for c in cells).rstrip())
        return "\n".join(rows)

    @property
    def primitive_counts(self) -> Dict[str, int]:
        return counts(self.layout, self.edges)

    def loops(self, start: Optional[Tuple[Dot, int, int]] = None) -> List[List[Move]]:
        """Each separate line as a list of moves."""
        if start is not None:
            return trace(self.layout, self.edges, start)
        if self._loops is None:
            self._loops = trace(self.layout, self.edges)
        return self._loops

    @property
    def strokes(self) -> int:
        """Number of separate closed lines (1 for a spanning tree)."""
        return len(self.loops())

    @property
    def symmetry(self) -> List[str]:
        """Symmetries that the kolam actually has."""
        es = set(self.edges)
        out = []
        for s in SYMMETRIES:
            try:
                maps = self.layout.symmetry_maps(s)
            except LayoutError:
                continue
            if all(norm_edge(g(a), g(b)) in es for g in maps for a, b in self.edges):
                out.append(s)
        return out

    @property
    def code(self) -> str:
        """A short string that stores this kolam. Rebuild it with kolam.from_code()."""
        return textio.encode(self.layout, self.edges)

    def ascii(self) -> str:
        """The tree as text: 'o' dots joined by '-' and '|' (or '/' and '\\')."""
        return textio.to_ascii(self.layout, self.edges)

    # --------------------------------------------------------------- checks
    def verify(self) -> Dict:
        """A report: is the edge set a spanning tree, and is the kolam one line?"""
        rep = {"dots": len(self.layout), "edges": len(self.edges), "strokes": self.strokes,
               "is_tree": True, "one_line": self.strokes == 1, "problems": list(self.tile_problems)}
        try:
            check_tree(self.layout, self.edges)
        except TreeError as e:
            rep["is_tree"] = False
            rep["problems"].append(str(e))
        if not rep["is_tree"] or rep["strokes"] != 1:
            rep["repair"] = repair_plan(self.layout, self.edges)
        return rep

    def diagnose(self) -> Dict:
        """Like verify(), with the gate changes that make the kolam one line."""
        rep = self.verify()
        plan = repair_plan(self.layout, self.edges)
        rep["repair"] = plan
        rep["changes"] = len(plan["close"]) + len(plan["open"])
        return rep

    def repaired(self) -> "Kolam":
        """A copy with the repair plan applied (always one line)."""
        plan = repair_plan(self.layout, self.edges)
        es = (set(self.edges) - set(plan["close"])) | set(plan["open"])
        return Kolam(self.layout, es, self.seed, self.requested_symmetry)

    def steps(self, start: Optional[Tuple[Dot, int, int]] = None) -> List[str]:
        """Drawing guide for the first line, one step per move."""
        return [describe_move(m) for m in self.loops(start)[0]]

    # ------------------------------------------------------------- geometry
    def segments(self, style: str = "smooth", start=None) -> List[List[tuple]]:
        """Curve segments on the page (dot spacing 1), one list per line."""
        return [to_page(self.layout, loop_segments(lp, style)) for lp in self.loops(start)]

    def points(self, style: str = "smooth", per_segment: int = 16, start=None) -> List[List[Tuple[float, float]]]:
        """Closed polylines on the page, one per line. Useful for plotters and plots."""
        return [polyline(s, per_segment) for s in self.segments(style, start)]

    def dot_positions(self) -> List[Tuple[float, float]]:
        return [self.layout.page_xy(d) for d in self.layout.order]

    def gate_points(self, border: bool = True) -> List[Dict]:
        """Every gate once: {"pos": page (x, y), "open": bool, "dots": (dot, neighbour or None)}.

        A gate sits halfway between a dot and its neighbour. Open gates are the
        crossings (one per tree edge). border=False leaves out the gates on the
        outer edge of the shape, which have no neighbour and are always closed.
        """
        es = set(self.edges)
        seen, out = set(), []
        for d in self.layout.order:
            for dx, dy in STEPS:
                key = (2 * d[0] + dx, 2 * d[1] + dy)
                if key in seen:
                    continue
                seen.add(key)
                nb = (d[0] + dx, d[1] + dy)
                has_nb = nb in self.layout.dots
                if not has_nb and not border:
                    continue
                out.append({"pos": self.layout.page_xy((d[0] + dx / 2, d[1] + dy / 2)),
                            "open": has_nb and norm_edge(d, nb) in es,
                            "dots": (d, nb if has_nb else None)})
        return out

    # -------------------------------------------------------------- output
    def to_svg(self, path: Optional[str] = None, **kw) -> str:
        """SVG text (and write it to path if given). See kolam.render.svg for options."""
        from .render import svg
        text = svg(self, **kw)
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        return text

    def to_image(self, path: Optional[str] = None, **kw):
        """A Pillow image (and save it to path if given). Needs Pillow."""
        from .render import image
        img = image(self, **kw)
        if path:
            img.save(path)
        return img

    def to_video(self, path: str, **kw) -> str:
        """An animation of the stroke (mp4, webm, gif, webp). Needs Pillow and ffmpeg."""
        from .video import render_video
        return render_video(self, path, **kw)

    def frames(self, **kw):
        """Animation frames as Pillow images (no ffmpeg needed)."""
        from .video import iter_frames
        return iter_frames(self, **kw)

    def _repr_svg_(self):
        return self.to_svg(size=360)

    def __repr__(self):
        return (f"Kolam(layout={self.layout.name!r}, dots={len(self.layout)}, edges={len(self.edges)}, "
                f"strokes={self.strokes}, seed={self.seed})")


# ---------------------------------------------------------------- builders
def make_layout(n: Optional[int] = None, *, rows=None, shape: Optional[str] = None, size: int = 5,
                mask=None, dots=None, width: Optional[int] = None, height: Optional[int] = None,
                layout: Optional[Layout] = None, kind: str = "auto") -> Layout:
    """One layout from exactly one of: n, width+height, rows, shape, mask, dots, layout."""
    given = [x is not None for x in (n, rows, shape, mask, dots, layout)] + [width is not None]
    if sum(given) != 1:
        raise LayoutError("give exactly one of: n, width/height, rows, shape, mask, dots, layout")
    if layout is not None:
        return layout
    if n is not None:
        return Layout.square(n)
    if width is not None:
        return Layout.rect(width, height or width)
    if rows is not None:
        return Layout.from_rows(rows, layout=kind)
    if shape is not None:
        return Layout.preset(shape, size)
    if mask is not None:
        return Layout.from_mask(mask)
    return Layout.from_dots(dots, kind="square" if kind == "auto" else kind)


def generate(n: Optional[int] = None, *, rows=None, shape: Optional[str] = None, size: int = 5,
             mask=None, dots=None, width: Optional[int] = None, height: Optional[int] = None,
             layout: Optional[Layout] = None, kind: str = "auto",
             symmetry: str = "none", seed: Optional[int] = None, method: str = "fast",
             must: Optional[Iterable] = None, avoid: Optional[Iterable] = None) -> Kolam:
    """Make a random one-line kolam.

    Layout (give one): n (square), width/height, rows=[1,3,5,3,1], shape="diamond",
    mask="_._\n...\n_._", dots=[(x, y), ...] or layout=Layout(...).

    symmetry: none, mirror, mirror_y, c2, c4, d2.
    method:   "fast" (Kruskal) or "uniform" (every tree equally likely; no symmetry).
    must / avoid: edges to include / leave out, as ((x1, y1), (x2, y2)) pairs.
    """
    lay = make_layout(n, rows=rows, shape=shape, size=size, mask=mask, dots=dots,
                      width=width, height=height, layout=layout, kind=kind)
    if seed is None:
        seed = random.randrange(1 << 31)
    if symmetry != "none":
        if method == "uniform":
            raise TreeError("method='uniform' cannot be combined with symmetry")
        edges = symmetric_tree(lay, symmetry, seed, must, avoid)
    else:
        edges = random_tree(lay, seed, method, must, avoid)
    return Kolam(lay, edges, seed, symmetry)


def from_tree(layout: LayoutLike, edges: Iterable, strict: bool = True) -> Kolam:
    """A kolam from your own edges. strict=True raises TreeError if they are not a spanning tree."""
    lay = Layout.square(layout) if isinstance(layout, int) else layout
    es = [norm_edge(tuple(a), tuple(b)) for a, b in edges]
    if strict:
        es = check_tree(lay, es)
    return Kolam(lay, es)


def from_tiles(tiles: Union[str, Dict[Dot, Set[int]]]) -> Kolam:
    """A kolam from a tile grid, e.g. "a0 d1 a2 / o b0 c1". Use .diagnose() to check it."""
    t = parse_tiles(tiles) if isinstance(tiles, str) else {tuple(k): set(v) for k, v in tiles.items()}
    edges, problems = tiles_to_edges(t)
    lay = Layout(frozenset(t), "square", "tiles")
    comps = lay.components()
    if len(comps) > 1:
        problems.append(f"the dots form {len(comps)} separate groups; they cannot make one line")
    return Kolam(lay, edges, tile_problems=problems)


def from_code(code: str) -> Kolam:
    lay, edges = textio.decode(code)
    return Kolam(lay, edges)


def from_ascii(text: str, strict: bool = True) -> Kolam:
    lay, edges = textio.from_ascii(text)
    return from_tree(lay, edges, strict=strict)
