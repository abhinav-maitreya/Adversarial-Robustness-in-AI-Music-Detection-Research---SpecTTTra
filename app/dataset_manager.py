"""
Dataset Manager for SONICS Dataset Preparation Application.
Handles directory validation, ratio calculation, reproducibility seed,
CSV metadata subset filtering, and output path mappings.
"""

import os
import random
import re
import pandas as pd


SUPPORTED_AUDIO_EXTS = {".mp3", ".wav", ".m4a", ".flac", ".ogg", ".aac"}


def validate_sonics_directory(sonics_dir: str) -> dict:
    """
    Checks whether the directory has the SONICS dataset in correct format:
    - fake_songs/ folder
    - real_songs/ folder
    - fake_songs.csv
    - real_songs.csv
    Returns metadata dict with count of real & fake songs.
    """
    if not sonics_dir or not os.path.isdir(sonics_dir):
        return {
            "valid": False,
            "error": "Provided SONICS path is not a valid directory.",
            "real_count": 0,
            "fake_count": 0,
        }

    fake_dir = os.path.join(sonics_dir, "fake_songs")
    real_dir = os.path.join(sonics_dir, "real_songs")
    fake_csv = os.path.join(sonics_dir, "fake_songs.csv")
    real_csv = os.path.join(sonics_dir, "real_songs.csv")

    missing = []
    if not os.path.isdir(fake_dir):
        missing.append("fake_songs/ directory")
    if not os.path.isdir(real_dir):
        missing.append("real_songs/ directory")
    if not os.path.isfile(fake_csv):
        missing.append("fake_songs.csv")
    if not os.path.isfile(real_csv):
        missing.append("real_songs.csv")

    if missing:
        msg = (
            "Invalid SONICS dataset format!\n\n"
            f"Missing required items: {', '.join(missing)}\n\n"
            "Expected SONICS Structure:\n"
            "├── SONICS_directory\n"
            "│   ├── fake_songs/\n"
            "│   ├── real_songs/\n"
            "│   ├── fake_songs.csv\n"
            "│   └── real_songs.csv"
        )
        return {
            "valid": False,
            "error": msg,
            "real_count": 0,
            "fake_count": 0,
        }

    # Count actual audio files in fake_songs and real_songs
    fake_files = [
        f for f in os.listdir(fake_dir)
        if os.path.splitext(f)[1].lower() in SUPPORTED_AUDIO_EXTS
    ]
    real_files = [
        f for f in os.listdir(real_dir)
        if os.path.splitext(f)[1].lower() in SUPPORTED_AUDIO_EXTS
    ]

    return {
        "valid": True,
        "error": None,
        "real_count": len(real_files),
        "fake_count": len(fake_files),
        "fake_dir": fake_dir,
        "real_dir": real_dir,
        "fake_csv": fake_csv,
        "real_csv": real_csv,
        "fake_files": fake_files,
        "real_files": real_files,
    }


def parse_division_ratio(ratio_str: str, total_tracks: int):
    """
    Parses ratio string like '1 by 1', '1:1', '1 by 2', '1:2', '2/3'.
    Calculates real_count and fake_count.
    Ensures total tracks divide in whole numbers.
    """
    if not ratio_str or not ratio_str.strip():
        raise ValueError("Division ratio cannot be empty.")

    cleaned = ratio_str.lower().strip()
    # Replace 'by', ':', '/' with whitespace
    tokens = re.findall(r"\d+", cleaned)
    if len(tokens) != 2:
        raise ValueError(
            "Invalid ratio format! Please enter ratio like '1 by 1' or '1:2'."
        )

    r_real = int(tokens[0])
    r_fake = int(tokens[1])

    if r_real <= 0 or r_fake <= 0:
        raise ValueError("Ratio components must be positive integers.")

    r_sum = r_real + r_fake

    # Check whole number division
    if (total_tracks * r_real) % r_sum != 0 or (total_tracks * r_fake) % r_sum != 0:
        raise ValueError("enter ratio which divides the songs in whole numbers")

    real_count = (total_tracks * r_real) // r_sum
    fake_count = (total_tracks * r_fake) // r_sum

    return real_count, fake_count


