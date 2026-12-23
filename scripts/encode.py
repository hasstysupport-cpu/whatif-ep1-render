#!/usr/bin/env python3
"""encode.py -- composed frames + mix -> deliverable mp4.

  python3 encode.py --frames out/final --audio audio_mix.wav --out ep1.mp4 [--fps 30]
"""
import argparse, os, subprocess, sys

ap = argparse.ArgumentParser()
ap.add_argument("--frames", required=True)
ap.add_argument("--audio", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--fps", type=int, default=30)
ap.add_argument("--crf", type=int, default=18)
ap.add_argument("--start", type=int, default=0, help="first frame number if not 1")
a = ap.parse_args()

files = sorted(f for f in os.listdir(a.frames) if f.endswith(".png"))
if not files:
    sys.exit("no frames")
first = int(files[0].split("_")[1].split(".")[0])
start_no = a.start or first
cmd = [
    "ffmpeg", "-y", "-loglevel", "error",
    "-framerate", str(a.fps), "-start_number", str(start_no),
    "-i", os.path.join(a.frames, "f_%05d.png"),
    "-i", a.audio,
    "-c:v", "libx264", "-preset", "slow", "-crf", str(a.crf),
    "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.2",
    "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
    "-shortest", "-movflags", "+faststart",
    a.out,
]
print(" ".join(cmd))
subprocess.run(cmd, check=True)
print("WROTE", a.out, os.path.getsize(a.out), "bytes")
