#!/usr/bin/env python3
"""Turns the raw screen recording from record_demo.py into the published demonstration.
Waits longer than KEEP seconds are played faster, and every sped-up stretch carries a label with the real time it took, so no generation time is hidden.
The live clock in the stage panel stays visible in the footage. Nothing is cut out, only played faster.
Usage: make_demo_video.py RAW.webm WAITS.json OUT.mp4 [SPEED]"""
import json, subprocess, sys

raw, waits_p, out = sys.argv[1:4]
SPEED = float(sys.argv[4]) if len(sys.argv) > 4 else 8.0
KEEP = 6.0     # seconds of every wait played in real time before it speeds up
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf"
dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", raw]).decode())
waits = [w for w in json.load(open(waits_p)) if w["real_seconds"] > KEEP + 4]
segs, t = [], 0.0   # (start, end, speed, label)
for w in sorted(waits, key=lambda x: x["start"]):
    s, e = w["start"] + KEEP, w["end"] - 1.0
    if e - s < 4:
        continue
    if s > t:
        segs.append((t, s, 1.0, None))
    segs.append((s, e, SPEED, f"{w['label']}: {w['real_seconds']:.0f} s of real time, shown at {SPEED:g}x"))
    t = e
segs.append((t, dur, 1.0, None))
parts, labels = [], []
for i, (s, e, sp, lab) in enumerate(segs):
    f = f"[0:v]trim=start={s:.2f}:end={e:.2f},setpts=(PTS-STARTPTS)/{sp}"
    if lab:
        txt = lab.replace(":", "\\:").replace("'", "")
        f += f",drawtext=fontfile={FONT}:text='{txt}':x=(w-text_w)/2:y=28:fontsize=26:fontcolor=white:box=1:boxcolor=0x064e3bcc:boxborderw=12"
    parts.append(f + f"[v{i}]")
    labels.append(f"[v{i}]")
fc = ";".join(parts) + ";" + "".join(labels) + f"concat=n={len(segs)}:v=1:a=0[v]"
subprocess.check_call(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", raw, "-filter_complex", fc, "-map", "[v]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22", "-preset", "medium", out])
print("wrote", out)
