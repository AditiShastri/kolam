"""Animate the stroke: Pillow draws the frames, ffmpeg encodes them.

Timeline:  hold_start -> [dots] -> [tree] -> stroke -> hold_end

The frames are piped straight into ffmpeg (no temporary files).
"""

from __future__ import annotations

import bisect
import math
import os
import shutil
import subprocess
from typing import Iterator, List, Optional, Sequence, Tuple

from .render import (LOOP_COLORS, _pil, _rgba, colors, draw_gate, draw_polyline, draw_tree_edge,
                     panels, resolve_view, selected_gates)

EASINGS = ("linear", "ease-in-out", "natural")
FORMATS = {".mp4": "mp4", ".webm": "webm", ".gif": "gif", ".webp": "webp", ".mov": "mov"}


class VideoError(RuntimeError):
    """The animation could not be made."""


def _ease(t: float, easing: str) -> float:
    if easing == "ease-in-out":
        return t * t * (3 - 2 * t)
    return t


def _cost_table(pts: Sequence[Tuple[float, float]], easing: str, unit: float = 1.0) -> Tuple[List[float], List[float]]:
    """Cumulative length and cumulative 'time cost' along a polyline.

    natural easing spends more time where the line turns sharply, as a hand does.
    """
    L, C = [0.0], [0.0]
    for i in range(1, len(pts)):
        seg = math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])
        w = 1.0
        if easing == "natural" and 0 < i < len(pts) - 1:
            a = math.atan2(pts[i][1] - pts[i - 1][1], pts[i][0] - pts[i - 1][0])
            b = math.atan2(pts[i + 1][1] - pts[i][1], pts[i + 1][0] - pts[i][0])
            turn = abs((b - a + math.pi) % (2 * math.pi) - math.pi)
            curvature = turn / max(seg / unit, 1e-9)       # per dot spacing
            w = 1.0 + 0.35 * curvature
        L.append(L[-1] + seg)
        C.append(C[-1] + seg * w)
    return L, C


def _point_at(pts, C, cost) -> Tuple[int, Tuple[float, float]]:
    """Index of the last full point before `cost`, and the exact point there."""
    i = max(1, min(len(C) - 1, bisect.bisect_left(C, cost)))
    c0, c1 = C[i - 1], C[i]
    f = 0.0 if c1 <= c0 else (cost - c0) / (c1 - c0)
    p0, p1 = pts[i - 1], pts[i]
    return i - 1, (p0[0] + (p1[0] - p0[0]) * f, p0[1] + (p1[1] - p0[1]) * f)


def _tree_order(kolam) -> List[Tuple[Tuple[float, float], Tuple[float, float]]]:
    """Tree edges in breadth-first order from the dot nearest the centre."""
    lay = kolam.layout
    pos = {d: lay.page_xy(d) for d in lay.dots}
    cx = sum(p[0] for p in pos.values()) / len(pos)
    cy = sum(p[1] for p in pos.values()) / len(pos)
    root = min(lay.order, key=lambda d: (pos[d][0] - cx) ** 2 + (pos[d][1] - cy) ** 2)
    adj = {d: [] for d in lay.dots}
    for a, b in kolam.edges:
        adj[a].append(b)
        adj[b].append(a)
    seen, order, queue = {root}, [], [root]
    while queue:
        u = queue.pop(0)
        for v in sorted(adj[u]):
            if v not in seen:
                seen.add(v)
                order.append((pos[u], pos[v]))
                queue.append(v)
    return order


