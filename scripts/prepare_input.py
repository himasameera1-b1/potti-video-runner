#!/usr/bin/env python3
"""Prepare Wav2Lip input files from POTTI's GitHub repo inputs/<job_id>/ directory."""
import os
import subprocess
import sys

job_id = os.environ.get("JOB_ID", "") or "manual"
max_seconds = float(os.environ.get("MAX_SECONDS") or 25)
max_seconds = max(1, min(max_seconds, 120))

face_raw = f"inputs/{job_id}/face_raw"
audio_raw = f"inputs/{job_id}/audio_raw"
if not os.path.isfile(face_raw) or not os.path.isfile(audio_raw):
    print("ERROR: missing", face_raw, "or", audio_raw)
    sys.exit(1)

os.makedirs("input", exist_ok=True)
os.makedirs("temp", exist_ok=True)
os.makedirs("outputs", exist_ok=True)

subprocess.run([
    "ffmpeg", "-y", "-loglevel", "error", "-i", face_raw,
    "-frames:v", "1", "input/face.png"
], check=True)

subprocess.run([
    "ffmpeg", "-y", "-loglevel", "error", "-i", audio_raw,
    "-t", str(max_seconds), "-ar", "16000", "-ac", "1", "input/audio.wav"
], check=True)

with open(os.environ.get("GITHUB_ENV", os.devnull), "a") as envf:
    envf.write(f"JOB_ID={job_id}\n")

print("Prepared input/face.png and input/audio.wav for job", job_id)
