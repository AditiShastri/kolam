# Examples

Run any script from this folder. Pictures and videos go to `examples/output/`.

| Script | What it shows |
|---|---|
| `01_quickstart.py` | Make a kolam, print its facts, save SVG and PNG |
| `02_shapes.py` | Rows, rectangles, masks, presets, your own preset |
| `03_symmetry.py` | Every symmetry, and why some are impossible |
| `04_your_own_tree.py` | Your own tree as an edge list or ASCII art; share codes |
| `05_tile_doctor.py` | Check tiles from a hand drawing and repair them |
| `06_tree_and_gates.py` | Show the spanning tree and the gates |
| `07_video.py` | Stroke animations: MP4, Reel, GIF, transparent WebM, animated SVG |
| `08_counting_and_steps.py` | Count kolams, fair sampling, drawing guide, points |

Install first:

```
pip install "kolam[image]"     # Pillow, for PNG and video frames
```

Video (`07_video.py`) also needs [ffmpeg](https://ffmpeg.org). Without it, the script saves an animated SVG and some frames.
