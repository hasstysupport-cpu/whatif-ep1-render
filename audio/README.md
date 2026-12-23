`audio_mix.wav` goes here: the final voiceover + music + sfx mix, 48 kHz stereo,
exactly as long as the episode. `scripts/assemble.py` muxes it with `-shortest`,
so if it is shorter than the picture the mp4 is cut to the audio length.
