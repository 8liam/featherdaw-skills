---
name: featherdaw-layered-lead
description: Write a lead in FeatherDAW that sounds full instead of thin, using four layers - a three-part bell melody (high falling notes, middle 16th arpeggio, low 16th pulse), a sampled quarter-note hook with delay, a pulsing counter melody and a soft pad. Use when a melody or lead is boring, cheap, too simple, needs more layers, or needs to be smarter, especially in jerk, plugg, pluggnb or rage beats.
---

# Layered lead

A lead stops sounding cheap when one bell part plays three registers at once and three more parts sit around it. Each part has its own register and rhythm, so they stack without clashing.

## The four layers

| Layer | Sound | Register | Rhythm | Mixer |
| --- | --- | --- | --- | --- |
| Bell melody | Prism `Instruments/Prism/Snow Globe Bell` (or `Tin Music Box`, Hex FM `Plugg FM Bell`) | B4 to B6 | three parts, below | EQ low cut 200 Hz, reverb decay 3000 ms, mix 0.35 |
| Hook | a lead one-shot sampler from the library | B4 to D6 | one note per beat | EQ low cut 150 Hz, delay sync 1/8D, feedback 0.3, mix 0.15, reverb decay 2000 ms, mix 0.2 |
| Counter | Prism `Instruments/Prism/Tremor Pulse Pad` | octave 4 | one held note per bar, 2 bars, every 4 bars | EQ low cut 350 Hz |
| Pad | Prism `Instruments/Prism/Lavender Air Pad` | octave 3 | one chord per bar | EQ low cut 200 Hz, fader about 0.85 |

The bell melody's three parts, all on the one bell channel, with every velocity the same (0.7):

- **High falling notes.** Three chord tones on beats 2, 3 and 4 of every other bar, each a dotted 8th (72 ticks). The next high bar starts one scale step lower.
- **Middle arpeggio.** In the bars between, 16ths climb four notes (chord tone, chord tone, scale step, chord tone), fall back, and climb again. Pattern B ends with a two-note pickup into the next phrase.
- **Low pulse.** Short 16ths (20 ticks) on one pedal note, with gaps for bounce, a dip a step below, a run a third above, and one hit on a chord tone near the end of the bar.

The hook descends tonic, leading note, fifth, third, then comes back up to the third and second. Pattern B ends on the fifth, so it lifts into the next section.

## Write the notes

`scripts/lead_layers.py` builds every layer from a key and one chord per bar, using the standard library only:

```sh
python3 scripts/lead_layers.py --key G --chords Cmaj7,D,Bm,Em
python3 scripts/lead_layers.py --key F#m --chords Dmaj7,E,C#m,F#m --only bell_a
```

It prints `bell_a`, `bell_b`, `lead_a`, `lead_b`, `counter` and `pad` as note lists for `write_notes`. Each 4-bar pattern is 1536 ticks long and the counter is 768. Chord qualities are major, `m`, `maj7`, `m7`, `7`, `dim`, `sus2`, `sus4`, `add9`, `m9` and `maj9`.

## Steps

1. Read `project_snapshot` for ids. Keep channels and samples the user picked in the app: if they swapped the lead sample, write the hook onto their sample.
2. Find a lead one-shot: `search_samples` with words such as `lead`, `synth` or `pluck`. Read its pitch with `sample_analysis` (`root_pitch.midi`) and set it as `root_key`. If the pitch is null, estimate it or use 60. Keep the hook within two octaves of the root, or the sample turns chipmunk.
3. Add the channels with `apply_batch`. Use `add_instrument_channel` with `preset` for the bell, counter and pad, and `add_sampler_channel` for the hook. Give each its own mixer insert and use `create_pattern` with `length_steps` 64 (bell A/B, lead A/B) and 32 (counter). Ids made in a batch can't be used later in that same batch, so create first and write notes in a second batch.
4. Run the script and write each list with `write_notes` and `mode: replace_lane`.
5. Add the insert effects from the table. Read parameter ids with `get_processor_params`: on `openstudio.eq` id 0 is low cut frequency and id 3 turns low cut on; on `openstudio.delay` id 1 is feedback, id 2 is mix and id 3 is sync, where 4 is 1/8D.
6. Place the clips. `featherdaw-song-arrangement` covers where they go.
7. Run `render_report` and set faders so that in a drop the bell sits at about -15 LUFS, the hook at about -14, the counter at about -20 and the pad at about -24. The 808 stays louder than all of them.

## Rules

- Change the notes and the sounds, not only the arrangement. Moving clips around doesn't make a melody new.
- Keep the melody behind the drums. If the hook measures as loud as the 808, pull it down about 5 dB.
- No chromatic notes. Stay in the key.
- Lower the bell register before you add reverb or effects. Clutter comes from parts fighting for the same octave.
