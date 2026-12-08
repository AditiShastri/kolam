"""Counting kolams, fair random sampling, and a drawing guide.

Run:  python 08_counting_and_steps.py
"""
import kolam

# How many different one-line kolams fit on a shape? (one per spanning tree)
for n in range(2, 7):
    print(f"{n}x{n} grid: {kolam.count_trees(kolam.Layout.square(n)):,} kolams")
print(f"1-3-5-3-1 diamond: {kolam.count_trees(kolam.Layout.from_rows([1, 3, 5, 3, 1])):,} kolams")

# method="uniform" gives every possible kolam the same chance (Wilson's algorithm).
# On a 2x2 grid there are 4 kolams; each should come up about 25% of the time.
seen = {}
for seed in range(4000):
    code = kolam.generate(2, method="uniform", seed=seed).code
    seen[code] = seen.get(code, 0) + 1
print("\n2x2 uniform sampling:", [f"{c / 4000:.0%}" for c in seen.values()])

# Step-by-step drawing guide for the line
k = kolam.generate(3, seed=1)
print(f"\nDrawing guide ({len(k.steps())} steps), first 6:")
for i, step in enumerate(k.steps()[:6], 1):
    print(f"{i:2}. {step}")

# The line as points (for plotters, matplotlib, a robot arm ...)
pts = k.points()[0]
print(f"\nthe line has {len(pts)} points; first three: {[tuple(round(v, 3) for v in p) for p in pts[:3]]}")
