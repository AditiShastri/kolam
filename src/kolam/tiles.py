"""Tiles and gates.

Each dot owns a tile with 4 gates: E, S, W, N (gate index 0..3). A tree
edge opens the gate between its two dots. The open gates of a tile pick
its primitive:

    circle  no gate open
    a       1 gate
    b       2 gates next to each other
    c       2 opposite gates
    d       3 gates
    e       4 gates

Notation: a primitive letter plus the number of clockwise quarter turns
from its base position, e.g. "b1". Base positions: a0 = E open,
b0 = E+S, c0 = E+W, d0 = E+S+W, e0 = all. Or 4 flags in N E S W order,
e.g. "0110" (E and S open).
"""

from __future__ import annotations

from collections import Counter
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from .layout import Dot, Edge, Layout, STEPS, gate_of, norm_edge

PRIMITIVES = ("circle", "a", "b", "c", "d", "e")
_BASE = {"circle": frozenset(), "a": frozenset({0}), "b": frozenset({0, 1}),
         "c": frozenset({0, 2}), "d": frozenset({0, 1, 2}), "e": frozenset({0, 1, 2, 3})}
_NESW = (3, 0, 1, 2)          # flag string position -> gate index


class TileError(ValueError):
    """A tile description cannot be read."""


def open_gates(edges: Iterable[Edge]) -> Dict[Dot, Set[int]]:
    op: Dict[Dot, Set[int]] = {}
    for a, b in edges:
        k = gate_of(a, b)
        op.setdefault(a, set()).add(k)
        op.setdefault(b, set()).add((k + 2) % 4)
    return op


def classify(gates: Iterable[int]) -> Tuple[str, int]:
    """(primitive, quarter turns) for a set of open gate indices."""
    g = frozenset(gates)
    for name, base in _BASE.items():
        for r in range(4):
            if frozenset((k + r) % 4 for k in base) == g:
                return name, r
    raise TileError(f"bad gate set {set(g)}")


def gates_of(name: str, turns: int = 0) -> Set[int]:
    if name not in _BASE:
        raise TileError(f"unknown primitive {name!r}; use one of {PRIMITIVES}")
    return {(k + turns) % 4 for k in _BASE[name]}


def tile_code(gates: Iterable[int]) -> str:
    name, r = classify(gates)
    return "o" if name == "circle" else f"{name}{r}"


def flags_nesw(gates: Iterable[int]) -> str:
    g = set(gates)
    return "".join("1" if k in g else "0" for k in _NESW)


def parse_tile(tok: str) -> Optional[Set[int]]:
    """Gate set from 'b1', 'o' (circle), '0110' (N E S W flags); '_' (also '.' or '-') = no dot."""
    t = tok.strip()
    if t in (".", "-", "_"):
        return None
    if t in ("o", "circle", "O"):
        return set()
    if len(t) == 4 and set(t) <= {"0", "1"}:
        return {_NESW[i] for i, ch in enumerate(t) if ch == "1"}
    name, rest = t[0].lower(), t[1:] or "0"
    if name not in "abcde" or not rest.isdigit():
        raise TileError(f"cannot read tile {tok!r}; use e.g. 'a0', 'b1', 'o' or flags like '0110'")
    return gates_of(name, int(rest))


def parse_tiles(text: str) -> Dict[Dot, Set[int]]:
    """A tile grid: rows on lines (or separated by '/'), tiles separated by spaces."""
    rows = [r for r in text.replace("/", "\n").strip().splitlines() if r.strip()]
    out: Dict[Dot, Set[int]] = {}
    for y, row in enumerate(rows):
        for x, tok in enumerate(row.split()):
            g = parse_tile(tok)
            if g is not None:
                out[(x, y)] = g
    if not out:
        raise TileError("the tile grid is empty")
    return out


def counts(layout: Layout, edges: Iterable[Edge]) -> Dict[str, int]:
    op = open_gates(edges)
    c = Counter(classify(op.get(d, set()))[0] for d in layout.dots)
    return {p: c.get(p, 0) for p in PRIMITIVES}


# ------------------------------------------------------------------ doctor
def tiles_to_edges(tiles: Dict[Dot, Set[int]]) -> Tuple[List[Edge], List[str]]:
    """Edges from tile gates, plus a list of problems (gates that do not agree)."""
    problems, edges = [], set()
    for d, gs in tiles.items():
        for k in gs:
            dx, dy = STEPS[k]
            nb = (d[0] + dx, d[1] + dy)
            if nb not in tiles:
                problems.append(f"tile {d} opens its {'ESWN'[k]} gate, but there is no dot there")
            elif (k + 2) % 4 not in tiles[nb]:
                problems.append(f"tile {d} opens its {'ESWN'[k]} gate, but tile {nb} keeps "
                                f"its {'ESWN'[(k + 2) % 4]} gate closed")
            else:
                edges.add(norm_edge(d, nb))
    return sorted(edges), sorted(set(problems))


def repair_plan(layout: Layout, edges: Sequence[Edge]) -> Dict[str, List[Edge]]:
    """Gate changes that turn the edges into a spanning tree (so: one line).

    close: edges that sit on a cycle (one per independent cycle)
    open:  edges that join separate parts
    The plan is always valid; it is not always the shortest possible.
    """
    parent = {d: d for d in layout.dots}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    close = []
    for a, b in sorted(edges):
        ra, rb = find(a), find(b)
        if ra == rb:
            close.append((a, b))
        else:
            parent[ra] = rb
    have = set(edges)
    add = []
    for e in layout.edges():
        if e in have:
            continue
        ra, rb = find(e[0]), find(e[1])
        if ra != rb:
            parent[ra] = rb
            add.append(e)
    return {"close": close, "open": add}
