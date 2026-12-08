"""Quick start: make one kolam, look at it, and save it.

Run:  python 01_quickstart.py
Needs: pip install "kolam[image]"   (Pillow, for the PNG)
"""
from pathlib import Path

import kolam

OUT = Path(__file__).parent / "output"
OUT.mkdir(exist_ok=True)

# A 7 x 7 dot grid with 4-fold (quarter-turn) symmetry.
# The same seed always gives the same kolam.
k = kolam.generate(7, symmetry="c4", seed=27)

print(k)                                   # short summary
print("strokes:", k.strokes)               # 1: the whole kolam is one line
print("symmetry:", k.symmetry)             # symmetries it really has
print("primitives:", k.primitive_counts)   # how many tiles of each kind
print("share code:", k.code)               # a short string that stores this kolam

k.to_svg(OUT / "quickstart.svg")                       # no dependencies
k.to_image(OUT / "quickstart.png", size=800)           # needs Pillow
k.to_image(OUT / "quickstart_paper.png", size=800, theme="paper", style="sharp")

print("saved to", OUT)
