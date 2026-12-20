#!/usr/bin/env python3
"""Write the notes of a four-layer lead for FeatherDAW's write_notes tool.

Give a key and one chord per bar (an even number of bars, usually 4). The
script prints JSON with one note list per pattern:

  bell_a, bell_b  three-part bell melody (high falling notes, middle
                  arpeggio, low 16th pulse). bell_b ends with a pickup.
  lead_a, lead_b  quarter-note hook for a sampled lead. lead_b rises at the end.
  counter         two held notes, one bar each, for a pulsing synth.
  pad             one chord per bar, octave 3.

Times are ticks (96 per quarter, 24 per step, 384 per bar).

  python3 lead_layers.py --key G --chords Cmaj7,D,Bm,Em
"""

import argparse
import json
import re
import sys

NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
QUALITY = {
    "": [0, 4, 7], "maj": [0, 4, 7], "m": [0, 3, 7], "min": [0, 3, 7],
    "maj7": [0, 4, 7, 11], "m7": [0, 3, 7, 10], "7": [0, 4, 7, 10],
    "dim": [0, 3, 6], "sus2": [0, 2, 7], "sus4": [0, 5, 7], "add9": [0, 2, 4, 7],
    "m9": [0, 3, 7, 10, 2], "maj9": [0, 4, 7, 11, 2],
}
MAJOR = [0, 2, 4, 5, 7, 9, 11]
MINOR = [0, 2, 3, 5, 7, 8, 10]

BAR, STEP, BEAT = 384, 24, 96
# Low pulse steps: the even bar of each phrase, then the odd bar. "p" is the
# pedal, "d" the dip a step below, "r" the run a third above, "h" the hit.
PULSE = [
    [(0, "p"), (1, "p"), (3, "p"), (4, "d"), (6, "p"), (8, "p"), (9, "p"),
     (11, "r"), (12, "r"), (14, "h"), (15, "p")],
    [(0, "p"), (2, "p"), (3, "p"), (5, "p"), (6, "r"), (7, "r"), (8, "p"),
     (10, "d"), (11, "p"), (13, "h"), (14, "p")],
]
# Middle arpeggio steps as indexes into its four climbing notes.
MID = [(0, 0), (1, 1), (2, 2), (3, 3), (5, 2), (6, 1), (8, 0), (9, 1),
       (10, 2), (11, 3), (13, 2), (14, 1)]


def pitch_class(name):
    pc = NOTE[name[0].upper()]
    for accidental in name[1:]:
        pc += 1 if accidental == "#" else -1
    return pc % 12


def parse_key(text):
    m = re.fullmatch(r"([A-Ga-g][#b]?)(m|min|minor)?", text.strip())
    if not m:
        sys.exit(f"bad key: {text}")
    tonic = pitch_class(m.group(1))
    return [(tonic + i) % 12 for i in (MINOR if m.group(2) else MAJOR)]


def parse_chord(text):
    m = re.fullmatch(r"([A-G][#b]?)(.*)", text.strip())
    if not m or m.group(2) not in QUALITY:
        sys.exit(f"bad chord: {text} (qualities: {', '.join(q or 'major' for q in QUALITY)})")
    root = pitch_class(m.group(1))
    return root, {(root + i) % 12 for i in QUALITY[m.group(2)]}


def keys_in(pcs, lo, hi):
    return [k for k in range(lo, hi + 1) if k % 12 in pcs]


def note(start, key, length=20, velocity=0.7):
    return {"start": start, "length": length, "key": key, "velocity": velocity}


def scale_step(key, scale, steps):
    """The scale note `steps` scale degrees away from `key` (which must be in the scale)."""
    ladder = keys_in(set(scale), 0, 127)
    return ladder[ladder.index(key) + steps]


