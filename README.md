# kolam

One-line (sikku) kolams from spanning trees. Generate them, check them, draw them, animate them.

```python
import kolam

k = kolam.generate(7, symmetry="c4", seed=27)
k.strokes                      # 1 (always, for a spanning tree)
k.to_svg("kolam.svg")
k.to_image("kolam.png", size=800)
k.to_video("kolam.mp4", speed=4, phases=["dots", "stroke"], ghost=0.12)
```

## Examples

The `examples/` folder has 8 short scripts, from a first kolam to videos. Run them from that folder;
the pictures and videos go to `examples/output/`. See `examples/README.md` for the list.

```
cd examples
python 01_quickstart.py
```

## The idea

1. Put down a grid of dots (pulli).
2. Choose a **spanning tree** of the dots: edges between neighbour dots that join every dot, with no cycle.
3. Each dot gets a tile with 4 gates (E, S, W, N). Open the gate on every tree edge.
4. Draw the line: at an open gate it **crosses** to the next dot; at a closed gate it **turns back**.

With all gates closed, each dot has its own small loop. Each tree edge joins two different loops
into one, because a tree has no cycle. So *n* dots and *n − 1* tree edges give exactly **one closed line**.

## Install

```
pip install .              # core: no dependencies (SVG output)
pip install ".[image]"     # adds Pillow for PNG images and video frames
```

