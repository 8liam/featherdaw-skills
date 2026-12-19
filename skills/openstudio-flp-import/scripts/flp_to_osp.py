#!/usr/bin/env python3
"""Turn an FL Studio project (.flp) into an openstudio project (.osp).

  python3 flp_to_osp.py inspect song.flp
  python3 flp_to_osp.py build song.flp --map map.json --out DIR --mcp PATH/openstudio-mcp

inspect prints the tempo, channels, patterns, clips and a starter sound map.
build needs a sound for every channel that plays notes, drives its own headless
openstudio-mcp, reads the saved file back and compares it with the FLP. It
never writes over an existing .osp. Standard library only.

map.json holds one entry per FL channel id:
  {"0": {"sample": "/abs/kick.wav", "root_key": 60, "insert_volume": 1.0},
   "3": {"processor": "openstudio.atlas", "preset": "Instruments/Atlas/Velvet Tine EP"},
   "7": {"skip": true}}
"""

import argparse
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile

PPQ, STEP = 96, 24                       # openstudio ticks
CHANNEL_KINDS = {0: "sampler", 2: "native", 3: "layer", 4: "instrument", 5: "automation"}
UNICODE_SINCE = (11, 5)                  # FL stores text as UTF-16 from 11.5
PATTERN_BASE = 20480                     # playlist item ids above this are patterns
LEGACY_ITEM = 24576                      # FL 9 and older: the playlist line is the pattern
LEGACY_TOP, MODERN_TOP = 999, 500
CLIP_SIZES = (32, 60)                    # 60 bytes from FL 21
VELOCITY_MAX, PAN_CENTER, FINE_CENTER = 128, 64, 120
LEVEL_MAX, LEVEL_PAN_CENTER = 12800, 6400
SLIDE_FLAG = 0x8
COMPARED = ("start", "length", "key", "velocity", "pan", "glide")


def events(path):
    with open(path, "rb") as f:
        d = f.read()
    if d[:4] != b"FLhd" or d[14:18] != b"FLdt":
        sys.exit(f"{path} is not an FLP file")
    ppq, p = struct.unpack_from("<H", d, 12)[0], 22
    yield None, ppq
    while p < len(d):
        e = d[p]
        p += 1
        if e < 64:
            v, p = d[p], p + 1
        elif e < 128:
            v, p = struct.unpack_from("<H", d, p)[0], p + 2
        elif e < 192:
            v, p = struct.unpack_from("<I", d, p)[0], p + 4
        else:
            n = shift = 0
            while True:
                b, p = d[p], p + 1
                n |= (b & 127) << shift
                shift += 7
                if b < 128:
                    break
            v, p = d[p:p + n], p + n
            if len(v) != n:
                sys.exit(f"{path} is cut short")
        yield e, v


