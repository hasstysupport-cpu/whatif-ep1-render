#!/usr/bin/env python3
"""render_range.py -- headless frame-range renderer for the WHAT IF series.

Usage:
  blender -b <scene.blend> -P render_range.py -- \
      --from 1 --to 120 --out /path/to/frames [--samples 24] [--engine CYCLES] \
      [--percent 100] [--skip-existing] [--still-frame 45]

Works the same on a laptop, in CI, or on a render farm. No absolute paths are
baked in: every path is an argument, and defaults resolve relative to this file.
"""
import bpy, sys, os, argparse, time

def parse():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--from", dest="frm", type=int, default=1)
    p.add_argument("--to", dest="to", type=int, default=1)
    p.add_argument("--out", dest="out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "frames"))
    p.add_argument("--samples", type=int, default=24)
    p.add_argument("--engine", default="CYCLES")
    p.add_argument("--percent", type=int, default=100)
    p.add_argument("--skip-existing", action="store_true")
    p.add_argument("--still-frame", type=int, default=0)
    p.add_argument("--threads", type=int, default=0)
    p.add_argument("--adaptive-threshold", type=float, default=0.01)
    p.add_argument("--bounces", type=int, default=4)
    p.add_argument("--border", default="")
    p.add_argument("--crop", action="store_true")
    return p.parse_args(argv)

a = parse()
sc = bpy.context.scene
sc.render.engine = a.engine
if a.engine == 'CYCLES':
    sc.cycles.device = 'CPU'
    sc.cycles.samples = a.samples
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = a.adaptive_threshold
    sc.cycles.max_bounces = a.bounces
    if a.border:
        x0, y0, x1, y1 = [float(v) for v in a.border.split(",")]
        sc.render.use_border = True
        sc.render.use_crop_to_border = a.crop
        sc.render.border_min_x, sc.render.border_min_y = x0, y0
        sc.render.border_max_x, sc.render.border_max_y = x1, y1
    if a.threads:
        sc.render.threads_mode = 'FIXED'
        sc.render.threads = a.threads
sc.render.resolution_percentage = a.percent
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGB'
sc.render.use_overwrite = True
sc.render.use_placeholder = True
os.makedirs(a.out, exist_ok=True)

if a.still_frame:
    sc.frame_set(a.still_frame)
    sc.render.filepath = os.path.join(a.out, "still_%05d.png" % a.still_frame)
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print("RENDERED %s in %.1fs" % (sc.render.filepath, time.time() - t))
else:
    for f in range(a.frm, a.to + 1):
        path = os.path.join(a.out, "f_%05d.png" % f)
        if a.skip_existing and os.path.exists(path) and os.path.getsize(path) > 0:
            continue
        sc.frame_set(f)
        sc.render.filepath = path
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print("FRAME %d %.2fs" % (f, time.time() - t), flush=True)
print("DONE")
