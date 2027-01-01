#!/usr/bin/env python3
"""Normalize scene images, trim/split audio, and write timed Hindi ASS lyrics."""
import json
import os
import subprocess
import sys

job_id = os.environ.get("JOB_ID") or "song_manual"
max_seconds = max(2.0, min(120.0, float(os.environ.get("MAX_SECONDS") or 20)))
scenes = max(1, min(8, int(os.environ.get("SCENES") or 4)))

os.makedirs("input", exist_ok=True)
os.makedirs("temp", exist_ok=True)
os.makedirs("outputs", exist_ok=True)
os.makedirs("fonts", exist_ok=True)

in_dir = f"inputs/{job_id}"
for i in range(scenes):
    src = f"{in_dir}/scene_{i}"
    if not os.path.isfile(src):
        print("ERROR: missing", src)
        sys.exit(1)
    # Normalize to 1024x1024 PNG so all Wav2Lip outputs are identical 512x512
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-i", src,
        "-vf", "scale=1024:1024:force_original_aspect_ratio=increase,crop=1024:1024",
        "-frames:v", "1", f"input/scene_{i}.png"
    ], check=True)

audio_src = f"{in_dir}/audio_raw"
if not os.path.isfile(audio_src):
    print("ERROR: missing", audio_src)
    sys.exit(1)
subprocess.run([
    "ffmpeg", "-y", "-loglevel", "error", "-i", audio_src,
    "-t", str(max_seconds), "-ar", "16000", "-ac", "1", "input/audio.wav"
], check=True)

# Check actual audio duration
p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                    "-of", "default=nw=1:nk=1", "input/audio.wav"],
                   capture_output=True, text=True)
dur = float(p.stdout.strip() or max_seconds)

# Optional reference-video cut pacing: snap scene boundaries to nearest detected cuts
cuts = []
try:
    raw = json.load(open(f"{in_dir}/cuts.json", encoding="utf-8"))
    if isinstance(raw, list):
        cuts = sorted(float(x) for x in raw if 0.4 < float(x) < dur - 0.4)
except Exception:
    cuts = []
bounds = [0.0]
for i in range(1, scenes):
    target = dur * i / scenes
    nearest = min(cuts, key=lambda c: abs(c - target)) if cuts else None
    chosen = nearest if nearest is not None and nearest > bounds[-1] + 0.5 and nearest < dur - (scenes - i) * 0.5 else target
    bounds.append(round(chosen, 3))
bounds.append(round(dur, 3))
segs = [round(bounds[i + 1] - bounds[i], 3) for i in range(scenes)]
json.dump({"bounds": bounds, "durations": segs}, open("input/segments.json", "w"))
for i in range(scenes):
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-ss", f"{bounds[i]:.3f}",
        "-t", f"{max(0.2, segs[i]):.3f}", "-i", "input/audio.wav",
        "-ar", "16000", "-ac", "1", f"input/seg_{i}.wav"
    ], check=True)

# Lyrics lines from POTTI (fallback Hindi lines)
lyrics_path = f"{in_dir}/lyrics.json"
try:
    lines = json.load(open(lyrics_path, encoding="utf-8"))
    if not isinstance(lines, list):
        lines = []
except Exception:
    lines = []
if not lines:
    lines = [
        "छिपके-छिपके हम बोलते हैं",
        "दिल की धड़कन तेज़ हो जाती है",
        "तुम्हारी हँसी में है जादू",
        "यही है हमारा प्यार",
    ]
lines = [str(x).strip().replace("{", "(").replace("}", ")") for x in lines if str(x).strip()][:16]


def fmt(t):
    t = max(0.0, float(t))
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 720
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Lyric,Noto Sans Devanagari,46,&H00FFFFFF,&H0000F3FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,2,60,60,55,1
Style: Title,Noto Sans Devanagari,50,&H00FFFFFF,&H0000F3FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,8,40,40,28,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
events = [f"Dialogue: 0,{fmt(0.2)},{fmt(min(3.8,dur))},Title,,0,0,0,,{{\\fad(350,350)}}POTTI AI • Hindi Video Song"]
start = 0.6
available = max(1.0, dur - start - 0.4)
per = available / len(lines)
for i, ln in enumerate(lines):
    st = start + i * per
    en = min(st + per - 0.12, dur - 0.2)
    events.append(
        f"Dialogue: 0,{fmt(st)},{fmt(en)},Lyric,,0,0,0,,"
        f"{{\\fad(200,200)\\move(640,640,640,625,0,350)}}{ln}"
    )
with open("input/lyrics.ass", "w", encoding="utf-8") as f:
    f.write(header + "\n".join(events) + "\n")

print(f"Prepared {scenes} scenes, {dur:.2f}s audio, {len(lines)} lyric lines")
