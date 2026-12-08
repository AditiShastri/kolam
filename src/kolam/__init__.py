"""kolam: one-line (sikku) kolams from spanning trees.

    import kolam
    k = kolam.generate(7, symmetry="c4", seed=27)
    k.strokes            # 1, always, for a spanning tree
    k.to_svg("k.svg")
    k.to_image("k.png")
    k.to_video("k.mp4", speed=3, phases=["dots", "stroke"])

The rule: put a dot grid down, choose a spanning tree of the dots, and open
a gate on every tree edge. At an open gate the line crosses; at a closed
gate it turns back. A tree has no cycles, so every crossing joins two
separate loops, and n dots give exactly one closed line.
"""

from .core import Kolam, from_ascii, from_code, from_tiles, from_tree, generate, make_layout
from .count import count_trees
from .layout import PRESETS, SYMMETRIES, Layout, LayoutError, register_preset
from .tiles import PRIMITIVES, TileError
from .textio import CodeError
from .tree import TreeError, check_tree, is_tree, random_tree, symmetric_tree

__version__ = "0.1.1"

__all__ = [
    "Kolam", "Layout", "generate", "from_tree", "from_tiles", "from_code", "from_ascii",
    "make_layout", "count_trees", "random_tree", "symmetric_tree", "check_tree", "is_tree",
    "register_preset", "PRESETS", "SYMMETRIES", "PRIMITIVES",
    "LayoutError", "TreeError", "TileError", "CodeError",
]
