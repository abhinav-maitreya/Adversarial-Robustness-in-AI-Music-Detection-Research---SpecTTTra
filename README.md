# Adversarial Robustness in AI Music Detection — SpecTTTra

> **Status:** Ongoing Research (Phase 1 Complete — Signal-Level Adversarial Robustness)

This repository contains the implementation, benchmarking suite, dataset perturbation tools, and fine-tuning pipeline for evaluating and hardening the **SpecTTTra Gamma-120s** (`awsaf49/sonics-spectttra-gamma-120s`) full-length AI music detector from the **SONICS** dataset (ICLR 2025) against real-world audio post-processing and adversarial perturbations.

---

## Project Overview

As generative music models such as Suno and Udio produce increasingly realistic full-length tracks, automated detectors must remain reliable when audio undergoes everyday transformations (lossy compression, resampling, loudness normalization, tempo changes, and pitch shifting).

In **Phase 1 (Idea 1)** of this capstone research, we systematically benchmarked the pretrained **SpecTTTra Gamma-120s** architecture across **20 audio perturbation conditions** on a custom 600-song dataset (300 human tracks, 300 synthetic AI tracks). We diagnosed a catastrophic failure under downward phase-vocoded pitch shifting, traced it to spectral-bin shortcut learning, and engineered an on-the-fly dynamic pitch-augmentation fine-tuning pipeline that restores pitch resilience while slashing false positives on human music.

---

## Objectives

1. **Comprehensive Signal-Level Benchmarking**: Evaluate pretrained SpecTTTra Gamma-120s across 20 perturbation conditions (resampling, MP3/AAC codecs, pitch shifts, tempo stretches, Butterworth low-pass filtering, -14 LUFS loudness normalization, and hybrid chains) using paired McNemar's $\chi^2$ tests with Benjamini-Hochberg FDR correction ($q = 0.05$).
2. **Vulnerability Diagnosis**: Quantify how phase-vocoded pitch shifting disrupts inter-bin phase coherence and shifts generative spectral peaks out of the model's learned frequency bands.
3. **Leakage-Free Fine-Tuning**: Train on an independent 600-track SONICS split using an in-memory PyTorch streaming loader (`RobustFineTuneDataset`) that applies stochastic pitch shifting ($p = 0.60$, $\{-2, -1, +1, +2\}$ semitones) on the fly.
4. **Comparative Validation**: Re-evaluate the fine-tuned checkpoint (`spectttra_robust_gamma.pt`) on the held-out 600-song test suite to verify pitch invariance and codec stability.

---

## Key Results (Baseline vs. Fine-Tuned)

| Test Condition | Metric | Baseline SpecTTTra | Fine-Tuned SpecTTTra | Change / Impact |
| :--- | :--- | :---: | :---: | :--- |
| **Clean Audio** | F1 Score | 0.9023 | **0.9677** | **+0.0654** |
| | Specificity (Human Recall) | 78.33% | **93.33%** | False alarms cut from ~21.7% to **~6.7%** |
| | Equal Error Rate (EER) | 3.00% | **1.33%** | Error rate more than halved |
| **Pitch Shift -1 st** | F1 Score | 0.0559 | **0.6766** | **+0.6207** (Rescued from total collapse) |
| | Sensitivity (AI Catch Rate) | 2.99% | **52.82%** | **+49.83%** |
| **Pitch Shift -2 st** | F1 Score | 0.3936 | **0.9488** | **+0.5552** (Vulnerability effectively solved) |
| | Sensitivity (AI Catch Rate) | 24.67% | **92.67%** | **+68.00%** |
| **Pitch Shift +1 / +2 st** | Average F1 Score | 0.7830 | **0.8532** | Consistent gains across upward shifts |
| **Codecs & Resampling** *(MP3, AAC, 16–48 kHz)* | Average F1 Score | 0.9581 | **0.9692** | **100% Sensitivity** maintained across all formats |
| **Tempo & Volume** *(±5%, ±10%, -14 LUFS)* | Average F1 Score | 0.9034 | **0.9662** | Improved alongside clean baseline |

---

## Tech Stack

- **Deep Learning & Audio ML**: Python 3.10+, PyTorch 2.x, Torchaudio, Hugging Face Transformers (`sonics`), `timm`
- **Digital Signal Processing**: Librosa, Audiomentations, FFmpeg (MP3/AAC encoding, resampling, Butterworth low-pass filtering, ITU-R BS.1770-4 loudness normalization)
- **Desktop Application**: PySide6 (4-step Dataset Preparation Wizard with `QThread` background worker)
- **Statistical Analysis & Logging**: Scikit-learn, SciPy (`brentq`, `interp1d`), Statsmodels (McNemar's $\chi^2$, Benjamini-Hochberg FDR), Pandas, OpenPyXL
- **Compute Environment**: Google Colab (CUDA / T4 GPU)

---

## Repository Structure

```text
Adversarial-Robustness-in-AI-Music-Detection-Research---SpecTTTra/
├── README.md
├── requirements.txt
├── .gitignore
├── notebooks/               # Google Colab benchmarking & fine-tuning notebooks
├── src/                     # Perturbation engine, RobustFineTuneDataset, & inference scripts
├── app/                     # Dataset Preparation App (PySide6)
├── docs/                    # Capstone Phase 1 report & architecture flowcharts
└── results/                 # Benchmark CSV/Excel logs & statistical test outputs
```

---

## Research Roadmap (Ongoing)

- [x] **Phase 1 (Idea 1)**: Signal-level adversarial robustness benchmarking across 20 perturbations and dynamic pitch-augmentation fine-tuning.
- [ ] **Phase 2 (Idea 2)**: Cross-generator Out-of-Distribution (OOD) generalization across unseen generative music models.
- [ ] **Phase 3 (Idea 3)**: Native dual-stream explainability via temporal vs. spectral attention rollout and stream-ablation studies.
