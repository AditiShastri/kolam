import os
import shutil
import subprocess
import xml.dom.minidom

import pytest

import kolam
from kolam import video

PIL = pytest.importorskip("PIL")
has_ffmpeg = shutil.which("ffmpeg") is not None


def test_svg_is_valid_xml(tmp_path):
    k = kolam.generate(5, symmetry="c4", seed=1)
    for kw in ({}, {"style": "sharp", "show_tree": True}, {"animate": 5, "theme": "paper"},
               {"theme": "transparent"}, {"aspect": "9:16"}):
        text = k.to_svg(**kw)
        xml.dom.minidom.parseString(text)
    p = tmp_path / "k.svg"
    k.to_svg(str(p))
    assert p.read_text().startswith("<svg")


def test_multiple_lines_get_colours():
    f = kolam.from_tiles("b0 b1\nb3 b2")
    text = f.to_svg()
    assert text.count("<path") == 2


def test_image_size_and_mode(tmp_path):
    k = kolam.generate(5, seed=2)
    img = k.to_image(size=300)
    assert max(img.size) == 300 and img.mode == "RGBA"
    img = k.to_image(size=400, aspect="9:16")
    assert img.size == (226, 400) or img.size[1] == 400
    p = tmp_path / "k.png"
    k.to_image(str(p), size=200)
    assert p.stat().st_size > 0


def test_frames_timeline():
    k = kolam.generate(4, seed=1)
    opts = dict(fps=10, duration=2, hold_start=0.5, hold_end=1, phases=["dots", "tree", "stroke"],
                dots_time=1, tree_time=1, size=120)
    tl = video.plan(k, **{x: opts[x] for x in ("fps", "duration", "hold_start", "hold_end", "phases",
                                               "dots_time", "tree_time")})
    frames = list(k.frames(**opts))
    assert len(frames) == tl["total_frames"] == 5 + 10 + 10 + 20 + 10
    assert frames[0].size == frames[-1].size
    # the last frame shows the finished line: it differs from the first
    assert frames[0].tobytes() != frames[-1].tobytes()


def test_speed_is_dots_per_second():
    k = kolam.generate(5, seed=1)
    tl = video.plan(k, fps=10, speed=5, hold_start=0, hold_end=0)
    assert abs(tl["seconds"] - 25 / 5) < 1e-9


def test_bad_options():
    k = kolam.generate(3, seed=1)
    with pytest.raises(ValueError):
        list(k.frames(duration=1, speed=2))
    with pytest.raises(ValueError):
        list(k.frames(easing="bouncy"))
    with pytest.raises(video.VideoError):
        k.to_video("x.avi")


@pytest.mark.skipif(not has_ffmpeg, reason="ffmpeg not installed")
@pytest.mark.parametrize("ext,extra", [(".mp4", {}), (".webm", {"theme": "transparent"}), (".gif", {}),
                                       (".webp", {}), (".mov", {"theme": "transparent"})])
def test_video_formats(tmp_path, ext, extra):
    k = kolam.generate(3, seed=1)
    out = tmp_path / ("k" + ext)
    k.to_video(str(out), duration=1, fps=8, size=160, hold_end=0.2, **extra)
    assert out.stat().st_size > 0
    probe = shutil.which("ffprobe")
    if probe and ext != ".webp":
        r = subprocess.run([probe, "-v", "error", "-count_frames", "-select_streams", "v:0",
                            "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", str(out)],
                           capture_output=True, text=True)
        assert int(r.stdout.strip().split(",")[0]) >= 8


@pytest.mark.skipif(not has_ffmpeg, reason="ffmpeg not installed")
def test_mp4_refuses_transparency(tmp_path):
    k = kolam.generate(3, seed=1)
    with pytest.raises(video.VideoError, match="transparency"):
        k.to_video(str(tmp_path / "k.mp4"), duration=0.5, theme="transparent", size=100)


