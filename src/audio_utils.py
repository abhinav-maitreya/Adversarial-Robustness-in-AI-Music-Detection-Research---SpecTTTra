"""Shared audio loading and preprocessing utilities for SpecTTTra Gamma-120s."""

import time
import torch
import torchaudio
import torchaudio.transforms as T

TARGET_SAMPLE_RATE = 16000
TARGET_DURATION_SEC = 120
TARGET_SAMPLES = TARGET_SAMPLE_RATE * TARGET_DURATION_SEC
SUPPORTED_AUDIO_EXTS = (".wav", ".mp3", ".m4a")


def load_audio_with_retry(filepath: str, retries: int = 3, delay_sec: float = 1.5):
    """Load an audio file via torchaudio with retry logic for remote filesystems."""
    last_error = None
    for attempt in range(retries):
        try:
            return torchaudio.load(filepath)
        except Exception as exc:
            last_error = exc
            if attempt < retries - 1:
                time.sleep(delay_sec)
    raise last_error


def preprocess_waveform(
    waveform: torch.Tensor,
    orig_sr: int,
    target_sr: int = TARGET_SAMPLE_RATE,
    target_samples: int = TARGET_SAMPLES,
) -> torch.Tensor:
    """Convert waveform to mono, resample to target_sr, and pad/crop to target_samples."""
    if waveform.shape[0] > 1:
        waveform = torch.mean(waveform, dim=0, keepdim=True)

    if orig_sr != target_sr:
        resampler = T.Resample(orig_freq=orig_sr, new_freq=target_sr)
        waveform = resampler(waveform)

    num_samples = waveform.shape[-1]
    if num_samples < target_samples:
        waveform = torch.nn.functional.pad(waveform, (0, target_samples - num_samples))
    elif num_samples > target_samples:
        waveform = waveform[:, :target_samples]

    return waveform
