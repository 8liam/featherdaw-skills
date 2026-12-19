#!/usr/bin/env python3
"""Write the notes of a jerk drum kit and 808 for openstudio's write_notes tool.

Prints JSON with one note list per lane. Times are ticks (96 per quarter,
24 per step, 384 per bar). Drum lanes play the sampler's root key (60).

  drums (1 bar)    snare, clap, open_hat, chant, offbeat
  scratch (2 bars) one scratch near the end of bar 2
  bass_808         dotted-8th bounce with a pickup, one chord root per bar

  python3 jerk_drums.py --chords C,D,Bm,Em
  python3 jerk_drums.py --chords G,G,A,A --pickup step
"""

import argparse
import json
import re
import sys

NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

# Snare on steps 1, 4, 7, 10, 11, 14 and 16 (counting from 1): the 3-3-3
# figure, with the two softer hits as the bounce.
SNARE = [(0, 0.85), (3, 0.85), (6, 0.85), (9, 0.85), (10, 0.7), (13, 0.85), (15, 0.7)]


def note(start, length, key=60, velocity=0.8):
    return {"start": start, "length": length, "key": key, "velocity": velocity}


def root_of(chord):
    m = re.match(r"([A-G])([#b]?)", chord.strip())
    if not m:
        sys.exit(f"bad chord: {chord}")
    pc = NOTE[m.group(1)] + {"#": 1, "b": -1, "": 0}[m.group(2)]
    return next(k for k in range(23, 35) if k % 12 == pc % 12)


def build(chords, pickup):
    roots = [root_of(c) for c in chords]
    drums = {
        "snare": [note(s * 24, 24, velocity=v) for s, v in SNARE],
        "clap": [note(t, 24) for t in range(0, 384, 48)],
        "open_hat": [note(t, 96, velocity=0.7) for t in range(0, 384, 96)],
        "chant": [note(72, 72, velocity=0.7), note(168, 72, velocity=0.7),
                  note(264, 72, velocity=0.7), note(336, 48, velocity=0.6)],
        "offbeat": [note(48, 48, velocity=0.75), note(240, 48, velocity=0.75)],
    }
    bass = []
    for bar, root in enumerate(roots):
        o = bar * 384
        bass += [note(o + t, 72, root, 0.85) for t in (0, 72, 144, 216)]
        if pickup == "next":
            nxt = roots[(bar + 1) % len(roots)]
        else:
            nxt = root + 2
        bass.append(note(o + 288, 96, nxt, 0.85))
    return {
        "drums": drums,
        "scratch": [note(672, 48, velocity=0.75)],
        "bass_808": bass,
        "meta": {"drums_ticks": 384, "scratch_ticks": 768, "bass_ticks": 384 * len(roots),
                 "roots": roots},
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--chords", required=True, help="one chord per bar, comma separated; only the roots are used")
    ap.add_argument("--pickup", choices=["next", "step"], default="next",
                    help="last 808 hit of each bar: the next bar's root (default) or a whole step up")
    args = ap.parse_args()
    print(json.dumps(build(args.chords.split(","), args.pickup), separators=(",", ":")))


if __name__ == "__main__":
    main()
