"""Follow the line, using only which gates are open (no coordinates).

A walk state is (dot, gate, dir): "at this gate of this tile, moving
round the dot in direction dir" (+1 = E->S->W->N, clockwise on screen).
From gate a the line moves to the next gate b of the same tile.

* b closed: the line turns back round the same dot.
* b open:   the line crosses straight to the neighbour's tile, arriving
            at the opposite gate, and its direction flips (as in a figure 8).

This step rule is a permutation of the finite set of states, so every
walk returns to its start: each line is closed. Each line is found twice
(once in each direction); the copy with the same tile segments is dropped.
"""

from __future__ import annotations

from typing import Dict, FrozenSet, List, NamedTuple, Optional, Sequence, Set, Tuple

from .layout import Dot, Edge, Layout, STEPS, GATE_NAMES
from .tiles import open_gates


class Move(NamedTuple):
    dot: Dot        # tile the line is on
    a: int          # gate it leaves from
    b: int          # gate it reaches
    dir: int        # +1 clockwise, -1 anticlockwise (on screen)
    cross: bool     # True if gate b is open (the line crosses to the next tile)


def trace(layout: Layout, edges: Sequence[Edge], start: Optional[Tuple[Dot, int, int]] = None) -> List[List[Move]]:
    """All closed lines as lists of moves.

    start=(dot, gate, dir) sets where the first line begins.
    """
    op = open_gates(edges)

    def step(d, a, dr):
        b = (a + dr) % 4
        if b in op.get(d, ()):
            dx, dy = STEPS[b]
            return Move(d, a, b, dr, True), ((d[0] + dx, d[1] + dy), (b + 2) % 4, -dr)
        return Move(d, a, b, dr, False), (d, b, dr)

    seen: Set[Tuple[Dot, FrozenSet[int]]] = set()
    loops: List[List[Move]] = []
    starts = []
    if start is not None:
        d, g, dr = start
        if d not in layout.dots or g not in range(4) or dr not in (1, -1):
            raise ValueError("start must be (dot in the layout, gate 0-3, dir +1 or -1)")
        starts.append((tuple(d), g, dr))
    starts += [(d, a, 1) for d in layout.order for a in range(4)]
    for st in starts:
        d, a, dr = st
        b = (a + dr) % 4
        if (d, frozenset((a, b))) in seen:
            continue
        state, walk = st, []
        while True:
            mv, state = step(*state)
            walk.append(mv)
            seen.add((mv.dot, frozenset((mv.a, mv.b))))
            if state == st:
                break
        loops.append(walk)
    return loops


def describe_move(m: Move) -> str:
    side = GATE_NAMES[m.b]
    turn = "clockwise" if m.dir > 0 else "anticlockwise"
    if m.cross:
        dx, dy = STEPS[m.b]
        return f"at dot {m.dot}, go {turn} to its {side} gate and cross to dot {(m.dot[0] + dx, m.dot[1] + dy)}"
    return f"at dot {m.dot}, go {turn} round its {side} side"