def plan(kolam, *, fps: int = 30, duration: Optional[float] = None, speed: Optional[float] = None,
         hold_start: float = 0.4, hold_end: float = 1.5, phases: Sequence[str] = ("stroke",),
         dots_time: float = 1.0, tree_time: float = 1.5, style: str = "smooth", start=None) -> dict:
    """Timing of the animation, in seconds and frames."""
    for p in phases:
        if p not in ("dots", "tree", "stroke"):
            raise ValueError("phases may contain 'dots', 'tree' and 'stroke'")
    if duration is not None and speed is not None:
        raise ValueError("give duration or speed, not both")
    pts = kolam.points(style, 24, start)
    total_len = sum(sum(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(l, l[1:])) for l in pts)
    if "stroke" in phases:
        if speed is not None and speed <= 0:
            raise ValueError("speed must be more than 0")
        stroke = duration if duration is not None else (len(kolam.layout) / speed if speed else 6.0)
    else:
        stroke = 0.0
    parts = [("hold_start", hold_start)]
    if "dots" in phases:
        parts.append(("dots", dots_time))
    if "tree" in phases:
        parts.append(("tree", tree_time))
    parts += [("stroke", stroke), ("hold_end", hold_end)]
    frames = [(name, max(0, round(sec * fps))) for name, sec in parts]
    return {"fps": fps, "line_length": total_len, "parts": parts, "frames": frames,
            "total_frames": sum(f for _, f in frames), "seconds": sum(s for _, s in parts)}