# ---------------------------------------------------------------- tree views
@pytest.mark.parametrize("view", ["kolam", "overlay", "tree", "side_by_side"])
def test_views_svg_and_image(view):
    k = kolam.generate(5, symmetry="c4", seed=1)
    text = k.to_svg(view=view, tree_dash=True)
    xml.dom.minidom.parseString(text)
    assert ("<line" in text) == (view != "kolam")
    assert ("<path" in text) == (view != "tree")
    img = k.to_image(view=view, size=300)
    assert max(img.size) == 300


def test_show_tree_means_overlay():
    k = kolam.generate(4, seed=2)
    assert k.to_svg(show_tree=True) == k.to_svg(view="overlay")


def test_side_by_side_shapes():
    k = kolam.generate(5, seed=1)
    w, h = k.to_image(view="side_by_side", size=400).size
    assert w > h                                  # two panels side by side
    w, h = k.to_image(view="side_by_side", size=400, aspect="9:16").size
    assert h > w                                  # stacked for a tall canvas
    with pytest.raises(ValueError):
        k.to_image(view="sideways")


def test_tree_after_options():
    k = kolam.generate(4, seed=1)
    common = dict(fps=10, duration=1, hold_start=0, hold_end=0, phases=["tree", "stroke"], tree_time=0.5,
                  size=120, pen_head=False, ghost=0)
    keep = list(k.frames(view="overlay", tree_after="keep", **common))[-1]
    hide = list(k.frames(view="overlay", tree_after="hide", **common))[-1]
    fade = list(k.frames(view="overlay", tree_after="fade", tree_fade_time=0.2, **common))[-1]
    assert keep.tobytes() != hide.tobytes()
    assert fade.tobytes() == hide.tobytes()      # fully faded by the end
    with pytest.raises(ValueError):
        list(k.frames(tree_after="melt"))


def test_tree_view_video_skips_stroke():
    k = kolam.generate(3, seed=1)
    frames = list(k.frames(view="tree", phases=["tree", "stroke"], fps=10, tree_time=1,
                           hold_start=0, hold_end=0, size=100))
    assert len(frames) == 10


@pytest.mark.skipif(not has_ffmpeg, reason="ffmpeg not installed")
def test_side_by_side_video(tmp_path):
    k = kolam.generate(3, seed=1)
    out = tmp_path / "sbs.mp4"
    k.to_video(str(out), view="side_by_side", phases=["tree", "stroke"], fps=8, duration=1,
               tree_time=0.5, size=200, hold_end=0)
    assert out.stat().st_size > 0


# ---------------------------------------------------------------- gates
def test_gate_points():
    k = kolam.generate(5, seed=1)
    g = k.gate_points()
    assert len(g) == 60                                   # 40 inner gates + 20 on the edge
    assert sum(x["open"] for x in g) == len(k.edges)
    assert len(k.gate_points(border=False)) == 40


@pytest.mark.parametrize("mode,opens,closes", [(True, 24, 36), ("open", 24, 0), ("closed", 0, 36)])
def test_gates_in_svg(mode, opens, closes):
    k = kolam.generate(5, seed=1)
    text = k.to_svg(show_gates=mode)
    xml.dom.minidom.parseString(text)
    assert text.count("<rect x=") == opens
    assert text.count('<path d="M') - 1 == closes          # minus the kolam line itself


def test_gates_in_image_and_frames():
    k = kolam.generate(4, seed=1)
    a = k.to_image(size=200).tobytes()
    b = k.to_image(size=200, show_gates=True).tobytes()
    assert a != b
    frames = list(k.frames(show_gates="open", phases=["tree", "stroke"], fps=10, tree_time=1, duration=0.5,
                           hold_start=0, hold_end=0, size=120, view="side_by_side"))
    assert frames[0].tobytes() != frames[9].tobytes()
    with pytest.raises(ValueError):
        k.to_svg(show_gates="some")
