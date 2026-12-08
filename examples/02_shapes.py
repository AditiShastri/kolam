"""Dot layouts: squares, rows, presets, masks and your own shapes.

Run:  python 02_shapes.py
"""
from pathlib import Path

import kolam

OUT = Path(__file__).parent / "output"
OUT.mkdir(exist_ok=True)

examples = {
    # rows of dots, centred. All odd (or all even) lengths -> rows line up.
    "diamond_rows": kolam.generate(rows=[1, 3, 5, 7, 5, 3, 1], seed=1),
    # lengths that alternate odd/even -> each row sits half a step to the side
    "staggered_rows": kolam.generate(rows=[1, 2, 3, 4, 3, 2, 1], seed=2),
    # a rectangle
    "rectangle": kolam.generate(width=9, height=5, seed=3),
    # a text mask: X = dot, . = no dot (holes are fine)
    "mask_with_hole": kolam.generate(mask="""
XXXXXXX
XXXXXXX
XX...XX
XX...XX
XXXXXXX
XXXXXXX
""", seed=4),
    # built-in presets
    "heart": kolam.generate(shape="heart", size=13, seed=5),
    "hexagon": kolam.generate(shape="hexagon", size=4, seed=6),
}

# Add your own preset: a function that takes a size and returns a Layout.
kolam.register_preset("arrow", lambda size: kolam.Layout.from_rows([1, 3, 5] + [1] * size))
examples["arrow"] = kolam.generate(shape="arrow", size=4, seed=7)

print("presets:", sorted(kolam.PRESETS))
for name, k in examples.items():
    print(f"{name:16} dots={len(k.layout):3}  strokes={k.strokes}  layout={k.layout.kind}")
    k.to_image(OUT / f"shape_{name}.png", size=500, theme="paper")

# A shape whose dots are not all connected cannot be one line:
try:
    kolam.generate(mask="XX.XX")
except kolam.LayoutError as e:
    print("\nrefused as expected:", e)
