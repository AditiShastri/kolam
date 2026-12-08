"""Still images: SVG (no dependencies) and raster images (Pillow).

Views
-----
kolam         the line and the dots (default)
overlay       the spanning tree under the line
tree          only the dots and the spanning tree
side_by_side  the tree in one panel, the kolam in the other (left/right, or
              top/bottom for a tall aspect such as "9:16")
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

from .geometry import svg_path_data

THEMES: Dict[str, Dict[str, Optional[str]]] = {
    # rice flour on a dark washed floor
    "floor": {"background": "#1C2827", "line": "#F2EEE4", "dot": "#F2EEE4", "tree": "#E2564F",
              "gate_open": "#4FB8A2", "gate_closed": "#8A9692"},
    "paper": {"background": "#FFFFFF", "line": "#1B2423", "dot": "#1B2423", "tree": "#C8463F",
              "gate_open": "#0F8A6C", "gate_closed": "#9AA3A0"},
    "chalk": {"background": "#22303A", "line": "#FFFFFF", "dot": "#FFD166", "tree": "#EF476F",
              "gate_open": "#06D6A0", "gate_closed": "#7D8B96"},
    "transparent": {"background": None, "line": "#1B2423", "dot": "#1B2423", "tree": "#C8463F",
                    "gate_open": "#0F8A6C", "gate_closed": "#9AA3A0"},
}
LOOP_COLORS = ["#E3A33A", "#4FB8A2", "#8C8CE8", "#E2564F", "#D4537E", "#639922", "#378ADD"]
ASPECTS = {"1:1": (1, 1), "9:16": (9, 16), "16:9": (16, 9), "4:5": (4, 5), "3:2": (3, 2)}
VIEWS = ("kolam", "overlay", "tree", "side_by_side")


@dataclass
class Frame:
    """Page-to-pixel transform for one panel of a canvas."""
    width: int          # canvas size
    height: int
    scale: float
    ox: float
    oy: float

    def px(self, p) -> Tuple[float, float]:
        return (self.ox + p[0] * self.scale, self.oy + p[1] * self.scale)


@dataclass
class TreeStyle:
    color: str
    width: float = 0.8        # times the line width
    opacity: float = 0.8
    dash: bool = False


def _content_box(kolam, margin):
    x0, y0, x1, y1 = kolam.layout.bounds()
    return x0 - margin, y0 - margin, x1 + margin, y1 + margin


def _fit_box(kolam, box, margin, canvas) -> Frame:
    bx, by, bw, bh = box
    x0, y0, x1, y1 = _content_box(kolam, margin)
    cw, ch = x1 - x0, y1 - y0
    s = min(bw / cw, bh / ch)
    ox = bx + (bw - cw * s) / 2 - x0 * s
    oy = by + (bh - ch * s) / 2 - y0 * s
    return Frame(canvas[0], canvas[1], s, ox, oy)


def _canvas_size(ratio: float, size: int) -> Tuple[int, int]:
    W, H = (size, max(2, round(size / ratio))) if ratio >= 1 else (max(2, round(size * ratio)), size)
    return W + W % 2, H + H % 2


def panels(kolam, view: str = "kolam", size: int = 600, margin: float = 0.9,
           aspect: Optional[str] = None) -> Tuple[int, int, List[Tuple[str, Frame]]]:
    """Canvas size and the panels to draw: [(role, Frame)], role = kolam, overlay or tree."""
    if view not in VIEWS:
        raise ValueError(f"view must be one of {VIEWS}")
    if aspect is not None and aspect not in ASPECTS:
        raise ValueError(f"aspect must be one of {list(ASPECTS)}")
    x0, y0, x1, y1 = _content_box(kolam, margin)
    r = (x1 - x0) / (y1 - y0)
    if view != "side_by_side":
        W, H = _canvas_size(r if aspect is None else ASPECTS[aspect][0] / ASPECTS[aspect][1], size)
        return W, H, [(view, _fit_box(kolam, (0, 0, W, H), margin, (W, H)))]
    if aspect is None:
        stacked = r > 1.6                      # wide shapes stack better
        ratio = r / 2 if stacked else 2 * r
    else:
        aw, ah = ASPECTS[aspect]
        ratio = aw / ah
        stacked = ratio < 1
    W, H = _canvas_size(ratio, size)
    if stacked:
        boxes = [(0, 0, W, H / 2), (0, H / 2, W, H / 2)]
    else:
        boxes = [(0, 0, W / 2, H), (W / 2, 0, W / 2, H)]
    return W, H, [("tree", _fit_box(kolam, boxes[0], margin, (W, H))),
                  ("kolam", _fit_box(kolam, boxes[1], margin, (W, H)))]


def fit(kolam, size: int = 600, margin: float = 0.9, aspect: Optional[str] = None) -> Frame:
    """One-panel transform (kept for simple uses)."""
    return panels(kolam, "kolam", size, margin, aspect)[2][0][1]


def colors(theme: str = "floor", background="theme", line=None, dot=None, tree=None,
           gate_open=None, gate_closed=None):
    if theme not in THEMES:
        raise ValueError(f"theme must be one of {list(THEMES)}")
    t = dict(THEMES[theme])
    if background != "theme":
        t["background"] = background
    for k, v in (("line", line), ("dot", dot), ("tree", tree), ("gate_open", gate_open),
                 ("gate_closed", gate_closed)):
        if v is not None:
            t[k] = v
    return t


def resolve_view(view: Optional[str], show_tree: bool) -> str:
    if view is None:
        return "overlay" if show_tree else "kolam"
    return view


def tree_segments(kolam):
    """Tree edges as page-coordinate pairs."""
    f = kolam.layout.page_xy
    return [(f(a), f(b)) for a, b in kolam.edges]


GATE_MODES = (False, True, "all", "open", "closed")


def selected_gates(kolam, show_gates, border=True):
    """Gates to draw for a show_gates value: False, True/'all', 'open' or 'closed'."""
    if show_gates not in GATE_MODES:
        raise ValueError("show_gates must be False, True, 'all', 'open' or 'closed'")
    if not show_gates:
        return []
    gs = kolam.gate_points(border)
    if show_gates == "open":
        return [g for g in gs if g["open"]]
    if show_gates == "closed":
        return [g for g in gs if not g["open"]]
    return gs


def svg_gate(g, size, c, width):
    x, y = g["pos"]
    if g["open"]:
        return (f'<rect x="{x - size:.4f}" y="{y - size:.4f}" width="{2 * size:.4f}" height="{2 * size:.4f}" '
                f'fill="none" stroke="{c["gate_open"]}" stroke-width="{width:.4f}"/>')
    h = size * 0.75
    return (f'<path d="M{x - h:.4f} {y - h:.4f}L{x + h:.4f} {y + h:.4f}M{x + h:.4f} {y - h:.4f}L{x - h:.4f} {y + h:.4f}" '
            f'stroke="{c["gate_closed"]}" stroke-width="{width * 0.8:.4f}" stroke-linecap="round"/>')


def draw_gate(draw, g, px, scale, size, c, width):
    """Draw one gate marker with Pillow (open: square, closed: small cross)."""
    x, y = px(g["pos"])
    s, w = size * scale, max(1, int(round(width * scale)))
    if g["open"]:
        draw.rectangle([x - s, y - s, x + s, y + s], outline=_rgba(c["gate_open"]), width=w)
    else:
        h = s * 0.75
        col = _rgba(c["gate_closed"])
        w2 = max(1, int(round(w * 0.8)))
        draw.line([(x - h, y - h), (x + h, y + h)], fill=col, width=w2)
        draw.line([(x + h, y - h), (x - h, y + h)], fill=col, width=w2)


# ------------------------------------------------------------------- SVG
def svg(kolam, *, style: str = "smooth", size: int = 600, margin: float = 0.9,
        view: Optional[str] = None, show_tree: bool = False,
        theme: str = "floor", background="theme", line_color=None, dot_color=None, tree_color=None,
        line_width: float = 0.07, dot_radius: float = 0.06, show_dots: bool = True,
        tree_width: float = 0.8, tree_opacity: float = 0.8, tree_dash: bool = False,
        show_gates=False, gate_size: float = 0.09, gate_border: bool = True,
        gate_open_color=None, gate_closed_color=None,
        animate: Optional[float] = None, start=None, aspect: Optional[str] = None) -> str:
    """SVG text.

    view          kolam, overlay, tree or side_by_side (show_tree=True means overlay)
    line_width, dot_radius   in dot spacings
    tree_width    tree line width, as a share of line_width
    tree_opacity  0-1;  tree_dash: dashed tree lines
    show_gates    False, True/'all', 'open' (crossings) or 'closed'. Open gates are
                  squares, closed gates are small crosses. gate_size in dot spacings;
                  gate_border=False leaves out the always-closed gates on the outer edge.
    animate       seconds: draw the line as one stroke with a CSS animation (browsers)
    """
    v = resolve_view(view, show_tree)
    c = colors(theme, background, line_color, dot_color, tree_color, gate_open_color, gate_closed_color)
    gates = selected_gates(kolam, show_gates, gate_border)
    W, H, pans = panels(kolam, v, size, margin, aspect)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    if animate:
        out.append("<style>@keyframes kolam-draw{to{stroke-dashoffset:0}}</style>")
    if c["background"]:
        out.append(f'<rect width="100%" height="100%" fill="{c["background"]}"/>')
    loops = kolam.segments(style, start) if any(r != "tree" for r, _ in pans) else []
    for role, fr in pans:
        out.append(f'<g transform="translate({fr.ox:.3f} {fr.oy:.3f}) scale({fr.scale:.4f})">')
        if role in ("tree", "overlay"):
            tw = line_width * tree_width
            dash = f' stroke-dasharray="{tw * 2:.3f} {tw * 2:.3f}"' if tree_dash else ""
            out.append(f'<g stroke="{c["tree"]}" stroke-width="{tw:.4f}" stroke-linecap="round" '
                       f'opacity="{tree_opacity}"{dash}>')
            for pa, pb in tree_segments(kolam):
                out.append(f'<line x1="{pa[0]:.4f}" y1="{pa[1]:.4f}" x2="{pb[0]:.4f}" y2="{pb[1]:.4f}"/>')
            out.append("</g>")
        if role in ("kolam", "overlay"):
            for i, segs in enumerate(loops):
                col = c["line"] if len(loops) == 1 else LOOP_COLORS[i % len(LOOP_COLORS)]
                anim = ""
                if animate and i == 0:
                    anim = (f' pathLength="1" stroke-dasharray="1" stroke-dashoffset="1" '
                            f'style="animation:kolam-draw {animate}s linear forwards"')
                out.append(f'<path d="{svg_path_data(segs)}" fill="none" stroke="{col}" '
                           f'stroke-width="{line_width:.4f}" stroke-linejoin="round" stroke-linecap="round"{anim}/>')
        if gates:
            out.append('<g class="gates">')
            out.extend(svg_gate(g, gate_size, c, line_width * 0.5) for g in gates)
            out.append("</g>")
        if show_dots:
            out.append(f'<g fill="{c["dot"]}">')
            for x, y in kolam.dot_positions():
                out.append(f'<circle cx="{x:.4f}" cy="{y:.4f}" r="{dot_radius}"/>')
            out.append("</g>")
        out.append("</g>")
    out.append("</svg>")
    return "\n".join(out)


# ------------------------------------------------------------------- raster
def _pil():
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        raise ImportError("raster images need Pillow: pip install pillow") from None
    return Image, ImageDraw


def _rgba(hexcol, alpha=255):
    h = hexcol.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


def draw_polyline(draw, pts, width, color):
    """A thick polyline with round joins and round ends."""
    if len(pts) < 2:
        return
    draw.line(pts, fill=color, width=max(1, int(round(width))), joint="curve")
    r = width / 2
    for p in (pts[0], pts[-1]):
        draw.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=color)


def draw_tree_edge(draw, a, b, width, color, dash=False):
    """One tree edge (optionally dashed), from pixel point a to b."""
    if not dash:
        draw_polyline(draw, [a, b], width, color)
        return
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    if L == 0:
        return
    step = width * 2
    t = 0.0
    while t < L:
        t1 = min(L, t + step)
        p0 = (a[0] + (b[0] - a[0]) * t / L, a[1] + (b[1] - a[1]) * t / L)
        p1 = (a[0] + (b[0] - a[0]) * t1 / L, a[1] + (b[1] - a[1]) * t1 / L)
        draw_polyline(draw, [p0, p1], width, color)
        t += 2 * step


def image(kolam, *, style: str = "smooth", size: int = 800, margin: float = 0.9,
          view: Optional[str] = None, show_tree: bool = False,
          theme: str = "floor", background="theme", line_color=None, dot_color=None, tree_color=None,
          line_width: float = 0.07, dot_radius: float = 0.06, show_dots: bool = True,
          tree_width: float = 0.8, tree_opacity: float = 0.8, tree_dash: bool = False,
          show_gates=False, gate_size: float = 0.09, gate_border: bool = True,
          gate_open_color=None, gate_closed_color=None,
          start=None, aspect: Optional[str] = None, supersample: int = 3, per_segment: int = 24):
    """A Pillow RGBA image. Same options as svg()."""
    Image, ImageDraw = _pil()
    v = resolve_view(view, show_tree)
    c = colors(theme, background, line_color, dot_color, tree_color, gate_open_color, gate_closed_color)
    gates = selected_gates(kolam, show_gates, gate_border)
    W, H, pans = panels(kolam, v, size * supersample, margin, aspect)
    bg = _rgba(c["background"]) if c["background"] else (0, 0, 0, 0)
    img = Image.new("RGBA", (W, H), bg)
    tree_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr, tdr = ImageDraw.Draw(img), ImageDraw.Draw(tree_layer)
    loops = kolam.points(style, per_segment, start) if any(r != "tree" for r, _ in pans) else []
    for role, fr in pans:
        lw = line_width * fr.scale
        if role in ("tree", "overlay"):
            for pa, pb in tree_segments(kolam):
                draw_tree_edge(tdr, fr.px(pa), fr.px(pb), lw * tree_width, _rgba(c["tree"]), tree_dash)
    if tree_opacity < 1:
        a = tree_layer.getchannel("A").point(lambda x: int(x * tree_opacity))
        tree_layer.putalpha(a)
    img.alpha_composite(tree_layer)
    for role, fr in pans:
        lw = line_width * fr.scale
        if role in ("kolam", "overlay"):
            for i, pts in enumerate(loops):
                col = c["line"] if len(loops) == 1 else LOOP_COLORS[i % len(LOOP_COLORS)]
                draw_polyline(dr, [fr.px(p) for p in pts], lw, _rgba(col))
        for g in gates:
            draw_gate(dr, g, fr.px, fr.scale, gate_size, c, line_width * 0.5)
        if show_dots:
            r = dot_radius * fr.scale
            for p in kolam.dot_positions():
                x, y = fr.px(p)
                dr.ellipse([x - r, y - r, x + r, y + r], fill=_rgba(c["dot"]))
    if supersample > 1:
        img = img.resize((W // supersample, H // supersample), Image.LANCZOS)
    return img
