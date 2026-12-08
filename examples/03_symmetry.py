"""Symmetric kolams, and what happens when a symmetry is impossible.

Run:  python 03_symmetry.py
"""
from pathlib import Path

import kolam

OUT = Path(__file__).parent / "output"
OUT.mkdir(exist_ok=True)

# none, mirror (left-right), mirror_y (top-bottom), c2 (half turn),
# c4 (quarter turns), d2 (both mirrors)
for sym in kolam.SYMMETRIES:
    k = kolam.generate(9, symmetry=sym, seed=11)
    print(f"{sym:9} -> has {k.symmetry}")
    k.to_image(OUT / f"symmetry_{sym}.png", size=500)

# Which symmetries can a shape use?
print("\nheart can use:", kolam.Layout.preset("heart", 13).symmetries())
print("7x7 can use:  ", kolam.Layout.square(7).symmetries())
print("6x6 can use:  ", kolam.Layout.square(6).symmetries())

# Some requests are impossible. The error says why.
for args in [dict(n=6, symmetry="c4"),                    # even grid: no centre dot
             dict(rows=[1, 2, 3, 2, 1], symmetry="mirror")]:  # staggered + mirror
    try:
        kolam.generate(**args)
    except (kolam.TreeError, kolam.LayoutError) as e:
        print("\nnot possible:", e)
