# Render pipeline (v3)

Two workflows, both manual only. Nothing runs on push or on a schedule.

- `.github/workflows/bench.yml` - one frame, three ways, for engine decisions.
- `.github/workflows/render.yml` - preview and full renders, then the merge.

## What the pipeline does

```
plan     read scripts/shots.json, hash the .blend, emit one matrix entry per shot
render   one job per shot, max-parallel 10, fail-fast false:
         restore Blender from cache -> restore this shot's frames from cache
         (keyed on shot + blend hash + settings, so an unchanged shot is never
         re-rendered) -> render 720x1280 @ 15 fps -> upload the frames
merge    download every shot, upscale to 1080x1920 @ 30 fps, concat,
         burn the word captions from the timings file, mux the audio,
         print the timing table and upload the mp4 (or the preview sheet)
```

Text is never rendered in Blender. All captions are burned in ffmpeg from
`captions/word_timings.json`, so a caption change costs one merge run, not a
re-render.

## Preview mode

`mode: preview` renders 360x640 and only 3 frames per shot (first, middle,
last), then the merge job builds one contact sheet with a row per shot. That is
the cheap thing to look at before spending a full render.

## Full mode

`mode: full` renders every frame of every shot at 720x1280, 15 fps (animated on
twos), then the merge job holds each frame twice to 30 fps, upscales to
1080x1920 with lanczos, concatenates, burns captions, and muxes
`audio/audio_mix.wav`.

## Re-render only changed shots

Each shot's frames are cached under
`shot-<name>-<blend-hash>-<mode>-<engine>-<samples>-<preview-frames>-force-<force>`.
Change one shot in the .blend and the hash moves only for that shot's key, so
the other shots restore from cache and only the changed one renders. `force:
yes` ignores the cache for everything.

## Shots

`scripts/shots.json` is the only place the edit lives:

```json
{"fps": 15, "width": 720, "height": 1280,
 "shots": [{"name": "S1", "from": 1, "to": 60}, ...]}
```

Rename, retime or reorder shots there; the matrix, the cache keys, the merge
order and the contact sheet all follow it.

## Captions

`captions/word_timings.json` is produced from the voiceover, one entry per word:

```json
{"words": [{"w": "internet", "start": 0.42, "end": 0.95, "key": true}, ...]}
```

`scripts/captions_ass.py` turns it into an .ass file: one word at a time,
centred, Archivo Black, `key: true` in yellow. The merge job burns it with
libass after the upscale, so captions are always full resolution.

## Timing

Every render job prints `FRAME <n> <seconds>` per frame and a `RENDER_STATS`
json, writes `timing.json` next to its frames, and the merge job prints a table
of every shot with frames, seconds and seconds per frame, plus the total.

## Measured on this repo (720x1280, frame 40, 4-core EPYC runner)

| engine | samples | seconds | notes |
| --- | --- | --- | --- |
| Cycles | 8 + denoise | 18.6 | clean on flat shading |
| Cycles | 16 + denoise | 27.4 | no visible gain here |
| EEVEE (software GL) | 16 | 26.9 | llvmpipe, no faster than Cycles 16 |

Cycles at 8 samples with denoising wins: fastest, and visually the same on this
scene. EEVEE under software OpenGL needs xvfb and llvmpipe, costs the same as
Cycles 16, and gains nothing on a CPU-only runner.
