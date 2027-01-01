#!/usr/bin/env python3
"""Decode POTTI repository_dispatch payload into Wav2Lip input files."""
import base64
import json
import os
import subprocess
import sys

payload_raw = os.environ.get("PAYLOAD", "") or "{}"
payload = json.loads(payload_raw) if payload_raw.strip() else {}

job_id = str(payload.get("job_id") or os.environ.get("INPUT_JOB_ID") or "manual")
max_seconds = float(payload.get("max_seconds") or os.environ.get("INPUT_MAX_SECONDS") or 25)
max_seconds = max(1, min(max_seconds, 120))

img_b64 = payload.get("image_b64", "")
aud_b64 = payload.get("audio_b64", "")
if not img_b64 or not aud_b64:
    print("ERROR: payload missing image_b64 or audio_b64")
    sys.exit(1)

os.makedirs("input", exist_ok=True)
os.makedirs("temp", exist_ok=True)
os.makedirs("outputs", exist_ok=True)

# Strip optional data URI header
def decode_field(b64, out_path):
    if "," in b64[:120] and b64.startswith("data:"):
        b64 = b64.split(",", 1)[1]
    with open(out_path, "wb") as f:
        f.write(base64.b64decode(b64))

decode_field(img_b64, "input/face_raw")
decode_field(aud_b64, "input/audio_raw")

# Normalize image to PNG (Wav2Lip requires jpg/png/jpeg extension)
subprocess.run([
    "ffmpeg", "-y", "-loglevel", "error", "-i", "input/face_raw",
    "-frames:v", "1", "input/face.png"
], check=True)

# Normalize audio to mono 16kHz WAV, trimmed to max_seconds
subprocess.run([
    "ffmpeg", "-y", "-loglevel", "error", "-i", "input/audio_raw",
    "-t", str(max_seconds), "-ar", "16000", "-ac", "1", "input/audio.wav"
], check=True)

with open(os.environ.get("GITHUB_ENV", os.devnull), "a") as envf:
    envf.write(f"JOB_ID={job_id}\n")

print("Prepared input/face.png and input/audio.wav for job", job_id)
