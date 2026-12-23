"""Turn a word-timing file into an .ass subtitle file for ffmpeg.

    python3 scripts/captions_ass.py --timings captions/word_timings.json --out out/ep1.ass

Timings schema (produced from the Kokoro voiceover):
    {"words": [{"w": "The", "start": 0.0, "end": 0.18},
               {"w": "internet", "start": 0.18, "end": 0.55, "key": true}, ...]}
start/end are seconds on the final timeline. A word with "key": true is drawn
in yellow. One word on screen at a time, centred, big and bold.
"""
import argparse
import json


def ass_time(t):
    if t < 0:
        t = 0.0
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t % 60
    return f"{h:d}:{m:02d}:{s:05.2f}"


def esc(word):
    return word.replace("\\", "").replace("{", "(").replace("}", ")")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--timings", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--font", default="Archivo Black")
    ap.add_argument("--size", type=int, default=104)
    ap.add_argument("--y", type=int, default=1520, help="baseline of the word; keep clear of the character and the Shorts UI")
    ap.add_argument("--playres", default="1080x1920")
    a = ap.parse_args()

    w, h = [int(v) for v in a.playres.lower().split("x")]
    spec = json.load(open(a.timings))
    words = spec["words"]
    yellow = "&H0000FFFF"
    white = "&H00FFFFFF"

    lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {w}",
        f"PlayResY: {h}",
        "WrapStyle: 0",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Word,{a.font},{a.size},{white},{white},&H00000000,&H80000000,"
        f"-1,0,0,0,100,100,0,0,1,7,4,5,0,0,0,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]

    for wd in words:
        start = float(wd["start"])
        end = float(wd.get("end", start + 0.25))
        if end <= start:
            end = start + 0.08
        colour = yellow if wd.get("key") else white
        text = esc(wd["w"]).upper()
        lines.append(
            f"Dialogue: 0,{ass_time(start)},{ass_time(end)},Word,,0,0,0,,"
            f"{{\\an5\\pos({w//2},{a.y})\\c{colour}}}{text}"
        )
    with open(a.out, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"wrote {a.out}: {len(words)} words")


main()
