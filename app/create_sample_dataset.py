"""
Helper script to generate a sample SONICS dataset directory for testing.
Creates 'sample_sonics_dataset' with fake_songs/, real_songs/, and corresponding metadata CSVs.
"""

import os
import soundfile as sf
import numpy as np
import pandas as pd


def create_sample_sonics_dataset(output_dir="sample_sonics_dataset", num_fake=10, num_real=10):
    print(f"Creating sample SONICS dataset in '{output_dir}'...")

    fake_dir = os.path.join(output_dir, "fake_songs")
    real_dir = os.path.join(output_dir, "real_songs")
    os.makedirs(fake_dir, exist_ok=True)
    os.makedirs(real_dir, exist_ok=True)

    # 1. Generate sample audio files (1-second 440 Hz tones)
    sr = 16000
    t = np.linspace(0, 1.0, sr, endpoint=False)
    audio_signal = 0.3 * np.sin(2 * np.pi * 440 * t)

    # Read original CSVs if available
    fake_csv_src = "fake_songs.csv"
    real_csv_src = "real_songs.csv"

    if os.path.exists(fake_csv_src):
        fake_df = pd.read_csv(fake_csv_src, nrows=num_fake)
    else:
        fake_df = pd.DataFrame({
            "id": range(1, num_fake + 1),
            "filename": [f"fake_{i}_suno_0" for i in range(1, num_fake + 1)],
            "algorithm": ["suno"] * num_fake,
            "label": [1] * num_fake
        })

    if os.path.exists(real_csv_src):
        real_df = pd.read_csv(real_csv_src, nrows=num_real)
    else:
        real_df = pd.DataFrame({
            "filename": [f"real_{i:05d}" for i in range(num_real)],
            "title": [f"Song {i}" for i in range(num_real)],
            "label": [0] * num_real
        })

    # Save audio files
    for idx, row in fake_df.iterrows():
        fname = str(row["filename"])
        if not fname.endswith(".mp3") and not fname.endswith(".wav"):
            fname += ".mp3"
        fpath = os.path.join(fake_dir, fname)
        sf.write(fpath, audio_signal, sr)

    for idx, row in real_df.iterrows():
        fname = str(row["filename"])
        if not fname.endswith(".mp3") and not fname.endswith(".wav"):
            fname += ".mp3"
        fpath = os.path.join(real_dir, fname)
        sf.write(fpath, audio_signal, sr)

    # Save sample CSV metadata
    fake_df.to_csv(os.path.join(output_dir, "fake_songs.csv"), index=False)
    real_df.to_csv(os.path.join(output_dir, "real_songs.csv"), index=False)

    print(f"[OK] Sample SONICS dataset created successfully with {num_real} real and {num_fake} fake songs!")


if __name__ == "__main__":
    create_sample_sonics_dataset()