def parse(path):
    song = {"bpm": None, "time_signature": [4, 4], "channels": {}, "patterns": {}, "clips": [], "warnings": []}
    unicode_text, ch, pat, arrangement, past_channels = False, None, None, None, False
    coarse = fine = 0
    warn = song["warnings"].append
    playlists = {}
    bent = 0

    def text(v):
        return v.decode("utf-16-le" if unicode_text else "cp1252", "replace").rstrip("\0")

    def pattern(i):
        return song["patterns"].setdefault(i, {"name": "", "length": 0, "lanes": {}})

    for e, v in events(path):
        if e is None:
            ppq = v
            ticks = lambda t: round(t * PPQ / ppq)
        elif e == 199:
            song["fl_version"] = v.decode("ascii", "replace").rstrip("\0")
            unicode_text = tuple(int(x) for x in song["fl_version"].split(".")[:2]) >= UNICODE_SINCE
        elif e == 156:
            song["bpm"] = v / 1000
        elif e == 66:
            coarse = v
        elif e == 93:
            fine = v
        elif e == 17:
            song["time_signature"][0] = v
        elif e == 18:
            song["time_signature"][1] = v
        elif e == 64:
            ch = song["channels"].setdefault(v, {"name": "", "kind": "sampler", "plugin": "", "sample": "",
                                                 "insert": 0, "volume": 10000 / LEVEL_MAX, "pan": 0.0, "enabled": True})
            channel_id = v
        elif e in (99, 147):
            if e == 99:
                arrangement = v
            past_channels = True             # mixer slots reuse channel events from here on
        elif e == 65:
            pat = v
            pattern(v)
        elif e == 193:
            pattern(pat)["name"] = text(v)
        elif e == 164:
            pattern(pat)["length"] = ticks(v)
        elif e == 91:                          # old step sequencer: pattern in the high byte
            lane = pattern(v >> 8)["lanes"].setdefault(channel_id, [])
            lane.append(make_note((v & 255) * STEP, STEP, 60, 100, 64, 0))
        elif e == 224:
            for i in range(0, len(v) - len(v) % 24, 24):
                start, flags, rack, length, key, _, fp, _, _, _, pan, vel, _, _ = struct.unpack_from("<IHHIHHBBBBBBBB", v, i)
                bent += fp != FINE_CENTER
                # A step sequencer hit has length 0
                pattern(pat)["lanes"].setdefault(rack, []).append(
                    make_note(ticks(start), max(1, ticks(length)) if length else STEP, key, vel, pan, flags))
        elif e == 233:
            playlists.setdefault(arrangement, b"")
            playlists[arrangement] += v
        elif ch is not None and not past_channels:
            if e == 0:
                ch["enabled"] = bool(v)
            elif e == 21:
                ch["kind"] = CHANNEL_KINDS.get(v, f"type {v}")
            elif e == 22:
                ch["insert"] = v
            elif e == 196:
                ch["sample"] = text(v)
            elif e == 201:
                ch["plugin"] = text(v)
            elif e == 203 or (e == 192 and not ch["name"]):
                ch["name"] = text(v)
            elif e == 219 and len(v) >= 8:
                pan, volume = struct.unpack_from("<iI", v)
                ch["volume"], ch["pan"] = volume / LEVEL_MAX, (pan - LEVEL_PAN_CENTER) / LEVEL_PAN_CENTER
    if song["bpm"] is None:
        song["bpm"] = coarse + fine / 1000
    if len(playlists) > 1:
        warn(f"{len(playlists)} arrangements; only the first one with clips is used")
    raw = next((v for v in playlists.values() if v), b"")
    read_clips(song, raw, ticks, warn)
    if bent:
        warn(f"{bent} notes have a fine pitch, which is dropped")

    num, den = song["time_signature"]
    bar = PPQ * 4 * num // den
    song["ticks_per_bar"] = bar
    for i in list(song["patterns"]):
        p = song["patterns"][i]
        for lane in p["lanes"].values():
            lane.sort(key=lambda n: (n["start"], n["key"]))
        if not p["lanes"]:
            del song["patterns"][i]
            if p["name"]:
                warn(f"pattern {i} ({p['name']}) has no notes; skipped")
            continue
        p["name"] = p["name"] or f"Pattern {i}"
        if not p["length"]:
            legacy = [c["length"] for c in song["clips"] if c["pattern"] == i and c["legacy"]]
            end = max(n["start"] + n["length"] for lane in p["lanes"].values() for n in lane)
            p["length"] = max(legacy) if legacy else -(-end // bar) * bar
    song["clips"] = [c for c in song["clips"] if c["pattern"] in song["patterns"]]
    return song


def make_note(start, length, key, vel, pan, flags):
    return {"start": start, "length": length, "key": key, "velocity": min(1.0, vel / VELOCITY_MAX),
            "pan": max(-1.0, min(1.0, (pan - PAN_CENTER) / PAN_CENTER)),
            "glide": "slide" if flags & SLIDE_FLAG else "off"}


def read_clips(song, raw, ticks, warn):
    fits = [s for s in CLIP_SIZES if len(raw) % s == 0
            and all(struct.unpack_from("<H", raw, i + 4)[0] in (0, PATTERN_BASE) and raw[i + 16:i + 18] == b"\x78\0"
                    for i in range(0, len(raw), s))]
    if not fits:
        sys.exit("unknown playlist format; nothing was converted")
    channel_clips = 0
    for i in range(0, len(raw), fits[0]):
        start, base, item, length, row = struct.unpack_from("<IHHIH", raw, i)
        offset = struct.unpack_from("<i", raw, i + 24)[0]
        legacy = base == 0 and item == LEGACY_ITEM
        if not legacy and item <= PATTERN_BASE:
            channel_clips += 1
            continue
        song["clips"].append({
            "pattern": LEGACY_TOP - row if legacy else item - PATTERN_BASE,
            "row": LEGACY_TOP - row if legacy else MODERN_TOP - row,
            "start": ticks(start), "length": ticks(length), "legacy": legacy,
            "offset": 0 if legacy or offset < 0 else ticks(offset)})
    if channel_clips:
        warn(f"{channel_clips} audio or automation clips are not converted")
    if any(not c["legacy"] and c["row"] < 1 for c in song["clips"]):
        warn("playlist rows don't fit the 500-track layout; rows are renumbered in order")


def used_channels(song):
    return sorted({c for p in song["patterns"].values() for c in p["lanes"]})


def find_sample(stored, folders):
    """The FLP's own sample, if a file with that name exists under one of the folders."""
    name = stored.replace("\\", "/").rsplit("/", 1)[-1].lower()
    for folder in folders if name else []:
        for root, _, files in os.walk(folder):
            for f in files:
                if f.lower() == name:
                    return os.path.join(root, f)
    return None


def inspect(song, samples):
    used = used_channels(song)
    starter = {}
    for c in used:
        info = song["channels"].get(c, {})
        hit = find_sample(info.get("sample", ""), samples)
        starter[str(c)] = {"sample": hit} if hit else {"TODO": info.get("sample") or info.get("plugin") or info.get("name")}
    return {
        "fl_version": song.get("fl_version"), "bpm": song["bpm"], "time_signature": song["time_signature"],
        "channels": {c: dict(song["channels"].get(c, {}),
                             keys=sorted({n["key"] for p in song["patterns"].values() for n in p["lanes"].get(c, [])}))
                     for c in used},
        "patterns": {i: {"name": p["name"], "bars": p["length"] / song["ticks_per_bar"],
                         "notes": {c: len(l) for c, l in p["lanes"].items()}} for i, p in song["patterns"].items()},
        "clips": len(song["clips"]),
        "bars": max((c["start"] + c["length"] for c in song["clips"]), default=0) / song["ticks_per_bar"],
        "warnings": song["warnings"], "map": starter}


class Mcp:
    def __init__(self, binary, env):
        self.p = subprocess.Popen([binary], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1, env=env)
        self.n = 0
        self.rpc("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                                "clientInfo": {"name": "flp-to-osp", "version": "1"}})
        self.send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def send(self, message):
        self.p.stdin.write(json.dumps(message) + "\n")
        self.p.stdin.flush()

    def rpc(self, method, params):
        self.n += 1
        self.send({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params})
        while True:
            line = self.p.stdout.readline()
            if not line:
                sys.exit("openstudio-mcp stopped")
            reply = json.loads(line)
            if reply.get("id") == self.n:
                if "error" in reply:
                    sys.exit(f"{method}: {reply['error']}")
                return reply["result"]

    def __call__(self, tool, **args):
        r = self.rpc("tools/call", {"name": tool, "arguments": args})
        text = "".join(c.get("text", "") for c in r.get("content", []))
        if r.get("isError"):
            sys.exit(f"{tool}: {text[:1500]}")
        return r.get("structuredContent") or json.loads(text)

    def close(self):
        self.p.stdin.close()
        self.p.wait(timeout=30)


def check_map(song, sounds):
    bad = []
    for c in used_channels(song):
        s = sounds.get(str(c), {})
        if s.get("skip"):
            continue
        if "sample" in s:
            if not os.path.isfile(s["sample"]):
                bad.append(f"{c}: no file {s['sample']}")
        elif not s.get("processor"):
            bad.append(f"{c}: needs sample, or processor and preset ({song['channels'].get(c, {}).get('name')})")
    if bad:
        sys.exit("the sound map is not complete:\n  " + "\n  ".join(bad))


def build(song, sounds, args):
    check_map(song, sounds)
    out = os.path.abspath(args.out)
    name = args.name or os.path.splitext(os.path.basename(args.flp))[0]
    osp, wav = os.path.join(out, name + ".osp"), os.path.join(out, name + ".wav")
    if os.path.exists(osp):
        sys.exit(f"{osp} exists and may hold edits; pass another --name or --out")
    if not song["clips"]:
        song["warnings"].append("no pattern clips; patterns are in the project but the playlist is empty")
    folder = os.path.join(out, "samples")
    os.makedirs(folder, exist_ok=True)
    # A short private config dir keeps the app's settings and any open project out of reach
    with tempfile.TemporaryDirectory(prefix="flp", dir="/tmp" if os.path.isdir("/tmp") else None) as cfg:
        with open(os.path.join(cfg, "library.json"), "w") as f:
            json.dump({"version": 1, "folders": [{"id": 1, "path": folder, "display_name": name}]}, f)
        env = dict(os.environ, OPENSTUDIO_CONFIG_DIR=cfg, OPENSTUDIO_CACHE_DIR=os.path.join(cfg, "cache"))
        env.setdefault("OPENSTUDIO_MCP_LOG", "error")
        call = Mcp(args.mcp, env)
        write(call, song, sounds, folder, name)
        call("save_project", path=osp)
        call("open_project", path=osp)
        verify(call, song)
        report = {"osp": osp, "verified": True, "warnings": song["warnings"]}
        if song["clips"]:
            report.update(wav=wav, measured=call("render_wav", path=wav, bit_depth="pcm24")["measured"])
        call.close()
    return report


def write(call, song, sounds, folder, name):
    call("new_project", name=name)
    snap = call("project_snapshot")
    for c in snap["channels"]:
        call("delete_channel", channel=c["id"])
    for p in snap["patterns"]:
        call("delete_pattern", pattern=p["id"])
    call("set_tempo", bpm=song["bpm"])
    num, den = song["time_signature"]
    call("set_time_signature", numerator=num, denominator=den)

    played = [c for c in used_channels(song) if not sounds[str(c)].get("skip")]
    taken = {song["channels"][c]["insert"] for c in played if c in song["channels"]}
    free = iter(i for i in range(1, 33) if i not in taken)
    song["ids"], copied = {}, {}
    for c in played:
        sound, info = sounds[str(c)], song["channels"].get(c, {})
        label = info.get("name") or f"Channel {c}"
        insert = info.get("insert") or next(free, 0)     # FL leaves unrouted channels on the master
        if insert > 32:
            song["warnings"].append(f"{label}: insert {insert} is past openstudio's 32; routed to the master")
            insert = 0
        if "sample" in sound:
            src = os.path.abspath(sound["sample"])
            if src not in copied:
                base, ext = os.path.splitext(os.path.basename(src))
                dst, k = os.path.join(folder, base + ext), 2
                while dst in copied.values():
                    dst, k = os.path.join(folder, f"{base} ({k}){ext}"), k + 1
                if not (os.path.exists(dst) and os.path.samefile(src, dst)):
                    shutil.copyfile(src, dst)
                copied[src] = dst
            made = call("add_sampler_channel", sample=copied[src], name=label, mixer_track=insert,
                        root_key=sound.get("root_key", 60))
        else:
            extra = {"preset": sound["preset"]} if sound.get("preset") else {}
            made = call("add_instrument_channel", processor=sound["processor"], name=label, mixer_track=insert, **extra)
        cid = song["ids"][c] = made["channel"]
        call("set_channel", channel=cid, setting={"setting": "volume", "value": info.get("volume", 0.78)})
        call("set_channel", channel=cid, setting={"setting": "pan", "value": info.get("pan", 0.0)})
        if not info.get("enabled", True):
            call("set_channel", channel=cid, setting={"setting": "muted", "value": True})
        if insert:
            call("set_mixer_track", track=insert, setting={"setting": "name", "value": label})
            call("set_mixer_track", track=insert,
                 setting={"setting": "volume", "value": sound.get("insert_volume", 1.0)})

    song["pattern_ids"] = {}
    for i, p in song["patterns"].items():
        pid = song["pattern_ids"][i] = call("create_pattern", name=p["name"],
                                            length_steps=-(-p["length"] // STEP))["pattern"]
        for c, notes in p["lanes"].items():
            if c in song["ids"]:
                call("write_notes", pattern=pid, channel=song["ids"][c], notes=notes, mode="replace_lane")
    if not song["clips"]:
        return
    rows = {r: k for k, r in enumerate(sorted({c["row"] for c in song["clips"]}))}
    tracks = [t["id"] for t in snap["tracks"]]
    while len(tracks) < len(rows):
        call("add_playlist_track")
        tracks = [t["id"] for t in call("project_snapshot")["tracks"]]
    for c in song["clips"]:
        c["track"] = tracks[rows[c["row"]]]
    call("place_pattern_clips", clips=[{"track": c["track"], "pattern": song["pattern_ids"][c["pattern"]],
                                        "start": c["start"], "length": c["length"]} for c in song["clips"]])
    offsets = {(c["track"], c["start"]): c for c in song["clips"] if c["offset"]}
    for placed in call("project_snapshot")["clips"] if offsets else []:
        c = offsets.get((placed["track"], placed["start"]))
        if c:
            call("set_clip_source", clip=placed["id"],
                 source={"type": "pattern", "pattern": song["pattern_ids"][c["pattern"]], "offset": c["offset"]})


def verify(call, song):
    """Compare every note and clip in the saved file with the FLP."""
    def key(n):
        return tuple(round(n[f], 4) if isinstance(n[f], float) else n[f] for f in COMPARED)
    for i, p in song["patterns"].items():
        want = {song["ids"][c]: sorted(map(key, l)) for c, l in p["lanes"].items() if c in song["ids"]}
        lanes = call("get_pattern", pattern=song["pattern_ids"][i])["lanes"]
        got = {l["channel"]: sorted(map(key, l["notes"])) for l in lanes if l["notes"]}
        if got != want:
            sys.exit(f"pattern {i} ({p['name']}) does not match the FLP after saving")
    want = sorted((c["track"], c["start"], c["length"], song["pattern_ids"][c["pattern"]], c["offset"]) for c in song["clips"])
    got = sorted((c["track"], c["start"], c["length"], c["source"]["pattern"], c["source"]["offset"])
                 for c in call("project_snapshot")["clips"])
    if got != want:
        sys.exit("playlist clips do not match the FLP after saving")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("inspect")
    i.add_argument("flp")
    i.add_argument("--samples", action="append", default=[], help="folder to search for the FLP's own samples")
    b = sub.add_parser("build")
    b.add_argument("flp")
    b.add_argument("--map", required=True)
    b.add_argument("--out", required=True)
    b.add_argument("--name", help="file name without extension; defaults to the FLP's")
    b.add_argument("--mcp", default=shutil.which("openstudio-mcp"), help="openstudio-mcp binary")
    args = ap.parse_args()
    song = parse(args.flp)
    if args.cmd == "inspect":
        print(json.dumps(inspect(song, args.samples), indent=1))
        return
    if not args.mcp:
        sys.exit("openstudio-mcp is not on PATH; pass --mcp")
    with open(args.map) as f:
        sounds = json.load(f)
    print(json.dumps(build(song, sounds, args), indent=1))


if __name__ == "__main__":
    main()
