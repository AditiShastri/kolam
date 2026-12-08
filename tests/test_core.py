import itertools
import math
import random

import pytest

import kolam
from kolam import Layout, LayoutError, TreeError


# ---------------------------------------------------------------- the guarantee
@pytest.mark.parametrize("n", [1, 2, 3, 4, 5, 8])
@pytest.mark.parametrize("method", ["fast", "uniform"])
def test_every_tree_gives_one_line(n, method):
    for seed in range(15):
        k = kolam.generate(n, seed=seed, method=method)
        assert len(k.edges) == n * n - 1
        assert k.is_tree
        assert k.strokes == 1


@pytest.mark.parametrize("sym,n", [("c4", 5), ("c4", 7), ("c2", 5), ("d2", 5), ("mirror", 4), ("mirror", 6), ("mirror_y", 5)])
def test_symmetric_trees(sym, n):
    for seed in range(10):
        k = kolam.generate(n, symmetry=sym, seed=seed)
        assert k.strokes == 1
        assert sym in k.symmetry


def test_impossible_symmetries_explain_why():
    with pytest.raises(TreeError, match="centre"):
        kolam.generate(4, symmetry="c4", seed=1)
    with pytest.raises(LayoutError, match="diagonal"):
        kolam.generate(5, symmetry="d4")
    with pytest.raises(TreeError, match="staggered"):
        kolam.generate(rows=[1, 2, 3, 2, 1], symmetry="mirror")


def test_removing_a_tree_edge_adds_a_line():
    k = kolam.generate(6, seed=4)
    for drop in (1, 2, 5):
        part = kolam.from_tree(k.layout, k.edges[drop:], strict=False)
        assert part.strokes == 1 + drop


def test_full_grid_line_count():
    # all gates open on an n x n grid gives n separate lines
    for n in range(2, 7):
        lay = Layout.square(n)
        assert kolam.from_tree(lay, lay.edges(), strict=False).strokes == n


def test_same_seed_same_kolam():
    a = kolam.generate(7, symmetry="c4", seed=27)
    b = kolam.generate(7, symmetry="c4", seed=27)
    assert a.edges == b.edges and a.code == b.code


# ---------------------------------------------------------------- layouts
def test_rows_square_and_staggered():
    sq = Layout.from_rows([1, 3, 5, 3, 1])
    assert sq.kind == "square" and len(sq) == 13
    st = Layout.from_rows([1, 2, 3, 2, 1])
    assert st.kind == "staggered" and len(st) == 9
    with pytest.raises(LayoutError, match="row 3"):
        Layout.from_rows([1, 2, 4])


def test_presets_all_work():
    for name in kolam.PRESETS:
        k = kolam.generate(shape=name, size=7, seed=1)
        assert k.strokes == 1, name


def test_disconnected_mask_is_refused():
    with pytest.raises(LayoutError, match="separate groups"):
        Layout.from_mask("._.")


def test_mask_with_hole():
    k = kolam.generate(mask=".....\n.._..\n.....", seed=2)
    assert len(k.layout) == 14 and k.strokes == 1


def test_register_preset():
    kolam.register_preset("bar", lambda s: Layout.rect(s, 1))
    assert kolam.generate(shape="bar", size=4, seed=0).strokes == 1


def test_must_and_avoid():
    must = [((2, 2), (3, 2))]
    avoid = [((0, 0), (1, 0))]
    for seed in range(10):
        k = kolam.generate(5, seed=seed, must=must, avoid=avoid)
        assert ((2, 2), (3, 2)) in k.edges and ((0, 0), (1, 0)) not in k.edges
        k2 = kolam.generate(5, symmetry="c4", seed=seed, must=must)
        assert ((2, 2), (3, 2)) in k2.edges and "c4" in k2.symmetry


# ---------------------------------------------------------------- checks and text
def test_from_tree_reports_cycle_and_gap():
    with pytest.raises(TreeError, match="cycle"):
        kolam.from_tree(2, [((0, 0), (1, 0)), ((1, 0), (1, 1)), ((1, 1), (0, 1)), ((0, 1), (0, 0))])
    with pytest.raises(TreeError, match="separate parts"):
        kolam.from_tree(2, [((0, 0), (1, 0))])


def test_count_trees():
    assert kolam.count_trees(Layout.square(2)) == 4
    assert kolam.count_trees(Layout.square(3)) == 192
    assert kolam.count_trees(Layout.square(4)) == 100352
    assert kolam.count_trees(Layout.square(5)) == 557568000


