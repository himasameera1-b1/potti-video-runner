# POTTI Free Open-Source Video Runner

This repository runs **open-source, free** video generation for POTTI. No paid API key needed.

## 1. Free automatic Lip-Sync (GitHub Actions — Wav2Lip)
- Open-source model: [Rudrabha/Wav2Lip](https://github.com/Rudrabha/Wav2Lip) + weights from [camenduru/Wav2Lip](https://huggingface.co/camenduru/Wav2Lip)
- Triggered automatically by POTTI (`repository_dispatch: potti_lipsync`) with your portrait + audio
- Runs on GitHub's free CPU runner (unlimited minutes for public repos; 2000 min/month for private)
- Result is saved to `outputs/<job_id>.mp4` and POTTI downloads it into your library

You can also trigger it manually: **Actions → POTTI Free Lip-Sync → Run workflow**.

## 2. Free GPU High-Quality version (Google Colab / Kaggle T4)
- POTTI writes `config.json` here with your chosen image + audio
- Open `notebooks/potti_gpu_colab.ipynb` in Google Colab (free T4 GPU) and click **Run all**
- It runs Wav2Lip on GPU with GFPGAN face enhancement and pushes `outputs/<job_id>.mp4` here
- POTTI then picks up the MP4 automatically

## Token permissions (POTTI Vault → service `github`)
- **Classic PAT** with `repo` scope (can also create this repo), **or**
- **Fine-grained PAT** on this repo with `Contents: Read and write`, `Actions: Read and write`, `Metadata: Read-only`

Never paste your token into chat — save it in POTTI → Security & API Manager → Vault.
