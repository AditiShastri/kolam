"""Spanning trees on a dot layout.

random_tree     randomized Kruskal ("fast") or Wilson's algorithm ("uniform":
                every spanning tree has the same chance).
symmetric_tree  Kruskal on edge orbits, so the tree has the symmetry.
check_tree      validate a tree you made, with a clear reason on failure.

Both generators accept `must` (edges to include) and `avoid` (edges to leave out).
"""

from __future__ import annotations

import random
from typing import Iterable, List, Optional, Sequence

from .layout import Dot, Edge, Layout, LayoutError, norm_edge


class TreeError(ValueError):
    """The edges are not a spanning tree of the layout, or none can be made."""


class _UF:
    def __init__(self, items):
        self.p = {x: x for x in items}

    def find(self, x):
        p = self.p
        while p[x] != x:
            p[x] = p[p[x]]
            x = p[x]
        return x

    def union(self, a, b) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        self.p[ra] = rb
        return True


def _rng(seed) -> random.Random:
    return seed if isinstance(seed, random.Random) else random.Random(seed)


def _edge_set(layout: Layout, edges: Optional[Iterable], what: str) -> List[Edge]:
    if not edges:
        return []
    allowed = set(layout.edges())
    out = []
    for a, b in edges:
        e = norm_edge(tuple(a), tuple(b))
        if e not in allowed:
            raise TreeError(f"{what} edge {e} is not between two neighbour dots of the layout")
        out.append(e)
    return sorted(set(out))


def random_tree(layout: Layout, seed=None, method: str = "fast",
                must: Optional[Iterable] = None, avoid: Optional[Iterable] = None) -> List[Edge]:
    """A random spanning tree of the layout."""
    rng = _rng(seed)
    must_e = _edge_set(layout, must, "must")
    avoid_e = set(_edge_set(layout, avoid, "avoid"))
    if set(must_e) & avoid_e:
        raise TreeError("an edge is in both must and avoid")
    if method == "uniform":
        if must_e:
            raise TreeError("method='uniform' does not support must edges; use method='fast'")
        return _wilson(layout, rng, avoid_e)
    if method != "fast":
        raise ValueError("method must be 'fast' or 'uniform'")
    pool = [[e] for e in layout.edges() if e not in avoid_e and e not in must_e]
    return _kruskal(layout, [[e] for e in must_e], pool, rng)


def symmetric_tree(layout: Layout, symmetry: str = "c4", seed=None,
                   must: Optional[Iterable] = None, avoid: Optional[Iterable] = None,
                   attempts: int = 400) -> List[Edge]:
    """A random spanning tree that the symmetry maps onto itself.

    must and avoid edges are extended by symmetry (an edge's copies are
    also required or left out).
    """
    if symmetry == "none":
        return random_tree(layout, seed, "fast", must, avoid)
    maps = layout.symmetry_maps(symmetry)
    orbits = _orbits(layout.edges(), maps)
    orbit_of = {e: i for i, o in enumerate(orbits) for e in o}
    must_e = _edge_set(layout, must, "must")
    avoid_e = _edge_set(layout, avoid, "avoid")
    must_o = sorted({orbit_of[e] for e in must_e})
    avoid_o = {orbit_of[e] for e in avoid_e}
    if set(must_o) & avoid_o:
        raise TreeError("a must edge and an avoid edge are copies of each other under the symmetry")
    rng = _rng(seed)
    forced = [orbits[i] for i in must_o]
    pool = [o for i, o in enumerate(orbits) if i not in avoid_o and i not in must_o]
    for _ in range(attempts):
        try:
            return _kruskal(layout, forced, pool, rng)
        except TreeError as err:
            if "must" in str(err):
                raise
            continue
    raise TreeError(_no_symmetric_reason(layout, symmetry))


def _orbits(edges, maps) -> List[List[Edge]]:
    seen, out = set(), []
    for e in edges:
        if e in seen:
            continue
        orb = []
        for g in maps:
            img = norm_edge(g(e[0]), g(e[1]))
            if img not in seen:
                seen.add(img)
                orb.append(img)
        out.append(orb)
    return out


def _kruskal(layout, forced, pool, rng) -> List[Edge]:
    uf = _UF(layout.dots)
    tree: List[Edge] = []
    for orb in forced:
        for a, b in orb:
            if not uf.union(a, b):
                raise TreeError(f"the must edges close a cycle at {(a, b)}")
        tree.extend(orb)
    pool = list(pool)
    rng.shuffle(pool)
    target = len(layout) - 1
    for orb in pool:
        if len(tree) == target:
            break
        saved = dict(uf.p)
        if all(uf.union(a, b) for a, b in orb):
            tree.extend(orb)
        else:
            uf.p = saved
    if len(tree) != target:
        raise TreeError("could not join every dot")
    return sorted(tree)


def _wilson(layout: Layout, rng: random.Random, avoid) -> List[Edge]:
    dots = list(layout.order)
    nbrs = {d: [v for v in layout.neighbours(d) if norm_edge(d, v) not in avoid] for d in dots}
    in_tree = {dots[rng.randrange(len(dots))]}
    nxt = {}
    for start in dots:
        u = start
        while u not in in_tree:
            if not nbrs[u]:
                raise TreeError(f"dot {u} has no usable neighbours (all its edges are avoided)")
            nxt[u] = rng.choice(nbrs[u])
            u = nxt[u]
        u = start
        while u not in in_tree:
            in_tree.add(u)
            u = nxt[u]
    return sorted(norm_edge(u, nxt[u]) for u in dots if u in nxt)


def check_tree(layout: Layout, edges: Sequence) -> List[Edge]:
    """Return the normalised tree, or raise TreeError with the reason."""
    allowed = set(layout.edges())
    norm = []
    for a, b in edges:
        e = norm_edge(tuple(a), tuple(b))
        if e not in allowed:
            raise TreeError(f"{e} is not an edge between two neighbour dots of the layout")
        norm.append(e)
    if len(set(norm)) != len(norm):
        raise TreeError("an edge appears twice")
    uf = _UF(layout.dots)
    for a, b in norm:
        if not uf.union(a, b):
            raise TreeError(f"edge {(a, b)} closes a cycle; remove it or another edge of that cycle")
    roots = {uf.find(d) for d in layout.dots}
    if len(roots) > 1:
        groups = {}
        for d in layout.order:
            groups.setdefault(uf.find(d), []).append(d)
        small = min(groups.values(), key=len)
        raise TreeError(f"the tree has {len(roots)} separate parts; for example {small[:4]} "
                        f"is not joined to the rest (a spanning tree of {len(layout)} dots has "
                        f"{len(layout) - 1} edges, this one has {len(norm)})")
    return sorted(norm)


def is_tree(layout: Layout, edges: Sequence) -> bool:
    try:
        check_tree(layout, edges)
        return True
    except TreeError:
        return False


def _no_symmetric_reason(layout: Layout, symmetry: str) -> str:
    base = f"no spanning tree with {symmetry} symmetry exists on the shape {layout.name!r}"
    if layout.kind == "staggered" and symmetry in ("mirror", "mirror_y", "d2", "d4"):
        return (base + ": on a staggered layout, a left-right or top-bottom mirror line passes "
                "through dots that are not neighbours, so the tree would need a cycle. "
                "Use c2 or c4 instead.")
    if symmetry == "d4":
        return base + ": a diagonal mirror would force a cycle. Use c4 or d2."
    if symmetry in ("c2", "c4", "d2"):
        return (base + ": the centre of the shape must be a dot (or, for mirrors, an edge on "
                "the mirror line). Try a shape with an odd number of dots across.")
    return base
