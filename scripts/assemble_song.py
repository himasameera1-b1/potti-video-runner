#!/usr/bin/env python3
"""Combine lip-synced scene clips with camera motion, transitions, lyrics and full audio."""
import json
import os
import subprocess
import sys

job_id = os.environ.get("JOB_ID") or "song_manual"
max_seconds = float(os.environ.get("MAX_SECONDS") or 20)
scenes = max(1, min(8, int(os.environ.get("SCENES") or 4)))
fps = 25
trans = 0.5
outfile = f"outputs/{job_id}_song.mp4"

# Segment duration from actual audio
p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                    "-of", "default=nw=1:nk=1", "input/audio.wav"],
                   capture_output=True, text=True)
dur = float(p.stdout.strip() or max_seconds)
try:
    layout = json.load(open("input/segments.json", encoding="utf-8"))
    bounds = layout["bounds"]
    seg_durs = layout["durations"]
except Exception:
    bounds = [dur * i / scenes for i in range(scenes + 1)]
    seg_durs = [dur / scenes] * scenes

filters = []
motions = [
    "z='min(zoom+0.0009,1.16)':x='iw/2-(iw/zoom/2)+on*0.6':y='ih/2-(ih/zoom/2)'",
    "z='if(eq(on,1),1.16,max(zoom-0.0009,1.0))':x='iw/2-(iw/zoom/2)-on*0.6':y='ih/2-(ih/zoom/2)'",
    "z='min(zoom+0.0007,1.13)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)-on*0.5'",
    "z='min(zoom+0.0010,1.18)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)+on*0.4'",
]

for i in range(scenes):
    src = f"outputs/{job_id}_scene_{i}.mp4"
    if not os.path.isfile(src):
        print("ERROR: missing lip-synced scene", src)
        sys.exit(1)
    m = motions[i % len(motions)]
    filters.append(
        f"[{i}:v]scale=1400:788:force_original_aspect_ratio=increase,crop=1400:788,"
        f"zoompan={m}:d=1:s=1280x720:fps={fps},setsar=1,format=yuv420p[v{i}]"
    )

cur = "v0"
for i in range(1, scenes):
    # Cumulative length of the first i lip-synced clips, minus transition overlaps so far
    off = max(0.0, bounds[i] - i * trans)
    ttype = ["fade", "slideleft", "wipeleft", "fade"][(i - 1) % 4]
    filters.append(f"[{cur}][v{i}]xfade=transition={ttype}:duration={trans}:offset={off:.3f}[x{i}]")
    cur = f"x{i}"

ass_path = os.path.abspath("input/lyrics.ass").replace("\\", "\\\\").replace(":", "\\:")
fonts_path = os.path.abspath("fonts").replace("\\", "\\\\").replace(":", "\\:")
filters.append(f"[{cur}]ass='{ass_path}':fontsdir='{fonts_path}',format=yuv420p[vout]")

cmd = ["ffmpeg", "-y", "-loglevel", "error"]
for i in range(scenes):
    cmd += ["-i", f"outputs/{job_id}_scene_{i}.mp4"]
cmd += ["-i", "input/audio.wav", "-filter_complex", ";".join(filters),
        "-map", "[vout]", "-map", f"{scenes}:a",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
        "-c:a", "aac", "-b:a", "128k", "-pix_fmt", "yuv420p",
        "-t", f"{dur:.3f}", "-movflags", "+faststart", outfile]
subprocess.run(cmd, check=True)
print("Video song assembled:", outfile, os.path.getsize(outfile), "bytes")
