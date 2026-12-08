# kolam

Kolam/ Rangoli is a traditional South Indian art form. This library focuses on sikku (one stroke) kolam, which is a single stroke drawn around dots arranged in a grid.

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
### A few examples of what you can build with this library:

| Example | Preview |
|---|---|
| Square with 4-fold symmetry | ![Square C4 kolam](kolam_gallery_images/kolam_gallery/01_square_c4.png) |
| Diamond kolam | ![Diamond kolam](kolam_gallery_images/kolam_gallery/02_diamond.png) |
| Staggered kolam | ![Staggered kolam](kolam_gallery_images/kolam_gallery/03_staggered.png) |
| Heart kolam | ![Heart kolam](kolam_gallery_images/kolam_gallery/04_heart.png) |
| Circle kolam | ![Circle kolam](kolam_gallery_images/kolam_gallery/05_circle.png) |
| Frame | ![Kolam frame](kolam_gallery_images/kolam_gallery/06_frame.png) |
| Sharp style with tree | ![Sharp tree kolam](kolam_gallery_images/kolam_gallery/07_sharp_tree.png) |
| Tile doctor: before | ![Kolam before repair](kolam_gallery_images/kolam_gallery/08_doctor_before.png) |
| Tile doctor: after | ![Kolam after repair](kolam_gallery_images/kolam_gallery/09_doctor_after.png) |
| Tree gates | ![Kolam tree gates](kolam_gallery_images/kolam_gallery/10_tree_gates.png) |
| Tree gates reel | [Watch the 9:16 MP4](kolam_gallery_images/kolam_gallery/11_tree_gates_reel_9x16.mp4) |
| Stroke animation | ![Kolam stroke animation](kolam_gallery_images/kolam_gallery/12_stroke.gif) |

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
![none,mirror,mirror_y, cyclic symmetries c2 and c4, dihedral symmetry d2](image.png)
The library tells you when a symmetry is impossible, and why:

* Turns need the centre of the shape to be a dot (for example, an odd-sized square).
* A diagonal mirror is never possible: it would force a cycle.
* Staggered layouts cannot use mirrors, for the same reason. Use `c2` or `c4`.

Example of kolam from tree:

```python
k = kolam.from_tree(3, [((0, 0), (1, 0)), ((1, 0), (2, 0)), ((1, 0), (1, 1)), ((1, 1), (1, 2)),
                        ((0, 1), (1, 1)), ((1, 1), (2, 1)), ((0, 2), (1, 2)), ((1, 2), (2, 2))])
```
![alt text](image-1.png)

In case the spanning tree is invalid, the `from_tree` function raises a `TreeError` with the reason: the edge that closes a cycle, or the dots that are not joined.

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
code = k.code                  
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

## Background
I was inspired by https://mathnomad.in/articles/kolams-on-a-square/
The spanning tree algorithm used here is based on J. B. Kruskal, *On the shortest spanning subtree of a graph and the traveling salesman problem*, Proceedings of the AMS 7(1), 48–50, 1956.

### Other kolam software to explore:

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



## Licence

MIT
