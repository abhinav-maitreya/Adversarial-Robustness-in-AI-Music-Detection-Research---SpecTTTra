"""
Audio Processor Engine for SONICS Dataset Preparation Application.
Handles standardized conversion (WAV, mono, 16kHz, PCM 16-bit) and perturbations:
- Resampling (16 kHz, 22.05 kHz, 44.1 kHz, 48 kHz, None)
- Lossy Codecs (MP3 128/192/320 kbps, AAC 128 kbps, None)
- Pitch Shift (-2, -1, +1, +2 semitones, None)
- Tempo Stretch (-10%, -5%, +5%, +10%, None)
- Butterworth Low-pass Filter (8 kHz cutoff, ON/OFF)
- Loudness Normalization (-14 LUFS, ON/OFF)
"""

import os
import subprocess
import tempfile
import numpy as np
import scipy.signal as signal
import soundfile as sf
import librosa
import pyloudnorm as pyln
import imageio_ffmpeg


def get_ffmpeg_binary():
    """Locate or return executable path for FFmpeg."""
    try:
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def process_single_audio_file(input_path: str, output_path: str, perturbations: dict) -> None:
    """
    Processes a single audio file with specified perturbations.
    Atomic file output (writes to temp file first, then renames) to prevent corrupt files on cancel.
    """
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Input audio file not found: {input_path}")

    # Determine target sample rate (default 16000 Hz if None or '16 kHz')
    resample_opt = perturbations.get("resampling", "None")
    if resample_opt == "16 kHz":
        target_sr = 16000
    elif resample_opt == "22.05 kHz":
        target_sr = 22050
    elif resample_opt == "44.1 kHz":
        target_sr = 44100
    elif resample_opt == "48 kHz":
        target_sr = 48000
    else:
        target_sr = 16000  # Default standardized format: 16 kHz

    # Load audio as mono at target_sr
    y, sr = librosa.load(input_path, sr=target_sr, mono=True)

    if len(y) == 0:
        raise ValueError(f"Empty or corrupted audio file: {input_path}")

    # 1. Pitch Shift
    pitch_opt = perturbations.get("pitch", "None")
    pitch_steps = 0
    if pitch_opt == "-2 semitones":
        pitch_steps = -2
    elif pitch_opt == "-1 semitone":
        pitch_steps = -1
    elif pitch_opt == "+1 semitone":
        pitch_steps = 1
    elif pitch_opt == "+2 semitones":
        pitch_steps = 2

    if pitch_steps != 0:
        y = librosa.effects.pitch_shift(y, sr=sr, n_steps=pitch_steps)

    # 2. Tempo Stretch
    tempo_opt = perturbations.get("tempo", "None")
    rate_factor = 1.0
    if tempo_opt == "-10%":
        rate_factor = 0.90
    elif tempo_opt == "-5%":
        rate_factor = 0.95
    elif tempo_opt == "+5%":
        rate_factor = 1.05
    elif tempo_opt == "+10%":
        rate_factor = 1.10

    if rate_factor != 1.0:
        y = librosa.effects.time_stretch(y, rate=rate_factor)

    # 3. Butterworth Low-Pass Filter (8 kHz cutoff)
    butterworth_on = perturbations.get("butterworth_8khz", False)
    if butterworth_on:
        # Nyquist frequency is sr / 2. Cutoff cannot exceed Nyquist limit.
        cutoff = min(8000.0, (sr / 2.0) - 100.0)
        if cutoff > 100:
            b, a = signal.butter(5, cutoff, btype="low", fs=sr)
            y = signal.filtfilt(b, a, y)

    # 4. LUFS Loudness Normalization (-14 LUFS)
    lufs_on = perturbations.get("normalize_14lufs", False)
    if lufs_on:
        try:
            meter = pyln.Meter(sr)
            # Reshape 1D array to (N, 1) for pyloudnorm
            y_2d = y.reshape(-1, 1) if y.ndim == 1 else y
            loudness = meter.integrated_loudness(y_2d)
            if not np.isinf(loudness) and not np.isnan(loudness):
                y = pyln.normalize.loudness(y_2d, loudness, -14.0).flatten()
        except Exception as e:
            # Fallback peak normalization if LUFS calculation encounters extreme silence/clip
            max_val = np.max(np.abs(y))
            if max_val > 0:
                y = y / max_val * 0.8

    # Prevent audio clipping
    max_val = np.max(np.abs(y))
    if max_val > 1.0:
        y = y / max_val

    # Ensure output parent folder exists
    out_dir = os.path.dirname(output_path)
    os.makedirs(out_dir, exist_ok=True)

    codec_opt = perturbations.get("lossy_codec", "None")
    temp_wav = output_path + ".tmp.wav"

    try:
        # Save intermediate standardized 16-bit PCM WAV file
        sf.write(temp_wav, y, sr, subtype="PCM_16")

        if codec_opt == "None" or codec_opt == "WAV":
            # Target output is standardized WAV PCM 16-bit
            final_wav = output_path if output_path.lower().endswith(".wav") else os.path.splitext(output_path)[0] + ".wav"
            if os.path.exists(final_wav):
                os.remove(final_wav)
            os.rename(temp_wav, final_wav)
        else:
            # Lossy codec encoding via FFmpeg
            ffmpeg_exe = get_ffmpeg_binary()
            target_ext = ".mp3"
            bitrate = "128k"

            if "MP3 128" in codec_opt:
                target_ext = ".mp3"
                bitrate = "128k"
            elif "MP3 192" in codec_opt:
                target_ext = ".mp3"
                bitrate = "192k"
            elif "MP3 320" in codec_opt:
                target_ext = ".mp3"
                bitrate = "320k"
            elif "AAC 128" in codec_opt:
                target_ext = ".m4a"
                bitrate = "128k"

            base_no_ext = os.path.splitext(output_path)[0]
            final_encoded_path = base_no_ext + target_ext

            cmd = [
                ffmpeg_exe,
                "-y",
                "-i", temp_wav,
                "-b:a", bitrate,
                final_encoded_path
            ]

            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            if res.returncode != 0:
                raise RuntimeError(f"FFmpeg encoding failed: {res.stderr}")

            if os.path.exists(temp_wav):
                os.remove(temp_wav)

    except Exception:
        # Clean up temp file if error occurred
        if os.path.exists(temp_wav):
            try:
                os.remove(temp_wav)
            except Exception:
                pass
        raise
