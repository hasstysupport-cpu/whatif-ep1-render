#!/usr/bin/env python3
"""compose.py -- beauty frames + silhouette matte -> outlined frames, then captions.

  python3 compose.py --beauty DIR --mask DIR --out DIR [--thickness 3] [--spec captions.json]
"""
import argparse, os
from PIL import Image, ImageFilter, ImageDraw

def outline_frame(beauty, mask, thickness=3, color=(8, 10, 14)):
    mask = mask.convert("L").point(lambda v: 255 if v > 40 else 0)
    k = max(3, thickness * 2 + 1)
    grown = mask.filter(ImageFilter.MaxFilter(k))
    ring = Image.new("L", mask.size, 0)
    ring.paste(grown)
    inner = grown.filter(ImageFilter.MinFilter(k))
    ring = Image.composite(Image.new("L", mask.size, 255), Image.new("L", mask.size, 0), grown)
    # ring = grown minus original mask
    inv = mask.point(lambda v: 255 - v)
    from PIL import ImageChops
    ring = ImageChops.multiply(grown, inv)
    ring = ring.filter(ImageFilter.GaussianBlur(0.6))
    layer = Image.new("RGB", mask.size, color)
    beauty.paste(layer, (0, 0), ring)
    return beauty

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--beauty", required=True)
    ap.add_argument("--mask", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--thickness", type=int, default=3)
    ap.add_argument("--spec")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    files = sorted(f for f in os.listdir(a.beauty) if f.endswith(".png"))
    if a.limit:
        files = files[:a.limit]
    spec = None
    if a.spec:
        import json
        spec = json.load(open(a.spec))
        import overlay as OV
    done = 0
    for fn in files:
        mp = os.path.join(a.mask, "m_" + fn.split("_")[-1])
        b = Image.open(os.path.join(a.beauty, fn)).convert("RGB")
        if os.path.exists(mp):
            m = Image.open(mp).convert("L")
            if m.size != b.size:
                m = m.resize(b.size, Image.NEAREST)
            b = outline_frame(b, m, a.thickness)
        if spec:
            fr = int(fn.split("_")[1].split(".")[0])
            beat, t = OV.beat_at(spec, fr)
            if beat:
                b = OV.overlay_frame(b, beat, t)
        b.save(os.path.join(a.out, fn))
        done += 1
        if done % 50 == 0:
            print("COMPOSED", done, flush=True)
    print("WROTE", done, "frames to", a.out)

if __name__ == "__main__":
    main()
