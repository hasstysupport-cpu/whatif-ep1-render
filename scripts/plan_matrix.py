"""Build the render matrix from scripts/shots.json.

    python3 scripts/plan_matrix.py --shots scripts/shots.json --scene ep1_render.blend \
        --mode preview --only S1,S3 >> "$GITHUB_OUTPUT"

Emits: matrix (json for strategy.matrix), blend_hash, total_frames, shot_count.
A shot may name its own camera in shots.json ("camera": "CAM_S2"); without one
the scene camera is used. Cameras can also be bound with timeline markers, in
which case leave "camera" out and the marker wins.
The blend hash is what makes "re-render only changed shots" work: every shot's
frame cache is keyed on it, so an unchanged scene restores frames instead of
rendering them again.
"""
import argparse
import hashlib
import json
import os


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="scripts/shots.json")
    ap.add_argument("--scene", default="ep1_render.blend")
    ap.add_argument("--only", default="")
    ap.add_argument("--mode", default="full")
    args = ap.parse_args()

    spec = json.load(open(args.shots))
    if isinstance(spec, list):  # a bare list of shots is accepted too
        spec = {"fps": 15, "width": 720, "height": 1280, "shots": spec}
    wanted = [s.strip() for s in args.only.split(",") if s.strip()]
    shots = [s for s in spec["shots"] if not wanted or s["name"] in wanted]
    missing = [w for w in wanted if w not in {s["name"] for s in spec["shots"]}]
    if missing:
        raise SystemExit(f"unknown shot(s): {missing}")

    h = hashlib.sha256()
    with open(args.scene, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)

    matrix = {"include": [
        {"shot": s["name"], "from": s["from"], "to": s["to"],
         "camera": s.get("camera", "")}
        for s in shots]}
    print("matrix=" + json.dumps(matrix, separators=(",", ":")))
    print("blend_hash=" + h.hexdigest()[:12])
    print("shot_count=" + str(len(shots)))
    print("total_frames=" + str(sum(s["to"] - s["from"] + 1 for s in shots)))
    print("fps=" + str(spec.get("fps", 15)))
    print("width=" + str(spec.get("width", 720)))
    print("height=" + str(spec.get("height", 1280)))


main()
