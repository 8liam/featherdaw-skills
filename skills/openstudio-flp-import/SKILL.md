---
name: openstudio-flp-import
description: Convert an FL Studio project (.flp) into an openstudio project (.osp) - tempo, time signature, notes, step sequencer hits, playlist clips, channel levels - with a sound picked for every FL channel and the result checked against the FLP. Use when the user shares an .flp, or a .rar or .zip holding one, and wants to open, remake, recreate, port or import it in openstudio.
---

# Import an FLP

`scripts/flp_to_osp.py` reads the FLP and writes the `.osp`. Never retype notes from the file by hand. Your job is to pick the sounds and report what didn't carry over.

## What carries over

| From the FLP | In openstudio |
| --- | --- |
| Tempo, time signature | Same |
| Piano roll notes | Same start, length, key, velocity, pan and slide |
| Step sequencer hits | One-step notes on key 60 |
| Pattern clips | Same position, length and start offset |
| Channel name, volume, pan, off state | Same knob positions |
| Mixer insert | Same insert number. A channel on FL's master gets its own free insert |
| Samples | Only when you have the files |
| Plugins, effects, automation, audio clips, fine pitch | Not converted |

An FLP stores sample paths, not audio. FL's own sounds and plugins need a stand-in.

## Steps

1. Unpack an archive into a new empty folder (`bsdtar -xf` reads RAR and ZIP). Keep any audio files that come with the FLP.
2. Inspect it. Pass `--samples` for each folder that may hold the original sounds:

   ```sh
   python3 scripts/flp_to_osp.py inspect song.flp --samples unpacked/
   ```

   Read the channels, the `keys` each one plays, the bar count and the `warnings`.
3. Save the printed `map` as `map.json` and replace every `TODO` (see below).
4. Build it. Use a folder the user keeps, such as `~/Music/<song>`, because the `.osp` points at the `samples` folder beside it:

   ```sh
   python3 scripts/flp_to_osp.py build song.flp --map map.json --out ~/Music/song --name song --mcp /path/to/openstudio-mcp
   ```

   `"verified": true` means every converted note and clip in the saved file matches the FLP. A mismatch stops the script with an error.
5. Open the project and run `render_report`. Balance by the numbers with `insert_volume` in the map, then build again under a new `--name`.
6. Tell the user which sounds are stand-ins, repeat the warnings, and say the balance was measured, not heard.

## The sound map

One entry per FL channel id:

```json
{
  "0": {"sample": "/abs/path/Kick - Hard.wav", "insert_volume": 1.1},
  "3": {"processor": "openstudio.atlas", "preset": "Instruments/Atlas/Velvet Tine EP", "insert_volume": 1.8},
  "5": {"skip": true}
}
```

- Use the original sample when `inspect` finds it.
- Otherwise match by name and role. For drums, try the one-shots in openstudio's Packs or `search_samples`. For a plugin, `list_presets` with a role and genre gives the `processor` and preset `id`. An FL Keys Rhodes maps well to `Velvet Tine EP`.
- `root_key` (default 60) is the key that plays a sample at its own pitch. Set it for tuned samples.
- `insert_volume` is linear gain from 0 to 2. Keep the peak under -1 dBFS.
- Use `skip` for layer and automation channels. A layer's children don't get its notes, so write those with `write_notes` afterwards.

## Rules

- `build` runs its own headless server with a private config, so the running app and its open project are never touched.
- `build` won't replace an existing `.osp`. Once the user has edited the project, change it with the MCP tools. Don't rebuild it.
- `openstudio-mcp` must be no newer than the app, or the app may not open the file. Build it from the app's release tag with `cargo build --release -p studio-mcp`.
- Tested on files from FL 9.0 and 20.8, and on a 20.8 file rewritten with FL 21's longer clip records. No real FL 21 or later file has been tested, so check the bar count and pattern names against the user's memory of the song.