Video output also needs [ffmpeg](https://ffmpeg.org) on your PATH (or pass `ffmpeg="/path/to/ffmpeg"`).

## Dot layouts

Give exactly one of these to `generate()`:

| Argument | Example | Layout |
|---|---|---|
| `n` | `generate(7)` | 7 × 7 square |
| `width`, `height` | `generate(width=9, height=5)` | rectangle |
| `rows` | `generate(rows=[1, 3, 5, 3, 1])` | rows of dots, centred |
| `shape` | `generate(shape="heart", size=13)` | a preset |
| `mask` | `generate(mask="XXX\nX.X\nXXX")` | `X` = dot (holes are fine) |
| `dots` | `generate(dots=[(0, 0), (1, 0), (1, 1)])` | any connected set |
| `layout` | `generate(layout=kolam.Layout.square(5))` | a `Layout` object |

**Rows:** if all row lengths are odd (or all even), the rows line up on a square grid.
If they alternate (`[1, 2, 3, 2, 1]`), each row sits half a step to the side: a
**staggered** layout. That is the same square grid turned 45°, so the same rules work.

**Presets:** `square`, `diamond`, `staggered-diamond`, `plus`, `hexagon`, `circle`, `heart`, `star`.
Add your own:

```python
kolam.register_preset("arrow", lambda size: kolam.Layout.from_rows([1, 3, 5] + [1] * size))
```

## Trees

```python
kolam.generate(7, symmetry="c4", seed=3)               # 4-fold turn symmetry
kolam.generate(9, method="uniform", seed=3)            # every tree equally likely (Wilson)
kolam.generate(7, must=[((3, 3), (4, 3))], avoid=[((0, 0), (1, 0))])
```

Symmetries: `none`, `mirror` (left-right), `mirror_y`, `c2` (half turn), `c4` (quarter turns), `d2` (both mirrors).
The library tells you when a symmetry is impossible, and why:

* Turns need the centre of the shape to be a dot (for example, an odd-sized square).
* A diagonal mirror is never possible: it would force a cycle.
* Staggered layouts cannot use mirrors, for the same reason. Use `c2` or `c4`.

Your own tree:

```python
k = kolam.from_tree(3, [((0, 0), (1, 0)), ((1, 0), (2, 0)), ((1, 0), (1, 1)), ((1, 1), (1, 2)),
                        ((0, 1), (1, 1)), ((1, 1), (2, 1)), ((0, 2), (1, 2)), ((1, 2), (2, 2))])
```

`from_tree` raises `TreeError` with the reason: the edge that closes a cycle, or the dots that are not joined.

## Inspect

```python
k.edges               # tree edges
k.gates               # open gates per dot: 0 E, 1 S, 2 W, 3 N
k.tiles               # primitive per dot, e.g. "b1" (letter + clockwise quarter turns) or "o"
k.tile_grid()         # the tiles as text
k.primitive_counts    # {'circle': 0, 'a': 16, 'b': 12, 'c': 8, 'd': 12, 'e': 1}
k.strokes             # number of separate lines
k.symmetry            # symmetries the kolam actually has
k.steps()             # drawing guide, one step per move
k.points()            # polylines on the page (dots at whole-number positions)
k.verify()            # report: is_tree, one_line, problems
```

Primitives: `circle` (no gate open), `a` (1), `b` (2 next to each other), `c` (2 opposite), `d` (3), `e` (4).

## Text formats

```python
code = k.code                  # "K1.AQAAAAcH________Aek49ZiX6lu7Hh0J"
kolam.from_code(code)          # the same kolam

print(k.ascii())               # the tree as text
kolam.from_ascii("""
o-o-o
|   |
o o-o
| |
o o-o
""")
```

## Kolam doctor

Read tiles back in (for example from a hand drawing) and check them:

```python
f = kolam.from_tiles("b0 b1\nb3 b2")     # or N E S W flags: "0110 0011 / 1100 1001"
f.strokes        # 2
f.diagnose()     # {'is_tree': False, 'repair': {'close': [((1, 0), (1, 1))], 'open': []}, ...}
f.repaired()     # a copy with the repair applied: 1 stroke
```

The repair always gives one line. It is not always the smallest possible change.

## Images

```python
k.to_svg("k.svg", style="smooth")                 # no dependencies
k.to_svg("k.svg", animate=6)                      # CSS stroke animation (browsers)
k.to_image("k.png", size=1200, theme="paper")     # Pillow
```

Options (SVG and images): `style` (`"smooth"` or `"sharp"`), `view`, `size`, `aspect` (`"1:1"`, `"9:16"`,
`"16:9"`, `"4:5"`, `"3:2"`), `theme` (`"floor"`, `"paper"`, `"chalk"`, `"transparent"`),
`background`, `line_color`, `dot_color`, `tree_color`, `line_width`, `dot_radius`,
`show_dots`, `margin`, `start`.

`smooth` is one flowing curve with right-angle crossings. `sharp` shows the tile primitives as drawn by hand.

## Showing the spanning tree

| `view` | Shows |
|---|---|
| `"kolam"` | the line and the dots (default) |
| `"overlay"` | the tree under the line (same as `show_tree=True`) |
| `"tree"` | only the dots and the tree |
| `"side_by_side"` | the tree in one panel, the kolam in the other: left/right, or top/bottom for a tall `aspect` such as `"9:16"` |

```python
k.to_image("both.png", view="side_by_side", theme="paper")
k.to_svg("tree.svg", view="tree", tree_width=1.6, tree_opacity=1)
k.to_image("overlay.png", view="overlay", tree_dash=True)
```

Tree look: `tree_color`, `tree_width` (a share of `line_width`, default 0.8), `tree_opacity` (default 0.8),
`tree_dash`. All of these also work for video.

## Showing the gates

Each dot has 4 gates, halfway to its neighbours. A tree edge opens the gate between its two dots,
and the line crosses there. Every other gate is closed, and the line turns back there.

```python
k.to_image("gates.png", show_gates=True)                 # open = square, closed = small cross
k.to_svg("crossings.svg", show_gates="open")             # only the crossings
k.to_image("g.png", view="side_by_side", show_gates=True, gate_border=False)
k.gate_points()      # [{'pos': (0.5, 0.0), 'open': True, 'dots': ((0, 0), (1, 0))}, ...]
```

| Option | Meaning |
|---|---|
| `show_gates` | `False` (default), `True` / `"all"`, `"open"` or `"closed"` |
| `gate_size` | half the marker size, in dot spacings (default 0.09) |
| `gate_border` | `False` leaves out the gates on the outer edge (no neighbour, always closed) |
| `gate_open_color`, `gate_closed_color` | marker colours (each theme has its own) |

In a video with a `tree` phase, each open gate appears when its tree edge grows past it.

## Video

```python
k.to_video("k.mp4", speed=4, fps=30, easing="natural",
           phases=["dots", "tree", "stroke"], ghost=0.12, pen_head=True,
           hold_start=0.4, hold_end=1.5, size=1080, aspect="9:16")
k.to_video("overlay.webm", theme="transparent")   # VP9 with transparency
k.to_video("loop.gif", size=480, fps=20)
for frame in k.frames(duration=5):                # Pillow images, no ffmpeg needed
    ...
```

| Option | Meaning |
|---|---|
| `duration` | seconds for the stroke (default 6), **or** |
| `speed` | dots per second: big and small kolams are drawn at the same pace |
| `fps` | frames per second |
| `easing` | `linear`, `ease-in-out`, or `natural` (slower on tight turns, like a hand) |
| `phases` | any of `dots`, `tree`, `stroke`, in that order. In the `tree` phase the tree grows edge by edge from the centre |
| `view` | `kolam`, `overlay`, `tree` or `side_by_side` (see above) |
| `tree_after` | while the stroke draws: `keep`, `fade` or `hide` the tree. Default: `fade` for the `kolam` view, `keep` for the others |
| `tree_fade_time` | seconds for the fade (default 1) |
| `show_gates` | gate markers, as for images (see above) |
| `dots_time`, `tree_time` | seconds for the dots and tree phases |
| `hold_start`, `hold_end` | pauses (seconds) |
| `ghost` | 0–1: a faint guide of the full line under the stroke |
| `pen_head`, `pen_color`, `pen_radius` | a dot at the pen tip |
| `start` | `(dot, gate, dir)`: where the pen starts (gate 0 E, 1 S, 2 W, 3 N; dir +1 clockwise) |
| `crf`, `preset` | quality and speed for MP4 (H.264, default `veryfast`) and WebM (VP9) |
| `loop` | GIF/WebP: 0 = forever |

Formats: `.mp4` (H.264), `.webm` (VP9, transparency), `.mov` (ProRes 4444, transparency),
`.gif` (ffmpeg two-pass palette), `.webp`. All image options also apply.

## Counting

```python
kolam.count_trees(kolam.Layout.square(5))   # 557568000 one-line kolams on a 5 x 5 grid
```

## Scope

* Kolams on grid dots with 4 gates per dot, drawn as one closed line.
* Broken-line kolams and other kolam families are not covered.

## Background and references

### Where the idea comes from

The rule in this library ("open a gate on each tree edge, and the loops merge into one") is a known
fact from knot theory and from the study of mirror curves. This library applies it to sikku kolams
and makes it easy to use. The sources below explain the same idea from different sides.

**Mirror curves (the closest match to this library).** Paulus Gerdes found that many Tamil threshold
designs and Tchokwe (Angola) sand drawings can be made by bouncing a light ray between two-sided mirrors
placed on a grid. Slavik Jablan wrote down the rule this library depends on: a mirror placed where two
different curves cross joins them into one curve, and a mirror placed where one curve crosses itself can
split it in two. A spanning tree is exactly a choice that only ever joins different curves.

- P. Gerdes, *On ethnomathematical research and symmetry*, Symmetry: Culture and Science 1(2), 154–170, 1990.
- P. Gerdes, [*Mirror designs and mirror curves*](https://www.mi.sanu.ac.rs/vismath/paulus/pg1.htm) (Visual Mathematics).
- P. Gerdes, [*Lunda Geometry: Mirror Curves, Designs, Knots, Polyominoes, Patterns, Symmetries*](https://www.sahistory.org.za/sites/default/files/archive-files3/paulus_gerdes_lunda_geometry_mirror_curves_desbook4you.pdf), 2007.
- S. Jablan, [*Mirror Curves*](https://www.mi.sanu.ac.rs/vismath/mir/mir.htm) (Visual Mathematics), and [*Mirror Curves*, Bridges 2001](https://archive.bridgesmathart.org/2001/bridges2001-233.html).
- S. Jablan, L. Radović, R. Sazdanović, A. Zeković, [*Mirror-Curves and Knot Mosaics*](https://arxiv.org/abs/1106.3784), 2011.

**Knot theory: medial graphs and spanning trees.** Put a crossing on every edge of a planar graph and you
get its *medial graph*, which is a knot or link diagram. Choosing, edge by edge, whether to cross or to
turn back is called resolving the diagram, and the resolutions with a single loop correspond to spanning
trees. Celtic knotwork is built the same way.

- M. B. Thistlethwaite, *A spanning tree expansion of the Jones polynomial*, Topology 26(3), 297–309, 1987.
- D. S. Silver, S. G. Williams, [*On the Component Number of Links from Plane Graphs*](https://arxiv.org/abs/1408.6815), 2014. Gives the number of loops when *every* gate is open (for example, an n × n grid gives n loops).
- J. L. Gross, T. W. Tucker, [*A Celtic Framework for Knots and Links*](https://link.springer.com/article/10.1007/s00454-010-9257-0), Discrete & Computational Geometry 46, 2011.
- E. D. Demaine, M. L. Demaine, P. Taslakian, G. T. Toussaint, *Sand drawings and Gaussian graphs*, Journal of Mathematics and the Arts 1(2), 125–132, 2007.

### Kolam mathematics and computing

- M. Ascher, [*The Kolam Tradition*](https://doi.org/10.1511/2002.13.56), American Scientist 90(1), 2002. A good first read.
- G. Siromoney, R. Siromoney, K. Krithivasan, *Array grammars and kolam*, Computer Graphics and Image Processing 3, 63–82, 1974. The first computer-science work on kolams.
- K. Yanagisawa, S. Nagata, *Fundamental Study on Design System of Kolam Pattern*, Forma 22, 31–46, 2007. Square unit tiles with "crossing" or "not crossing" between neighbour dots: the same tile idea used here.
- Y. Ishimoto, *Solving infinite kolam in knot theory*, Forma 22, 15–30, 2007.
- T. Robinson, *Extended pasting scheme for kolam pattern generation*, Forma 22, 55–64, 2007.
- [*How Many Loops Kolam Loop Pattern Consists of*](https://www.researchgate.net/publication/283671221_How_Many_Loops_Kolam_Loop_Pattern_Consists_of), Forma 30, 9–18, 2015. Counts loops with matrices on the medial graph, and shows how to change a multi-loop kolam into a single-loop one.
- V. Gopalan, B. K. VanLeeuwen, [*A Topological Approach to Creating any Pulli Kolam, an Artform from Southern India*](https://arxiv.org/abs/1503.02130), Forma 30, 35–41, 2015. Loops around dots joined by bonds.
- V. Gopalan, [*Symmetry Classification and Enumeration of Square-Tile Sikku Kolams*](https://arxiv.org/abs/2304.14134), 2023. Counts square-tile sikku kolams in each symmetry class.
- T. Bharathi, S. D. Sharma, et al., [*Kolam Simulation using Angles at Lattice Points*](https://arxiv.org/abs/2307.02144), 2023. Single-loop (Brahmamudi) kolams as turning angles at each dot, drawn with turtle moves.
- S. Naranan, [*Kolam Designs Based on Fibonacci Numbers, Part IV: Evolution of Loops*](https://www.researchgate.net/publication/316487781_KOLAM_DESIGNS_BASED_ON_FIBONACCI_NUMBERS_Part_IV_Evolution_of_Loops_KOLAM_DESIGNS_BASED_ON_FIBONACCI_NUMBERS_Part_IV_Evolution_of_Loops). Splicing modules into a single loop.
- S. K. Chakraborty, A. Manna, [*Extending Hridaya Kolam to Even-Ordered Dot Patterns and Their Applications*](https://arxiv.org/abs/2507.02874), 2025, and [*Extending Hridaya Kolam to Multiple Loops*](https://arxiv.org/abs/2510.18907), 2025. Eulerian circuits for radial kolams.
- N.-H. Tran, T. Waring, S. Atmaca, B. A. Beheim, [*Entropy trade-offs in artistic design: A case study of Tamil kolam*](https://doi.org/10.1017/ehs.2021.14), Evolutionary Human Sciences 3, e23, 2021. 3,139 real kolams by 192 women.
- [*Pulli Kolam: A Traditional South Indian Craft Practice for Representing Data*](https://arxiv.org/abs/2603.02343), 2026.

### Algorithms used in the code

- J. B. Kruskal, *On the shortest spanning subtree of a graph and the traveling salesman problem*, Proceedings of the AMS 7(1), 48–50, 1956. Random trees (`method="fast"`), and symmetric trees by running it on edge orbits.
- D. B. Wilson, *Generating random spanning trees more quickly than the cover time*, STOC 1996, 296–303. Uniform random trees (`method="uniform"`).
- G. Kirchhoff, 1847, the matrix-tree theorem: the number of spanning trees is a determinant of the graph's Laplacian (`count_trees`).
- E. H. Bareiss, *Sylvester's identity and multistep integer-preserving Gaussian elimination*, Mathematics of Computation 22, 565–578, 1968. Exact integer determinants in `count_trees`.
- C. Jordan, *Sur les assemblages de lignes*, Journal für die reine und angewandte Mathematik 70, 185–190, 1869. Every tree has a centre (one dot or one edge), which is why some symmetries are impossible.

### Other kolam software

- [nhtran93/kolam](https://github.com/nhtran93/kolam) (R): makes, analyses and plots kolams from recorded drawing gestures; from the Tran et al. study.
- [SureshReddy-31/KolamGenV2](https://github.com/SureshReddy-31/KolamGenV2) (Python app): kolam recognition and generation; includes a spanning-tree-based sikku generator.
- [Krishna121308/Kolam-design](https://github.com/Krishna121308/Kolam-design) (Python): analyzer and generator with a mirror-curve tile model.
- [hemasri-kalaiselvan/kolam-studio](https://github.com/hemasri-kalaiselvan/kolam-studio) (web): sikku kolams from a random on/off bit per edge.
- [dhanya-abhirami/kolam](https://github.com/dhanya-abhirami/kolam) (JavaScript): kolams from L-systems.
- [BecomeHQ/Kolamora](https://github.com/BecomeHQ/Kolamora) (JavaScript): a kolam generator.
- [trishar/KolamGenerator](https://github.com/trishar/KolamGenerator) (Jupyter): random pulli kolams with size, symmetry and intricacy settings.
- [Kolam Generator for MATLAB](https://www.mathworks.com/matlabcentral/fileexchange/36451-kolam-generator), 2012.
- [Random Symmetrical Kolam Generator](https://www.oocities.org/gokulmuthu/gen.html) (JavaScript).
- [Kolam AI Generator](https://huggingface.co/spaces/Rishab7310/kolam-ai-generator) (Hugging Face demo).

### What this library adds

The spanning-tree rule itself is not new (see above). This library packages it so that the one-line
guarantee comes for free: symmetric trees on any dot shape (including staggered rows), clear reasons
when a symmetry or a tree is impossible, a tile reader that diagnoses and repairs hand drawings, exact
counting, and drawings and stroke videos that can also show the tree and the gates.

## Tests

```
pip install ".[dev]"
pytest
```

## Licence

MIT