def validate_saving_directory(saving_dir: str):
    """
    Checks if saving directory exists and is empty.
    If it contains any file or folder, raises ValueError("saving directory not empty").
    """
    if not saving_dir or not saving_dir.strip():
        raise ValueError("Saving directory path is required.")

    if os.path.exists(saving_dir):
        contents = os.listdir(saving_dir)
        if len(contents) > 0:
            raise ValueError("saving directory not empty")


def select_and_export_subset(
    sonics_dir: str,
    saving_dir: str,
    total_tracks: int,
    ratio_str: str,
    random_seed: int
):
    """
    Selects a ratioed subset of real & fake songs reproducibly using random_seed.
    Creates saving_dir with subfolders 'real_songs' and 'fake_songs'.
    Writes new 'real_songs.csv' and 'fake_songs.csv' in saving_dir containing metadata for selected files.
    Returns list of work tasks: [(input_file_path, output_file_path, category), ...]
    """
    # 1. Validate dataset format & counts
    ds_info = validate_sonics_directory(sonics_dir)
    if not ds_info["valid"]:
        raise ValueError(ds_info["error"])

    # 2. Parse ratio
    real_requested, fake_requested = parse_division_ratio(ratio_str, total_tracks)

    # 3. Check batch size against available files
    if real_requested > ds_info["real_count"]:
        raise ValueError(
            f"Requested {real_requested} real songs, but only {ds_info['real_count']} available in dataset!"
        )
    if fake_requested > ds_info["fake_count"]:
        raise ValueError(
            f"Requested {fake_requested} fake songs, but only {ds_info['fake_count']} available in dataset!"
        )

    # 4. Check saving directory empty condition
    validate_saving_directory(saving_dir)

    # 5. Reproducible selection using seed
    rng = random.Random(random_seed)

    # Match audio files with CSV rows or filenames
    fake_files = sorted(ds_info["fake_files"])
    real_files = sorted(ds_info["real_files"])

    selected_fake_files = rng.sample(fake_files, fake_requested)
    selected_real_files = rng.sample(real_files, real_requested)

    # Create destination directories
    dst_fake_dir = os.path.join(saving_dir, "fake_songs")
    dst_real_dir = os.path.join(saving_dir, "real_songs")
    os.makedirs(dst_fake_dir, exist_ok=True)
    os.makedirs(dst_real_dir, exist_ok=True)

    # 6. Filter & Save metadata CSVs
    fake_df = pd.read_csv(ds_info["fake_csv"])
    real_df = pd.read_csv(ds_info["real_csv"])

    # Helper function to match filename stem in CSV
    def filter_df_by_files(df, selected_file_list):
        stems = {os.path.splitext(f)[0]: f for f in selected_file_list}
        # Check if 'filename' column exists
        if "filename" in df.columns:
            # Match either exact filename or stem
            mask = df["filename"].astype(str).apply(
                lambda x: x in stems or os.path.splitext(x)[0] in stems
            )
            return df[mask]
        return df.head(len(selected_file_list))

    sub_fake_df = filter_df_by_files(fake_df, selected_fake_files)
    sub_real_df = filter_df_by_files(real_df, selected_real_files)

    sub_fake_df.to_csv(os.path.join(saving_dir, "fake_songs.csv"), index=False)
    sub_real_df.to_csv(os.path.join(saving_dir, "real_songs.csv"), index=False)

    # Build work tasks list
    tasks = []
    for f in selected_fake_files:
        inp = os.path.join(ds_info["fake_dir"], f)
        out = os.path.join(dst_fake_dir, f)
        tasks.append((inp, out, "fake"))

    for f in selected_real_files:
        inp = os.path.join(ds_info["real_dir"], f)
        out = os.path.join(dst_real_dir, f)
        tasks.append((inp, out, "real"))

    return {
        "tasks": tasks,
        "real_requested": real_requested,
        "fake_requested": fake_requested,
        "total_requested": total_tracks,
        "dst_fake_dir": dst_fake_dir,
        "dst_real_dir": dst_real_dir,
        "fake_csv_out": os.path.join(saving_dir, "fake_songs.csv"),
        "real_csv_out": os.path.join(saving_dir, "real_songs.csv"),
    }
