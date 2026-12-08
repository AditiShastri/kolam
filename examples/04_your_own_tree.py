"""Make a kolam from your own spanning tree (edge list or ASCII art).

Run:  python 04_your_own_tree.py
"""
from pathlib import Path

import kolam

OUT = Path(__file__).parent / "output"
OUT.mkdir(exist_ok=True)

# 1. An edge list. Dots are (x, y); y goes down. 9 dots need 8 edges.
edges = [((0, 0), (1, 0)), ((1, 0), (2, 0)), ((1, 0), (1, 1)), ((0, 1), (1, 1)),
         ((1, 1), (2, 1)), ((1, 1), (1, 2)), ((0, 2), (1, 2)), ((1, 2), (2, 2))]
k = kolam.from_tree(3, edges)
print("edge list -> strokes:", k.strokes)
print(k.tile_grid(), "\n")

# 2. ASCII art: 'o' = dot, '-' and '|' = tree edges.
k2 = kolam.from_ascii("""
o-o-o-o
|
o-o-o o
|     |
o o-o-o
| | |
o-o o-o
""")
print("ascii -> strokes:", k2.strokes)
k2.to_image(OUT / "own_tree.png", size=500, view="side_by_side", theme="paper")

# 3. Mistakes give a clear reason.
try:
    kolam.from_ascii("o-o\n| |\no-o")            # a square: closes a cycle
except kolam.TreeError as e:
    print("\nnot a tree:", e)
try:
    kolam.from_tree(3, edges[:-1])               # one edge missing
except kolam.TreeError as e:
    print("not a tree:", e)

# 4. Print any kolam's tree as ASCII, and share it as a short code.
k3 = kolam.generate(5, symmetry="c4", seed=3)
print("\n" + k3.ascii())
code = k3.code
print("code:", code)
print("same kolam back from the code:", kolam.from_code(code).edges == k3.edges)
