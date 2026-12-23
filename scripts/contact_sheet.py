"""Contact sheet from preview frames: one row per shot, in shot order.

    python3 scripts/contact_sheet.py --shots scripts/shots.json --dir shots --out out/preview.png
"""
import argparse
import json
import os

from PIL import Image, ImageDraw


def shot_dir(base, name):
    """Frames live in <base>/<name>, or <base>/shot-<name> when they arrived
    from an artifact whose name carries the shot- prefix."""
    for cand in (os.path.join(base, name), os.path.join(base, "shot-" + name)):
        if os.path.isdir(cand):
            return cand
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="scripts/shots.json")
    ap.add_argument("--dir", default="shots")
    ap.add_argument("--out", default="out/preview.png")
    ap.add_argument("--cell", type=int, default=270)
    a = ap.parse_args()

    spec = json.load(open(a.shots))
    if isinstance(spec, list):
        spec = {"fps": 15, "width": 720, "height": 1280, "shots": spec}
    rows = []
    for s in spec["shots"]:
        d = shot_dir(a.dir, s["name"])
        if not d:
            continue
        files = sorted(f for f in os.listdir(d) if f.endswith(".png"))
        if files:
            rows.append((s["name"], [os.path.join(d, f) for f in files]))
    if not rows:
        raise SystemExit("no preview frames")

    # A camera-binding failure looks exactly like a good preview: every shot
    # renders, every artifact uploads, and every frame is the same shot.
    # Compare the first frame of each shot and say so loudly if they match.
    import hashlib
    def digest(path):
        with open(path, "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest()
    firsts = {name: digest(files[0]) for name, files in rows}
    if len(rows) > 1 and len(set(firsts.values())) == 1:
        print("WARNING: all %d shots rendered an identical first frame - the "
              "shot-to-camera binding is missing or wrong in the .blend" % len(rows))

    cols = max(len(f) for _, f in rows)
    cw = a.cell
    ch = int(cw * 16 / 9)
    sheet = Image.new("RGB", (cw * cols, ch * len(rows) + 26 * len(rows)), (18, 18, 18))
    d = ImageDraw.Draw(sheet)
    for r, (name, files) in enumerate(rows):
        y = r * (ch + 26)
        d.text((6, y + 6), name, fill=(255, 255, 255))
        for c, p in enumerate(files):
            im = Image.open(p).convert("RGB").resize((cw, ch))
            sheet.paste(im, (c * cw, y + 24))
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    sheet.save(a.out)
    print(f"wrote {a.out} {sheet.size} from {len(rows)} shots")


main()
