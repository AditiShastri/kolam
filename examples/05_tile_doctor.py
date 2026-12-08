"""Kolam doctor: check tiles (for example copied from a hand drawing) and fix them.

Tiles: a primitive letter + clockwise quarter turns, 'o' for a circle.
  a = 1 gate open, b = 2 side by side, c = 2 opposite, d = 3, e = 4
Or N E S W flags, for example 0110 = E and S open.

Run:  python 05_tile_doctor.py
"""
from pathlib import Path
from pprint import pprint

import kolam

OUT = Path(__file__).parent / "output"
OUT.mkdir(exist_ok=True)

# Four tiles that close a loop: the gates form a cycle, so the kolam breaks in two.
k = kolam.from_tiles("b0 b1\nb3 b2")
print("strokes:", k.strokes)
pprint(k.diagnose())
k.to_image(OUT / "doctor_before.png", size=400, theme="paper")   # each line in its own colour

fixed = k.repaired()
print("\nafter repair, strokes:", fixed.strokes)
fixed.to_image(OUT / "doctor_after.png", size=400, theme="paper")

# Tiles that do not agree with their neighbours are reported too.
bad = kolam.from_tiles("a0 o\no o")
print("\nproblems:")
for p in bad.verify()["problems"]:
    print(" -", p)

# Round trip: any kolam's tiles can be read back in.
k2 = kolam.generate(5, seed=8)
print("\n" + k2.tile_grid())
print("same edges back:", kolam.from_tiles(k2.tile_grid()).edges == k2.edges)