def iter_frames(kolam, *, style: str = "smooth", size: int = 720, aspect: Optional[str] = None,
                margin: float = 0.9, fps: int = 30, duration: Optional[float] = None,
                speed: Optional[float] = None, easing: str = "linear", hold_start: float = 0.4,
                hold_end: float = 1.5, phases: Sequence[str] = ("stroke",), dots_time: float = 1.0,
                tree_time: float = 1.5, view: Optional[str] = None, show_tree: bool = False,
                tree_after: Optional[str] = None, tree_fade_time: float = 1.0,
                tree_width: float = 0.8, tree_opacity: float = 0.8, tree_dash: bool = False,
                show_gates=False, gate_size: float = 0.09, gate_border: bool = True,
                gate_open_color=None, gate_closed_color=None,
                theme: str = "floor", background="theme",
                line_color=None, dot_color=None, tree_color=None, line_width: float = 0.07,
                dot_radius: float = 0.06, show_dots: bool = True,
                ghost: float = 0.0, pen_head: bool = True, pen_color=None, pen_radius: float = 0.1,
                start=None, supersample: int = 2) -> Iterator:
    """Yield the frames as Pillow images (RGB, or RGBA when the background is transparent).

    duration    seconds for the stroke (default 6), or
    speed       dots per second: the pen passes about this many dots each second,
                so big and small kolams are drawn at the same pace
    easing      'linear', 'ease-in-out' or 'natural' (slower on tight turns)
    phases      any of 'dots', 'tree', 'stroke', in that order
    view        kolam, overlay (tree under the line), tree, or side_by_side
                (show_tree=True means overlay). With a 'tree' phase the tree grows
                edge by edge from the centre.
    tree_after  what the tree does while the stroke draws (overlay and kolam views):
                'keep', 'fade' (fades out over tree_fade_time seconds) or 'hide'.
                Default: 'fade' for the kolam view, 'keep' for the others.
    tree_width, tree_opacity, tree_dash   tree look (width as a share of line_width)
    show_gates  False, True/'all', 'open' or 'closed' (see svg()). With a 'tree'
                phase, each open gate appears when its tree edge has grown past it.
    ghost       0-1: opacity of a faint guide of the full line under the stroke
    start       (dot, gate, dir) where the pen starts; gate 0 E, 1 S, 2 W, 3 N; dir +1 clockwise
    """
    if easing not in EASINGS:
        raise ValueError(f"easing must be one of {EASINGS}")
    v = resolve_view(view, show_tree)
    if tree_after is None:
        tree_after = "fade" if v == "kolam" else "keep"
    if tree_after not in ("keep", "fade", "hide"):
        raise ValueError("tree_after must be 'keep', 'fade' or 'hide'")
    Image, ImageDraw = _pil()
    phases = list(phases)
    if v == "tree":
        phases = [p for p in phases if p != "stroke"]
    c = colors(theme, background, line_color, dot_color, tree_color, gate_open_color, gate_closed_color)
    gates = selected_gates(kolam, show_gates, gate_border)
    transparent = c["background"] is None
    ss = max(1, int(supersample))
    W0, H0, pans0 = panels(kolam, v, size, margin, aspect)
    W, H = W0 * ss, H0 * ss
    pans = [(role, (fr.ox * ss, fr.oy * ss, fr.scale * ss)) for role, fr in pans0]
    tree_pans = [p for r, p in pans if r in ("tree", "overlay")]
    line_pans = [p for r, p in pans if r in ("kolam", "overlay")]
    if "tree" in phases and v == "kolam":
        tree_pans = line_pans               # the tree grows on the kolam itself
    to_px = lambda P, p: (P[0] + p[0] * P[2], P[1] + p[1] * P[2])

    bg_img = Image.new("RGBA", (W, H), _rgba(c["background"]) if c["background"] else (0, 0, 0, 0))
    layers = {k: Image.new("RGBA", (W, H), (0, 0, 0, 0)) for k in ("tree", "ghost", "stroke", "gates", "dots")}
    draws = {k: ImageDraw.Draw(im) for k, im in layers.items()}
    tl = plan(kolam, fps=fps, duration=duration, speed=speed, hold_start=hold_start, hold_end=hold_end,
              phases=phases, dots_time=dots_time, tree_time=tree_time, style=style, start=start)

    page_loops = kolam.points(style, 24, start) if line_pans else []
    loop_cols = [c["line"] if len(page_loops) == 1 else LOOP_COLORS[i % len(LOOP_COLORS)] for i in range(len(page_loops))]
    dots_page = kolam.dot_positions()
    tree_page = _tree_order(kolam)

    # the stroke runs in every line panel at once (one panel except in rare layouts)
    P0 = line_pans[0] if line_pans else None
    loops_px = [[[to_px(P, p) for p in lp] for lp in page_loops] for P in line_pans]
    unit = P0[2] if P0 else 1.0
    tables = [_cost_table(lp, easing, unit) for lp in (loops_px[0] if loops_px else [])]
    offsets, acc = [], 0.0
    for _, C in tables:
        offsets.append(acc)
        acc += C[-1]
    total_cost = acc

    lw = lambda P: line_width * P[2]
    state = {"cost": 0.0, "pen": [], "tree_k": 1.0, "dirty": True, "cache": None, "tree_cache": (None, None)}

    def put_dots(k0, k1):
        for P in pans:
            P = P[1]
            r = dot_radius * P[2]
            for p in dots_page[k0:k1]:
                x, y = to_px(P, p)
                draws["dots"].ellipse([x - r, y - r, x + r, y + r], fill=_rgba(c["dot"]))
        state["dirty"] = True

    def put_gates(gs):
        for P in pans:
            P = P[1]
            for g in gs:
                draw_gate(draws["gates"], g, lambda p, P=P: to_px(P, p), P[2], gate_size, c, line_width * 0.5)
        state["dirty"] = True

    open_gate_at = {}
    for g in gates:
        if g["open"]:
            open_gate_at[(round(g["pos"][0], 6), round(g["pos"][1], 6))] = g

    def tree_upto(f, prev):
        n = len(tree_page)
        for i in range(n):
            lo, hi = i / n, (i + 1) / n
            if hi <= prev or lo >= f:
                continue
            a, b = tree_page[i]
            t0, t1 = max(0.0, (prev - lo) * n), min(1.0, (f - lo) * n)
            pa = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
            pb = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
            for P in tree_pans:
                draw_tree_edge(draws["tree"], to_px(P, pa), to_px(P, pb), lw(P) * tree_width,
                               _rgba(c["tree"]), tree_dash)
            if grow_gates and t1 >= 0.5:
                mid = (round((a[0] + b[0]) / 2, 6), round((a[1] + b[1]) / 2, 6))
                if mid in open_gate_at:
                    put_gates([open_gate_at.pop(mid)])
        state["dirty"] = True

    def ghost_layer():
        if ghost <= 0:
            return
        for lps in loops_px:
            for lp, col in zip(lps, loop_cols):
                draw_polyline(draws["ghost"], lp, lw(P0), _rgba(col, int(255 * ghost)))
        state["dirty"] = True

    def stroke_upto(target):
        cur = state["cost"]
        pens = []
        for li, (L, C) in enumerate(tables):
            lo, hi = offsets[li], offsets[li] + C[-1]
            if hi <= cur or lo >= target:
                continue
            c0, c1 = max(cur, lo) - lo, min(target, hi) - lo
            for lps in loops_px:
                lp = lps[li]
                i0, p0 = _point_at(lp, C, c0)
                i1, p1 = _point_at(lp, C, c1)
                draw_polyline(draws["stroke"], [p0] + lp[i0 + 1:i1 + 1] + [p1], lw(P0), _rgba(loop_cols[li]))
                pens.append(p1)
        if pens:
            state["pen"] = pens
        state["cost"] = max(cur, target)
        state["dirty"] = True

    def tree_view():
        k = tree_opacity * state["tree_k"]
        if k >= 0.999:
            return layers["tree"]
        if state["tree_cache"][0] != (k, id(layers["tree"]), state.get("tree_ver")):
            im = layers["tree"].copy()
            im.putalpha(im.getchannel("A").point(lambda x: int(x * k)))
            state["tree_cache"] = ((k, id(layers["tree"]), state.get("tree_ver")), im)
        return state["tree_cache"][1]

    def emit(with_pen):
        if state["dirty"] or state["cache"] is None:
            img = bg_img.copy()
            if state["tree_k"] > 0:
                img.alpha_composite(tree_view())
            for k in ("ghost", "stroke", "gates", "dots"):
                img.alpha_composite(layers[k])
            state["cache"] = img
            state["dirty"] = False
        img = state["cache"]
        if with_pen and pen_head and state["pen"]:
            img = img.copy()
            d2 = ImageDraw.Draw(img)
            r = pen_radius * P0[2]
            for x, y in state["pen"]:
                d2.ellipse([x - r, y - r, x + r, y + r], fill=_rgba(pen_color or c["line"]))
        if ss > 1:
            img = img.reduce(ss)
        return img if transparent else img.convert("RGB")

    # opening state
    grow_gates = "tree" in phases
    put_gates([g for g in gates if not g["open"] or not grow_gates])
    if show_dots and "dots" not in phases:
        put_dots(0, len(dots_page))
    if tree_pans and "tree" not in phases:
        tree_upto(1.0, 0.0)
        state["tree_ver"] = 1
    if "stroke" in phases and "dots" not in phases and "tree" not in phases:
        ghost_layer()

    fades = tree_after != "keep" and any(r in ("overlay", "kolam") for r, _ in pans) and tree_pans == line_pans
    for name, nf in tl["frames"]:
        if name == "hold_start":
            frame = emit(False)
            for _ in range(nf):
                yield frame
        elif name == "dots":
            shown = 0
            for i in range(1, nf + 1):
                k = math.ceil(len(dots_page) * i / nf)
                put_dots(shown, k)
                shown = k
                yield emit(False)
        elif name == "tree":
            prev = 0.0
            for i in range(1, nf + 1):
                f = i / nf
                tree_upto(f, prev)
                state["tree_ver"] = i
                prev = f
                yield emit(False)
        elif name == "stroke":
            if "dots" in phases or "tree" in phases:
                ghost_layer()
            if fades and tree_after == "hide":
                state["tree_k"] = 0.0
                state["dirty"] = True
            fade_frames = max(1, round(tree_fade_time * fps))
            for i in range(1, nf + 1):
                if fades and tree_after == "fade":
                    state["tree_k"] = max(0.0, 1 - i / fade_frames)
                    state["dirty"] = True
                stroke_upto(_ease(i / nf, easing) * total_cost)
                yield emit(i < nf)
            if nf == 0:
                stroke_upto(total_cost)
        elif name == "hold_end":
            frame = emit(False)
            for _ in range(nf):
                yield frame