def test_code_round_trip():
    for k in (kolam.generate(9, symmetry="c4", seed=3), kolam.generate(rows=[1, 2, 3, 4, 3, 2, 1], seed=1),
              kolam.generate(shape="heart", size=9, seed=2)):
        k2 = kolam.from_code(k.code)
        assert k2.edges == k.edges and k2.layout.dots == k.layout.dots and k2.layout.kind == k.layout.kind
    with pytest.raises(kolam.CodeError):
        kolam.from_code("K1.@@@")


def test_ascii_round_trip():
    for k in (kolam.generate(6, seed=3), kolam.generate(rows=[1, 2, 3, 4, 3, 2, 1], seed=4),
              kolam.generate(shape="plus", size=7, seed=1)):
        k2 = kolam.from_ascii(k.ascii())
        assert len(k2.edges) == len(k.edges) and k2.strokes == 1
        assert k2.ascii() == k.ascii()


def test_tiles_and_counts():
    k = kolam.generate(7, symmetry="c4", seed=27)
    pc = k.primitive_counts
    assert sum(pc.values()) == 49
    # each edge opens 2 tile gates
    gates = pc["a"] + 2 * (pc["b"] + pc["c"]) + 3 * pc["d"] + 4 * pc["e"]
    assert gates == 2 * len(k.edges)
    k2 = kolam.from_tiles(k.tile_grid())
    assert k2.edges == k.edges and k2.strokes == 1
    k3 = kolam.from_tiles(k.tile_grid(flags=True))
    assert k3.edges == k.edges


def test_doctor_repairs():
    f = kolam.from_tiles("b0 b1\nb3 b2")
    rep = f.diagnose()
    assert rep["strokes"] == 2 and rep["changes"] == 1
    assert f.repaired().strokes == 1
    g = kolam.from_tiles("a0 a2 o\no o o")
    assert g.diagnose()["repair"]["open"] and g.repaired().strokes == 1
    bad = kolam.from_tiles("a0 o")
    assert any("closed" in p for p in bad.verify()["problems"])


def test_steps_follow_the_line():
    k = kolam.generate(4, seed=1)
    steps = k.steps()
    assert len(steps) == len(k.loops()[0])
    assert sum("cross" in s for s in steps) == 2 * len(k.edges)


# ---------------------------------------------------------------- geometry
def _crossings(poly):
    def cr(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    n = len(poly) - 1
    X = 0
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            p, q, r, s = poly[i], poly[i + 1], poly[j], poly[j + 1]
            if cr(p, q, r) * cr(p, q, s) < 0 and cr(r, s, p) * cr(r, s, q) < 0:
                X += 1
    return X


@pytest.mark.parametrize("style", ["smooth", "sharp"])
def test_curve_crosses_only_at_tree_gates(style):
    for seed in range(4):
        k = kolam.generate(4, seed=seed)
        # offset sampling so crossing points are not sample points
        segs = k.segments(style)[0]
        from kolam.geometry import _eval
        poly = []
        for s in segs:
            m = 1 if s[0] == "L" else 10
            for j in range(m):
                poly.append(_eval(s, (j + 0.37) / m))
        poly.append(poly[0])
        assert _crossings(poly) == len(k.edges)
        dmin = min(math.hypot(p[0] - d[0], p[1] - d[1]) for p in poly for d in k.dot_positions())
        assert dmin > 0.25


def test_staggered_points_are_turned():
    k = kolam.generate(rows=[1, 2, 1], seed=0)
    xs = sorted(round(p[0], 6) for p in k.dot_positions())
    assert len(set(xs)) == 3          # left, middle, right on the page


def test_reported_symmetries_are_possible():
    assert "c4" not in Layout.square(6).symmetries()
    assert "c4" in Layout.square(5).symmetries()
    for lay in [Layout.square(n) for n in range(2, 7)] + [Layout.rect(w, h) for w in range(1, 5) for h in range(1, 4)]:
        for s in lay.symmetries():
            assert kolam.generate(layout=lay, symmetry=s, seed=1).strokes == 1


def test_examples_run(tmp_path):
    import os, subprocess, sys, pathlib
    ex = pathlib.Path(__file__).parent.parent / "examples"
    env = dict(os.environ, PYTHONPATH=str(ex.parent / "src"))
    for script in ("01_quickstart.py", "04_your_own_tree.py", "05_tile_doctor.py", "08_counting_and_steps.py"):
        r = subprocess.run([sys.executable, str(ex / script)], capture_output=True, text=True, env=env, timeout=120)
        assert r.returncode == 0, script + "\n" + r.stderr


def test_mask_notation():
    lay = Layout.from_mask("""
        ..___..
        .......
    """)
    assert len(lay) == 11
    assert Layout.from_mask("...\n._.\n...").dots == Layout.from_mask([[1, 1, 1], [1, 0, 1], [1, 1, 1]]).dots
    with pytest.raises(LayoutError, match="use '.' for a dot"):
        Layout.from_mask("XXX")