def build(scale, chords):
    tonic = scale[0]
    # Pedal: the octave-4 scale note found in the most chords; ties go to the
    # tonic, then the fifth, then the third.
    prefer = [tonic, scale[4], scale[2]]
    pedal_pc = max(scale, key=lambda pc: (sum(pc in tones for _, tones in chords),
                                          -prefer.index(pc) if pc in prefer else -9))
    pedal = keys_in({pedal_pc}, 67, 78)[0]
    dip, run = scale_step(pedal, scale, -1), scale_step(pedal, scale, 2)

    def bell(bars_variant):
        out, prev_top = [], None
        for bar, (_, tones) in enumerate(chords):
            o = bar * BAR
            hit = next(k for k in range(run + 1, run + 8) if k % 12 in tones)
            roles = {"p": pedal, "d": dip, "r": run, "h": hit}
            out += [note(o + s * STEP, roles[r]) for s, r in PULSE[bar % 2]]
            if bar % 2 == 0:
                # The first high bar of every 4 falls from the highest chord
                # tone up to B6; the next one starts a scale step lower.
                if bar % 4 == 0 or prev_top % 12 not in scale:
                    falling = sorted(keys_in(tones, 86, 95), reverse=True)[:3]
                else:
                    top = scale_step(prev_top, scale, -1)
                    falling = [top] + sorted(keys_in(tones, 80, top - 1), reverse=True)[:2]
                prev_top = falling[0]
                for t, k in zip((BEAT, 2 * BEAT, 3 * BEAT), falling):
                    out.append(note(o + t, k, 72))
            else:
                a = keys_in(tones, 81, 96)[0]
                b = next(k for k in keys_in(tones, a + 1, 108))
                c = scale_step(b, scale, 1) if b % 12 in scale else b + 2
                d = next(k for k in keys_in(tones, c + 1, 108))
                arp = [a, b, c, d]
                last = bar == len(chords) - 1 and bars_variant == "b"
                steps = MID[:-2] if last else MID
                out += [note(o + s * STEP, arp[i]) for s, i in steps]
                if last:
                    first_top = sorted(keys_in(chords[0][1], 86, 95), reverse=True)[0]
                    pick = scale_step(first_top, scale, -1) if first_top % 12 in scale else first_top - 2
                    out += [note(o + 14 * STEP, pick), note(o + 15 * STEP, first_top)]
        return out

    t5 = keys_in({tonic}, 74, 85)[0]
    hook = {
        "even": [t5, scale_step(t5, scale, -1), scale_step(t5, scale, -3), scale_step(t5, scale, -5)],
        "odd": [t5, scale_step(t5, scale, -1), scale_step(t5, scale, 2), scale_step(t5, scale, 1)],
        "end": [t5, scale_step(t5, scale, -1), scale_step(t5, scale, 2), scale_step(t5, scale, 4)],
    }

    def lead(variant):
        out = []
        for bar in range(len(chords)):
            shape = "even" if bar % 2 == 0 else "odd"
            if variant == "b" and bar == len(chords) - 1:
                shape = "end"
            out += [note(bar * BAR + i * BEAT, k, 90, 0.8) for i, k in enumerate(hook[shape])]
        return out

    first = next(k for k in (64, 63, 65, 62, 66, 67, 61, 68, 60) if k % 12 in chords[0][1])
    second = max(k for k in keys_in(chords[1][1], first - 5, first) if k < first) \
        if keys_in(chords[1][1], first - 5, first - 1) else first
    counter = [note(0, first, 372), note(BAR, second, 372)]

    pad = []
    for bar, (root, tones) in enumerate(chords):
        bass = keys_in({root}, 47, 58)[0]
        voicing = [bass] + [k for k in keys_in(tones, bass + 1, bass + 11)]
        pad += [note(bar * BAR, k, BAR, 0.5) for k in voicing]

    return {
        "bell_a": bell("a"), "bell_b": bell("b"),
        "lead_a": lead("a"), "lead_b": lead("b"),
        "counter": counter, "pad": pad,
        "meta": {"pedal": pedal, "pattern_ticks": len(chords) * BAR,
                 "counter_ticks": 2 * BAR},
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--key", required=True, help="tonic, with m for minor: G, Em, F#m")
    ap.add_argument("--chords", required=True, help="one chord per bar, comma separated: Cmaj7,D,Bm,Em")
    ap.add_argument("--only", help="print one note list (bell_a, lead_b, ...) instead of all")
    args = ap.parse_args()
    chords = [parse_chord(c) for c in args.chords.split(",")]
    if len(chords) % 2:
        sys.exit("give an even number of bars (one chord per bar)")
    out = build(parse_key(args.key), chords)
    print(json.dumps(out[args.only] if args.only else out, separators=(",", ":")))


if __name__ == "__main__":
    main()