def _ffmpeg_cmd(ffmpeg, fmt, w, h, fps, rgba, crf, preset, loop, path):
    src = [ffmpeg, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba" if rgba else "rgb24",
           "-s", f"{w}x{h}", "-r", str(fps), "-i", "-"]
    if fmt == "mp4":
        if rgba:
            raise VideoError("MP4 cannot store transparency; use .webm or .mov, or set a background")
        enc = ["-c:v", "libx264", "-preset", preset, "-crf", str(20 if crf is None else crf),
               "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    elif fmt == "webm":
        enc = ["-c:v", "libvpx-vp9", "-crf", str(32 if crf is None else crf), "-b:v", "0",
               "-deadline", "good", "-cpu-used", "4", "-row-mt", "1",
               "-pix_fmt", "yuva420p" if rgba else "yuv420p"]
    elif fmt == "mov":
        enc = ["-c:v", "prores_ks", "-profile:v", "4444" if rgba else "3",
               "-pix_fmt", "yuva444p10le" if rgba else "yuv422p10le"]
    elif fmt == "gif":
        enc = ["-filter_complex", "split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=3",
               "-loop", str(loop)]
    elif fmt == "webp":
        enc = ["-c:v", "libwebp_anim", "-lossless", "0", "-q:v", "80", "-loop", str(loop)]
        if rgba:
            enc += ["-pix_fmt", "yuva420p"]
    else:
        raise VideoError(f"unknown format {fmt}")
    return src + enc + [path]


def render_video(kolam, path: str, *, format: Optional[str] = None, crf: Optional[int] = None,
                 preset: str = "veryfast", loop: int = 0, ffmpeg: Optional[str] = None, **frame_options) -> str:
    """Write the stroke animation to path (.mp4, .webm, .gif, .webp or .mov).

    crf / preset  quality and speed for mp4 (H.264) and webm (VP9)
    loop          0 = loop forever (gif, webp), n = play n+1 times
    ffmpeg        path to the ffmpeg program (default: found on PATH)
    Other options: see iter_frames (size, aspect, fps, duration, speed, easing, phases,
    ghost, pen_head, theme, colours, start, ...).
    """
    fmt = format or FORMATS.get(os.path.splitext(path)[1].lower())
    if fmt is None:
        raise VideoError(f"cannot tell the format from {path!r}; use .mp4, .webm, .gif, .webp or .mov")
    exe = ffmpeg or shutil.which("ffmpeg")
    if not exe:
        raise VideoError("ffmpeg was not found. Install it (https://ffmpeg.org) or pass ffmpeg='/path/to/ffmpeg'. "
                         "Without ffmpeg you can still use kolam.frames() or an animated SVG (to_svg(animate=6)).")
    frames = iter_frames(kolam, **frame_options)
    first = next(frames, None)
    if first is None:
        raise VideoError("the animation has no frames; check the durations")
    rgba = first.mode == "RGBA"
    w, h = first.size
    cmd = _ffmpeg_cmd(exe, fmt, w, h, frame_options.get("fps", 30), rgba, crf, preset, loop, path)
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        last_id, last_bytes = None, None
        for fr in _chain(first, frames):
            if id(fr) != last_id:
                last_id, last_bytes = id(fr), fr.tobytes()
            proc.stdin.write(last_bytes)
        proc.stdin.close()
    except BrokenPipeError:
        pass
    err = proc.stderr.read().decode(errors="replace")
    if proc.wait() != 0:
        raise VideoError(f"ffmpeg failed: {err.strip()[-800:]}")
    return path


def _chain(first, rest):
    yield first
    yield from rest
