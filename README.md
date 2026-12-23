# WHAT IF — episode 1 render package

Everything the headless render needs. Nothing here needs a GPU.

## Contents
- `ep1_render.blend` — the locked scene: 5 sets, Pip + 4 recoloured side characters, 8 shots on camera
  markers, lighting and animation, 1080x1920 @ 30 fps, frames 1-1740.
- `scripts/render_range.py` — renders any frame range to PNG. `--from --to --out --samples --percent
  --skip-existing --still-frame --bounces --border --crop`.
- `scripts/outline_pass.py` — silhouette matte pass (flat white on black, one sample, only the PIP
  collection visible). This is what the outline is made from.
- `scripts/compose.py` — matte -> 4 px outline ring -> laid over the beauty frames, then burns captions.
- `scripts/overlay.py`, `scripts/captions.json` — type, clock HUD and source lines; scales to any size.
- `fonts/ArchivoBlack-Regular.ttf` — SIL Open Font License 1.1.
- `.github/workflows/render.yml` — test mode renders and times one frame; full mode fans out the eight
  shots across eight runners and uploads each shot's frames as an artifact.

## Local run
```bash
blender -b ep1_render.blend -P scripts/render_range.py -- --from 1 --to 60 --out out/beauty --samples 24
blender -b ep1_render.blend -P scripts/outline_pass.py -- --from 1 --to 60 --out out/matte --only PIP
python3 -m pip install pillow
python3 scripts/compose.py --beauty out/beauty --mask out/matte --out out/final --thickness 4 --spec scripts/captions.json
```

## Notes
- Shot boundaries: S1 1-60, S2 61-180, S3 181-420, S4 421-720, S5 721-1020, S6 1021-1320,
  S7 1321-1560, S8 1561-1740.
- Cycles CPU only. 24 samples with denoising is the intended setting.
- No external assets, no image textures, no paid services. Every material is a flat colour.
