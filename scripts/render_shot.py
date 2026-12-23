"""Render one shot headlessly: Cycles or EEVEE, any size, any frame subset.

    blender -b scene.blend -P scripts/render_shot.py -- \
        --from 1 --to 60 --out shots/S1 --w 720 --h 1280 --fps 15 \
        --engine CYCLES --samples 8

Preview mode renders only N frames spread across the shot:  --preview 3

Prints one line per frame (FRAME <n> <seconds>) and a final RENDER_STATS
json with per-frame and total timings, so the workflow can report render
cost per job and in the merge summary.
"""
import argparse
import json
import os
import sys
import time

import bpy


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(prog="render_shot")
    p.add_argument("--from", dest="frm", type=int, required=True)
    p.add_argument("--to", type=int, required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--w", type=int, default=720)
    p.add_argument("--h", type=int, default=1280)
    p.add_argument("--fps", type=int, default=15)
    p.add_argument("--engine", default="CYCLES")
    p.add_argument("--samples", type=int, default=8)
    p.add_argument("--denoise", type=int, default=1)
    p.add_argument("--preview", type=int, default=0, help="render only N frames spread across the shot")
    p.add_argument("--still", type=int, default=0)
    p.add_argument("--camera", default="", help="camera object to render through; default is the scene camera")
    p.add_argument("--prefix", default="f_")
    return p.parse_args(argv)


def main():
    a = parse()
    sc = bpy.context.scene

    if a.engine.upper().startswith("BLENDER_EEVEE") or a.engine.upper() == "EEVEE":
        try:
            sc.render.engine = "BLENDER_EEVEE_NEXT"
        except TypeError:
            sc.render.engine = "BLENDER_EEVEE"
        try:
            sc.eevee.taa_render_samples = max(4, a.samples)
            sc.eevee.use_raytracing = False
        except Exception:
            pass
    else:
        sc.render.engine = "CYCLES"
        sc.cycles.device = "CPU"
        sc.cycles.samples = a.samples
        sc.cycles.use_adaptive_sampling = True
        sc.cycles.adaptive_threshold = 0.02
        sc.cycles.use_denoising = bool(a.denoise)
        sc.cycles.max_bounces = 4

    if a.camera:
        cam = bpy.data.objects.get(a.camera)
        if cam is None:
            raise SystemExit(f"camera not found: {a.camera}")
        sc.camera = cam

    sc.render.resolution_x = a.w
    sc.render.resolution_y = a.h
    sc.render.resolution_percentage = 100
    sc.render.fps = a.fps
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.color_depth = "8"
    sc.render.use_file_extension = True
    sc.render.use_overwrite = True
    os.makedirs(a.out, exist_ok=True)

    if a.still:
        frames = [a.still]
    elif a.preview and a.preview > 0:
        span = a.to - a.frm + 1
        if a.preview >= span:
            frames = list(range(a.frm, a.to + 1))
        else:
            step = (span - 1) / float(a.preview - 1) if a.preview > 1 else 0
            frames = sorted({int(round(a.frm + i * step)) for i in range(a.preview)})
    else:
        frames = list(range(a.frm, a.to + 1))

    print(f"[render_shot] {sc.render.engine} samples={a.samples} "
          f"{a.w}x{a.h}@{a.fps} frames={len(frames)}", flush=True)

    started = time.time()
    per_frame = []
    for f in frames:
        sc.frame_set(f)
        path = os.path.join(a.out, f"{a.prefix}{f:05d}.png")
        sc.render.filepath = path
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        per_frame.append(dt)
        print(f"FRAME {f} {dt:.2f}s", flush=True)

    total = time.time() - started
    stats = {
        "engine": sc.render.engine,
        "samples": a.samples,
        "resolution": [a.w, a.h],
        "fps": a.fps,
        "frames": len(frames),
        "seconds": round(total, 2),
        "seconds_per_frame": round(total / len(frames), 2) if frames else 0.0,
        "frames_per_minute": round(len(frames) / total * 60, 2) if total else 0.0,
        "per_frame_seconds": [round(x, 2) for x in per_frame],
        "preview": a.preview,
    }
    with open(os.path.join(a.out, "timing.json"), "w") as fh:
        json.dump(stats, fh, indent=2)
    print("RENDER_STATS " + json.dumps(stats), flush=True)


main()
