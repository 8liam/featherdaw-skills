---
name: openstudio-mix-master
description: Mix and master a beat in openstudio with built-in processors and check it by measurement, since the agent can't listen - insert chains for 808, hats, snare, clap and melody, a master chain (EQ, Tri Squash, soft clipper, limiter), per-section LUFS targets from render_report, then render_wav and render_stems. Use for "mix and master", "hats or 808 should hit harder", "melody too loud", "duck the melody", or when rendering the final WAV and stems.
---

# Mix and master

You can't hear the mix. Every decision comes from `render_report` (LUFS and peak per section and per mixer track) and `render_wav` (integrated LUFS, peak and tempo estimate). Tell the user the numbers are measurements, not listening.

## Insert chains

Parameter ids come from `get_processor_params`. Set them with `set_processor_param`, many at once inside `apply_batch`.

| Track | Chain |
| --- | --- |
| 808 | `openstudio.floorline` preset `Effects/Floorline/Jerk Sub Weight`, then `openstudio.compressor` threshold -14 dB (id 0), ratio 3 (1), attack 20 ms (2), release 150 ms (3), makeup 2 dB (5) |
| Hats | `openstudio.transient` attack +6 (0), sustain -2 (1), then `openstudio.eq` low cut 300 Hz (0, on with 3), high shelf 9 kHz (50) +3 dB (51) |
| Snare | `openstudio.transient` attack +4, then `openstudio.delay` sync 1/8 (id 3 = 3), feedback 0.2 (1), mix 0.15 (2) |
| Clap | `openstudio.eq` low shelf 63 Hz +0.6 dB (10, 11), peak 124 Hz +0.8 dB (20, 21) |
| Hook lead | `openstudio.eq` low cut 150 Hz, `openstudio.delay` sync 1/8D (3 = 4), feedback 0.3, mix 0.15, `openstudio.reverb` decay 2000 ms (1), mix 0.2 (5) |
| Bell | `openstudio.eq` low cut 200 Hz, `openstudio.reverb` decay 3000 ms, mix 0.35 |
| Counter | `openstudio.eq` low cut 350 Hz |
| Pad | `openstudio.eq` low cut 200 Hz |

## Master chain (mixer track 0, in this order)

1. `openstudio.eq`: low cut 25 Hz (0, on with 3), high shelf 10 kHz (50) +1.5 dB (51).
2. `openstudio.trisquash`: depth 0.25 (id 3).
3. `openstudio.soft_clipper`: input 0 dB (id 0), threshold -1 dB (id 1). More input crushes the mix: one try with input boosted measured -6.7 LUFS with flat -2 dBFS peaks.
4. `openstudio.limiter`: gain 2 dB (id 0), ceiling -1 dB (id 1), release 100 ms (id 2).

## Level targets

These come from the reference song, measured in a drop by `render_report`:

| Track | LUFS |
| --- | --- |
| 808 | about -9 (the loudest part) |
| Hook lead | about -14 |
| Hats | about -14.7 |
| Bell | about -15 |
| Clap | about -15.5 |
| Snare | about -15.7 |
| Counter | about -20 |
| Vox FX | about -23.7 |
| Pad | about -24.5 |

The whole song should land around -8 to -9.5 LUFS integrated with a -1.0 dBFS peak. A drop should be about 5 dB louder than a break.

## Steps

1. `save_project`, because in live mode some tools read the project file.
2. Add the chains above. Keep what's already there; read `project_snapshot` first.
3. Run `render_report`. Compare each track to the targets and move faders with `set_mixer_track` (linear gain: -5 dB is about x0.56 and +3 dB is about x1.41). Raise the drums before you cut the melody.
4. Run `render_report` again after big moves. Say which numbers you measured and which you estimated.
5. `save_project`, then `render_wav` to `<name>-vN.wav` and `render_stems` with `name: "<name>-vN"` into a stems folder. Bump N each round so the user can compare.
6. Report the file paths, the integrated LUFS and the peak.

## Rules

- "Melody too loud" or "duck it": take the melody 3 to 5 dB down, then check that the 808 and hats still lead the drop.
- "Hats and 808 harder": raise the transient attack and the fader, never the soft clipper input.
- A mixer track with a near-zero fader (about 0.0002) is effectively muted. If the user set it, leave it and mention it.
- `mix_analyze` and `mix_apply_suggestions` only see built-in processors. Third-party plugins measure as silent.
