"""Animate the kolam being drawn in one stroke.

Needs: pip install "kolam[image]" and ffmpeg on your PATH (https://ffmpeg.org).
Without ffmpeg, the script still saves an animated SVG and a few frames.

Run:  python 07_video.py
"""
import shutil
from pathlib import Path

import kolam

OUT = Path(__file__).parent / "output"
OUT.mkdir(exist_ok=True)

k = kolam.generate(7, symmetry="c4", seed=27)

# Works everywhere: an SVG that animates itself in a browser (6 seconds).
k.to_svg(OUT / "animated.svg", animate=6)

# Frames as Pillow images, no ffmpeg needed. Save every 30th.
for i, frame in enumerate(k.frames(duration=4, fps=15, size=400)):
    if i % 30 == 0:
        frame.save(OUT / f"frame_{i:03}.png")

if not shutil.which("ffmpeg"):
    print("ffmpeg not found: saved animated.svg and frames only")
    raise SystemExit

# 1. Simple: dots appear, then the line draws over a faint guide.
k.to_video(OUT / "draw.mp4", speed=4, phases=["dots", "stroke"], ghost=0.12, size=720)

# 2. Teaching: tree grows with its gates, kolam draws beside it, tall for a phone.
k.to_video(OUT / "teach_reel.mp4", view="side_by_side", aspect="9:16",
           phases=["dots", "tree", "stroke"], show_gates=True,
           speed=5, size=1080, theme="paper", tree_opacity=1)

# 3. Tree grows on the kolam itself, then fades as the line draws.
k.to_video(OUT / "tree_fades.mp4", phases=["tree", "stroke"], tree_after="fade", speed=5, size=720)

# 4. Small looping GIF, and a transparent WebM to put over other videos.
small = kolam.generate(5, symmetry="c4", seed=3)
small.to_video(OUT / "loop.gif", speed=4, size=360, fps=20)
small.to_video(OUT / "overlay.webm", theme="transparent", line_color="#E3A33A",
               dot_color="#E3A33A", speed=4, size=480)

# How long will a video be? speed = dots per second.
plan = kolam.video.plan(k, speed=4, phases=["dots", "stroke"])
print(f"draw.mp4 is about {plan['seconds']:.1f} s, {plan['total_frames']} frames")
print("saved to", OUT)
