#!/usr/bin/env python3
"""overlay.py -- burns the text layer (question type, clock HUD, source line) onto
rendered frames. Text is composited at full resolution so it stays crisp and can be
changed without re-rendering 3D.

  python3 overlay.py --spec captions.json --in frames --out comp
  python3 overlay.py --spec captions.json --still frames/f_00002.png --out stills
"""
import argparse, json, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920
SAFE = dict(left=64, right=W - 64, top=110, bottom=1552)   # Shorts UI sits below/right
HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(HERE, "fonts")
if not os.path.isdir(FONT_DIR):
    FONT_DIR = os.path.join(os.path.dirname(HERE), "fonts")
F_BIG = os.path.join(FONT_DIR, "ArchivoBlack-Regular.ttf")
F_UI = os.path.join(FONT_DIR, "ArchivoBlack-Regular.ttf")

def font(size, path=F_BIG):
    return ImageFont.truetype(path, size)

def wrap(draw, text, fnt, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= maxw:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def draw_block(img, lines, fnt, y, color=(255, 255, 255), leading=1.06, shadow=True, align="center"):
    d = ImageDraw.Draw(img)
    lh = int(fnt.size * leading)
    total = lh * len(lines)
    y0 = y - total // 2
    for i, ln in enumerate(lines):
        w = d.textlength(ln, font=fnt)
        x = (W - w) // 2 if align == "center" else SAFE["left"]
        yy = y0 + i * lh
        if shadow:
            for ox, oy in ((0, 6), (3, 6), (-3, 6)):
                d.text((x + ox, yy + oy), ln, font=fnt, fill=(0, 0, 0, 150))
        d.text((x, yy), ln, font=fnt, fill=color)
    return y0, total

_SCRIM = None
def scrim(img, y0, y1, peak=150):
    global _SCRIM
    if _SCRIM is None:
        g = Image.new("L", (1, 512), 0)
        px = g.load()
        for i in range(512):
            t = i / 511.0
            v = int(peak * (1.0 - abs(t - 0.5) * 2.0) ** 1.4)
            px[0, i] = v
        _SCRIM = g
    band = _SCRIM.resize((img.width, max(2, y1 - y0)))
    black = Image.new("RGB", img.size, (0, 0, 0))
    mask = Image.new("L", img.size, 0)
    mask.paste(band, (0, y0))
    img.paste(black, (0, 0), mask)

_VIG = None
def vignette(img, strength=0.42):
    global _VIG
    if _VIG is None or _VIG.size != img.size:
        w, h = img.size
        m = Image.new("L", (w, h), 0)
        d = ImageDraw.Draw(m)
        steps = 26
        for i in range(steps):
            t = i / (steps - 1.0)
            a = int(255 * strength * (t ** 2.2))
            inset_x = int(w * 0.5 * (1 - t))
            inset_y = int(h * 0.5 * (1 - t))
            d.rectangle([inset_x, inset_y, w - inset_x, h - inset_y], outline=a, width=max(2, w // 40))
        _VIG = m.filter(ImageFilter.GaussianBlur(w // 12))
    black = Image.new("RGB", img.size, (0, 0, 0))
    img.paste(black, (0, 0), _VIG)

def overlay_frame(img, beat, t_in_beat):
    """beat: dict with hud, type, sub, src, type_delay (seconds)"""
    global W, H, SAFE
    W, H = img.size
    k = W / 1080.0
    SAFE = dict(left=int(64 * k), right=int(W - 64 * k), top=int(110 * k), bottom=int(1552 * k))
    beat = dict(beat)
    for key in ("type_size", "sub_size"):
        if key in beat:
            beat[key] = int(beat[key] * k)
    for key in ("type_y", "sub_y"):
        if key in beat:
            beat[key] = int(beat[key] * k)
    d = ImageDraw.Draw(img, "RGBA")
    # clock / counter HUD
    hud = beat.get("hud")
    if hud:
        f = font(int(58 * W / 1080), F_UI)
        tw = d.textlength(hud, font=f)
        x, y = SAFE["left"], SAFE["top"]
        d.rounded_rectangle([x - int(18*W/1080), y - int(14*W/1080), x + tw + int(18*W/1080), y + int(58*W/1080)], radius=14, fill=(10, 14, 22, 130))
        d.text((x, y - 4), hud, font=f, fill=(255, 255, 255))
    hud2 = beat.get("hud2")
    if hud2:
        f = font(int(40 * W / 1080), F_UI)
        tw = d.textlength(hud2, font=f)
        x, y = SAFE["left"], SAFE["top"] + 78
        d.rounded_rectangle([x - int(14*W/1080), y - int(10*W/1080), x + tw + int(14*W/1080), y + int(46*W/1080)], radius=10, fill=(10, 14, 22, 110))
        d.text((x, y), hud2, font=f, fill=(230, 236, 245))

    delay = beat.get("type_delay", 0.0)
    if t_in_beat + 1e-6 < delay:
        return img
    # One type scale for the whole episode: every beat uses the same two sizes.
    # Long lines wrap to more lines instead of growing or shrinking, and the sub
    # line is anchored under the type block so it can never drop onto a face.
    TYPE_SIZE = int(round(88 * k))
    SUB_SIZE = int(round(56 * k))
    typ = beat.get("type")
    block_bottom = None
    if typ:
        f = font(TYPE_SIZE)
        lines = wrap(d, typ, f, SAFE["right"] - SAFE["left"])
        ty = int(beat.get("type_y", 380))
        lh = int(f.size * 1.06)
        scrim(img, ty - int(180 * k), ty + int(40 * k) + lh * len(lines), 165)
        y0, total = draw_block(img, lines, f, ty, align="center")
        block_bottom = y0 + total
    sub = beat.get("sub")
    if sub:
        f2 = font(SUB_SIZE, F_UI)
        lines2 = wrap(d, sub, f2, SAFE["right"] - SAFE["left"])
        base = block_bottom if block_bottom is not None else int(beat.get("type_y", 380))
        draw_block(img, lines2, f2, base + int(48 * k), color=(255, 224, 130), align="center")
    vignette(img)
    src = beat.get("src")
    if src:
        f3 = font(int(30 * W / 1080), F_UI)
        tw = d.textlength(src, font=f3)
        x = (W - tw) // 2
        y = SAFE["bottom"] - 46
        d.text((x + 2, y + 2), src, font=f3, fill=(0, 0, 0, 140))
        d.text((x, y), src, font=f3, fill=(214, 222, 232, 220))
    return img

def beat_at(spec, frame):
    for b in spec["beats"]:
        if b["from"] <= frame <= b["to"]:
            return b, (frame - b["from"]) / spec.get("fps", 30.0)
    return None, 0.0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--in", dest="ind")
    ap.add_argument("--out", required=True)
    ap.add_argument("--still")
    ap.add_argument("--frame", type=int, default=0)
    a = ap.parse_args()
    spec = json.load(open(a.spec))
    os.makedirs(a.out, exist_ok=True)
    if a.still:
        fr = a.frame or 1
        img = Image.open(a.still).convert("RGB")
        b, t = beat_at(spec, fr)
        if b:
            overlay_frame(img, b, t)
        out = os.path.join(a.out, os.path.basename(a.still))
        img.save(out)
        print("WROTE", out)
        return
    files = sorted(f for f in os.listdir(a.ind) if f.endswith(".png"))
    for fn in files:
        fr = int(fn.split("_")[1].split(".")[0])
        img = Image.open(os.path.join(a.ind, fn)).convert("RGB")
        b, t = beat_at(spec, fr)
        if b:
            overlay_frame(img, b, t)
        img.save(os.path.join(a.out, fn))
    print("WROTE", len(files), "frames to", a.out)

if __name__ == "__main__":
    main()
