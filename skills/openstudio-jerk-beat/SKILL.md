---
name: openstudio-jerk-beat
description: Build textbook jerk drums and 808 in openstudio - 100 BPM, the 3-3-3 syncopated snare, 8th-note clap roll in the drops, quarter-note open hat, offbeat vocal chants, scratches every 2 bars and a bouncing dotted-8th 808 with a pickup. Use for jerk, xaviersobased-style, YT-style or "jerk type beat" requests, or when drums don't feel jerk enough.
---

# Jerk beat

Jerk drums are sparse. The syncopation lives in the snare and the vocal chants, not in busy hats. Copy the grid below exactly. When drums already work in a project, port them unchanged instead of writing new ones.

## Tempo

**100 BPM**, which is felt as 200. At 140 to 150 the same 16th-note grid feels too fast and stops sounding like jerk. Keep the swing at 0.

## The grid (one bar, 16 steps, ticks from the bar start)

| Lane | Sample to search for | Hits | Length | Velocity |
| --- | --- | --- | --- | --- |
| Snare | a tight snare one-shot | steps 1, 4, 7, 10, 11, 14, 16 (ticks 0, 72, 144, 216, 240, 312, 360) | 24 | 0.85, softer 0.7 on 240 and 360 |
| Clap | a clap, drops only | every 8th (0, 48 ... 336) | 24 | 0.8 |
| Open hat | an open hat | every quarter (0, 96, 192, 288) | 96 | 0.7, channel volume 0.78 |
| Chant | a short vocal chant ("hey", "eh", "jerk") | 72, 168, 264, 336 | 72, last 48 | 0.7, last 0.6, channel volume about 0.45 |
| Offbeat | a vocal or FX blip | 48, 240 | 48 | 0.75, channel volume about 0.57 |
| Scratch | a DJ scratch, in a 2-bar pattern | 672 | 48 | 0.75 |

There's no kick and no closed hat. The 808 does the kick's job.

The 808 plays the chord root of each bar in octave 1 (B0 to A#1, keys 23 to 34), four dotted 8ths at 0, 72, 144 and 216 (length 72), then a held pickup at 288 (length 96) on the next bar's root. It never doubles the melody.

`scripts/jerk_drums.py` prints all of it as `write_notes` lists:

```sh
python3 scripts/jerk_drums.py --chords Cmaj7,D,Bm,Em
python3 scripts/jerk_drums.py --chords G,A,D,E --pickup step
```

## Steps

1. `connection_status`, then `set_tempo` 100. Run `analyze_folder` once on the library so the class filters work.
2. Find each sample with `search_samples` (class `snare`, `clap`, `open_hat`, `chant`, `fx`, `808`, with `playback: one_shot`). Audition by name and pick tight, short one-shots. For the 808, set `root_key` from `sample_analysis` (`root_pitch.midi`), which is usually 24 for an 808 tuned to C.
3. Add the sampler channels. Set `cut_itself` on the 808 and on each chant so a new hit stops the last one.
4. Route to mixer inserts: 808, clap, snare and hats get one insert each, and the chants, offbeat and scratch share one Vox FX insert.
5. Create the patterns: `Drums` (16 steps, every lane), `Intro Drums` (16 steps, no clap), `Vox FX` (32 steps, scratch) and `808` (16 steps per chord bar). Write the notes with `replace_lane`.
6. Add the inserts:
   - Snare: `openstudio.transient` attack +4 dB, then `openstudio.delay` sync 1/8 (param 3 = 3), feedback 0.2, mix 0.15.
   - Clap: `openstudio.eq` low shelf 63 Hz +0.6 dB (ids 10, 11), peak 124 Hz +0.8 dB (ids 20, 21).
   - Hats: `openstudio.transient` attack +6, sustain -2, then `openstudio.eq` low cut 300 Hz and high shelf 9 kHz +3 dB (ids 50, 51).
   - 808: `openstudio.floorline` with preset `Effects/Floorline/Jerk Sub Weight`, then `openstudio.compressor` threshold -14, ratio 3, attack 20, release 150, makeup 2.
7. Faders to start from: clap 1.0, snare 0.8, hats 1.2, Vox FX 0.78, 808 1.25 to 1.7. Then check with `render_report`: in a drop the 808 should sit at about -9 LUFS, hats at about -14.7, snare at about -15.7, clap at about -15.5 and Vox FX at about -23.7.
8. Lay out the sections with `openstudio-song-arrangement`. The 808 and the clap roll wait for the first drop.

## Rules

- Hats and 808 hit hard. If either sits under the melody, raise the drums before you cut the melody.
- Don't replace drums the user likes. When they say "textbook jerk", diff the project against the version they liked (patterns, faders, tempo, 808 rhythm) and restore exactly what changed.
- Tempo is part of the groove: a port to a faster song isn't a port.
