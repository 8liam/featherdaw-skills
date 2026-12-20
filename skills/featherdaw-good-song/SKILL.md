---
name: featherdaw-good-song
description: Make a finished, good-sounding beat in FeatherDAW from scratch or from a reference track - pick key, tempo and chords, then build jerk drums and 808, a four-layer lead, a 32-bar arrangement and a mix and master, ending with a WAV and stems. Use when asked to make a beat or song, "make it a good song", recreate the feel of a reference in another style, or iterate on a beat the user keeps giving short feedback on.
---

# Good song

This is the order that turned a loop into a song the user called good. Each step has its own skill; run them in this order.

## The recipe card

| | Reference song |
| --- | --- |
| Tempo | 100 BPM, felt as 200 |
| Key | G major (E minor) |
| Chords | Cmaj7, D, Bm, Em, one per bar |
| Drums | jerk grid: 3-3-3 snare, clap roll, quarter open hat, chants |
| 808 | root bounce, dotted 8ths plus a pickup |
| Lead | bell in three parts, sampled hook, pulsing counter, pad |
| Form | 32 bars: intro 7, break 1, drop 15, break 1, drop 8 |
| Master | about -8 LUFS, -1 dBFS peak |

## Steps

1. **Connect.** Run `connection_status`. In live mode the app must speak the same protocol as the MCP server; if it doesn't, ask the user to update or reopen the app. Save the user's open project before you start a new one, and never discard it.
2. **Pick the harmony.** Choose a key and 4 chords, one per bar, all diatonic. `scale_info` and `chord_progression` help. With a reference track, take its tempo and key (`analyze_reference`, or librosa on its stems) and borrow only the feel: write original notes, don't copy the melody.
3. **Drums and 808.** Follow `featherdaw-jerk-beat`, or the drum skill for the asked-for genre.
4. **Lead.** Follow `featherdaw-layered-lead` with the same key and chords.
5. **Arrange.** Follow `featherdaw-song-arrangement`.
6. **Mix, master and render.** Follow `featherdaw-mix-master`, ending with `render_wav` and `render_stems` as version N.
7. **Report back briefly.** Give the file paths, what changed, the measured LUFS and peak, and anything you estimated rather than measured.

## Taking feedback

Users give short notes ("melody boring", "drums suck", "10x better"). Read them like this:

| They say | Do |
| --- | --- |
| melody boring, cheap, simple | new notes and new sounds, more layers in separate registers; moving clips isn't enough |
| melody too fast or too much | fewer notes per bar, a lower register, and the hook on quarter notes |
| melody too loud or "duck it" | pull it 3 to 5 dB under the drums |
| drums not jerk enough | restore the exact jerk grid at 100 BPM |
| hats or 808 weak | raise transient attack and fader, keep the 808 the loudest part |
| "what happened to X, I liked it" | diff the project files (they're JSON) against the liked version and restore exactly what changed: tempo, notes, faders, rhythms |

## Rules

- Keep what the user changed in the app (samples, clips, mutes). Read `project_snapshot` before every pass.
- Save each render under a new version, so a liked version is never lost.
- You can't hear the audio. Say so, and back every claim with a number from `render_report` or `render_wav`.
