"""Merge rendered shots into the deliverable: upscale, captions, audio, mp4.

    python3 scripts/assemble.py --shots scripts/shots.json --dir shots \
        --out out/ep1.mp4 --audio audio/audio_mix.wav --timings captions/word_timings.json

Per shot: 720x1280 @15 fps PNGs -> 1080x1920 @30 fps (each source frame held
twice, i.e. animated on twos), then the shots are concatenated, the word-by-word
captions are burned in with libass from the timings file, and the audio is muxed.
All text lives here, not in Blender.

Preview mode (--preview) skips video and only reports what it found, so the
contact sheet can be built from the same frame set.
"""
import argparse
import json
import os
import subprocess
import sys


# One caption band for the whole episode. Top of the box at 1330, bottom no
# lower than 1500, so the words sit under the subject and clear of the Shorts UI
# at 1552. Fixed here on purpose: captions are a property of the show, not of a
# run. The soft shadow and the heavy stroke come from captions_ass.py.
CAPTION_BAND = (1330, 1500)


def run(cmd, **kw):
    print("+", " ".join(cmd), flush=True)
    try:
        subprocess.run(cmd, check=True, **kw)
    except FileNotFoundError:
        sys.exit(f"{cmd[0]}: not found. The merge job installs ffmpeg with apt; "
                 f"if you are running this by hand, install it first.")


def shot_dir(base, name):
    for cand in (os.path.join(base, name), os.path.join(base, "shot-" + name)):
        if os.path.isdir(cand):
            return cand
    return None


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-count_frames", "-show_entries",
         "format=duration,size:stream=codec_type,width,height,r_frame_rate,nb_read_frames",
         "-of", "json", path], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="scripts/shots.json")
    ap.add_argument("--dir", default="shots")
    ap.add_argument("--out", default="out/ep1.mp4")
    ap.add_argument("--audio", default="")
    ap.add_argument("--timings", default="")
    ap.add_argument("--src-fps", type=int, default=0)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--height", type=int, default=1920)
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--work", default="out/work")
    a = ap.parse_args()

    spec = json.load(open(a.shots))
    if isinstance(spec, list):
        spec = {"fps": 15, "width": 720, "height": 1280, "shots": spec}
    src_fps = a.src_fps or spec.get("fps", 15)
    os.makedirs(a.work, exist_ok=True)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)

    present, missing = [], []
    for s in spec["shots"]:
        d = shot_dir(a.dir, s["name"])
        n = len([f for f in os.listdir(d) if f.endswith(".png")]) if d else 0
        (present if n else missing).append((s, n))
    print("shots present:", ", ".join(f"{s['name']}({n})" for s, n in present) or "none")
    if missing:
        print("shots missing:", ", ".join(s["name"] for s, _ in missing))

    if a.preview:
        print("preview mode: frames only, no video")
        return

    if not present:
        sys.exit("no shot frames found")

    segs = []
    for s, n in present:
        src = shot_dir(a.dir, s["name"])
        seg = os.path.join(a.work, f"{s['name']}.mp4")
        run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(src_fps),
             "-start_number", str(s["from"]), "-i", os.path.join(src, "f_%05d.png"),
             "-vf", f"scale={a.width}:{a.height}:flags=lanczos,fps={a.fps}",
             "-c:v", "libx264", "-crf", "16", "-preset", "veryfast",
             "-pix_fmt", "yuv420p", seg])
        segs.append(seg)

    lst = os.path.join(a.work, "concat.txt")
    with open(lst, "w") as fh:
        for seg in segs:
            fh.write(f"file '{os.path.abspath(seg)}'\n")
    silent = os.path.join(a.work, "silent.mp4")
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
         "-i", lst, "-c", "copy", silent])

    ass = ""
    if a.timings and os.path.exists(a.timings):
        ass = os.path.join(a.work, "captions.ass")
        run([sys.executable, "scripts/captions_ass.py", "--timings", a.timings, "--out", ass,
             "--top", str(CAPTION_BAND[0]), "--bottom", str(CAPTION_BAND[1])])
    else:
        print("no timings file: skipping captions")

    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", silent]
    if a.audio and os.path.exists(a.audio):
        cmd += ["-i", a.audio]
    if ass:
        cmd += ["-vf", f"ass={ass}"]
    cmd += ["-c:v", "libx264", "-crf", str(a.crf), "-preset", "medium", "-pix_fmt", "yuv420p"]
    if a.audio and os.path.exists(a.audio):
        cmd += ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest"]
    cmd += ["-movflags", "+faststart", a.out]
    run(cmd)

    info = probe(a.out)
    print(json.dumps(info, indent=2))
    for st in info["streams"]:
        if st["codec_type"] == "video":
            print(f"FINAL video {st['width']}x{st['height']} {st['r_frame_rate']} frames={st.get('nb_read_frames')}")
    print(f"FINAL duration {info['format']['duration']} s, {info['format']['size']} bytes")


main()
