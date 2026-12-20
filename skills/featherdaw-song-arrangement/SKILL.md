---
name: featherdaw-song-arrangement
description: Arrange patterns into a full song in FeatherDAW's playlist - a 32-bar form with an 8-bar intro, one-bar breaks before each drop, alternating A/B patterns with pickup endings, parts held back until the drop, time markers and a per-section loudness check. Use when asked to arrange a song, lay out a beat, add an intro, breaks or drops, or turn a loop into a song.
---

# Song arrangement

Contrast comes from holding parts back, not from adding new ones. The 808 and the clap roll wait for the first drop, and one empty bar before each drop makes it hit.

## The form (32 bars, 4/4, 384 ticks a bar)

| Bars | Ticks | Section | Plays |
| --- | --- | --- | --- |
| 1 to 7 | 0 to 2688 | Intro | bell, hook, counter, pad, intro drums (snare, open hat, chants, no clap), Vox FX |
| 8 | 2688 to 3072 | Break | bell, counter, pad. No drums, no hook, no 808. |
| 9 to 23 | 3072 to 8832 | Drop | everything, with the 808 and the full drums (clap roll on) |
| 24 | 8832 to 9216 | Break 2 | bell, pad, Vox FX. No drums, no hook, no 808. |
| 25 to 32 | 9216 to 12288 | Drop 2 | everything |

At 100 BPM this runs 76.8 s.

Put the markers in with `add_time_marker`: Intro 0, Break 2688, Drop 3072, Break 2 8832, Drop 2 9216.

## Placing clips

- One playlist track per part, so the stems and mutes stay simple.
- Melodic parts use 4-bar patterns (1536 ticks) that alternate A, B, A, B. B ends with a pickup into the next phrase.
- Drums use a 1-bar pattern placed every 384 ticks. Skip the break bars.
- The counter melody is a 2-bar pattern placed every 4 bars (0, 1536, 3072 ...).
- To end a part at a break, place its clip with a shorter `length`, for example 1152 for a 4-bar pattern that stops before the break bar. To change an existing clip, delete it and place it again; `apply_batch` takes `delete_clips` and `place_pattern_clips` in one undo step.
- Bars 8 and 24 drop the hook and the drums, but keep the bell so the song never goes silent.

```json
{"op": "place_pattern_clips", "clips": [
  {"track": 6, "pattern": 40, "start": 0},
  {"track": 6, "pattern": 41, "start": 1536, "length": 1152},
  {"track": 6, "pattern": 40, "start": 3072}
]}
```

## Check it without ears

You can't hear the render, so measure it. `render_report` gives loudness per marker section. It can take more than 2 minutes, so let it finish.

- A drop should sit about 5 dB louder than a break (in the reference song, drops measured about -6.7 LUFS and breaks about -12).
- A track that shows `playing: false` in a section where it should play means a clip is missing.
- An unexpectedly silent stem usually means a muted playlist track. Look at `project_snapshot` for `muted: true`, and ask before you unmute something the user muted.

## Rules

- Read `project_snapshot` before you move anything. The user may have changed clips, samples or mutes in the app. Keep their changes.
- When `new_project` or `open_project` fails because of unsaved changes, `save_project` first. Never discard the user's work.
- Automation clips don't grow when you move their points later. Delete and recreate the automation instead.
- `save_project` after every arrangement pass.
