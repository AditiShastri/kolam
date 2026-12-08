"""Show the spanning tree and the gates next to (or under) the kolam.

Run:  python 06_tree_and_gates.py
"""
from pathlib import Path

import kolam

OUT = Path(__file__).parent / "output"
OUT.mkdir(exist_ok=True)

k = kolam.generate(7, symmetry="c4", seed=27)

# view: "kolam" (default), "overlay", "tree" or "side_by_side"
for view in ["kolam", "overlay", "tree", "side_by_side"]:
    k.to_image(OUT / f"view_{view}.png", view=view, size=700, theme="paper", tree_opacity=1)

# Gates: open = square (the line crosses), closed = small cross (the line turns back)
k.to_image(OUT / "gates_all.png", show_gates=True, size=700)
k.to_image(OUT / "gates_open_only.png", show_gates="open", view="overlay", size=700)
k.to_image(OUT / "gates_side_by_side.png", view="side_by_side", show_gates=True,
           gate_border=False, size=1000, theme="paper", tree_opacity=1)

# A tall version for a phone (tree on top, kolam below)
k.to_image(OUT / "reel_still.png", view="side_by_side", aspect="9:16", size=1080, show_gates=True)

# The same data as numbers
g = k.gate_points()
print(f"{len(g)} gates, {sum(x['open'] for x in g)} open (= {len(k.edges)} tree edges)")
print("first gate:", g[0])
