"""Inference utilities for SpecTTTra Gamma-120s AI music detection."""

import os
from typing import Dict, Optional, Tuple

import torch
import torchaudio
from sonics import HFAudioClassifier

from audio_utils import (
    SUPPORTED_AUDIO_EXTS,
    TARGET_SAMPLE_RATE,
    TARGET_SAMPLES,
    load_audio_with_retry,
    preprocess_waveform,
)

DEFAULT_MODEL_ID = "awsaf49/sonics-spectttra-gamma-120s"


def configure_audio_backend() -> None:
    """Prefer soundfile backend in torchaudio when available to avoid stream errors."""
    try:
        torchaudio.set_audio_backend("soundfile")
    except Exception:
        pass


def load_spectttra_model(
    model_id: str = DEFAULT_MODEL_ID,
    checkpoint_path: Optional[str] = None,
    device: Optional[torch.device] = None,
) -> Tuple[torch.nn.Module, torch.device]:
    """Load SpecTTTra model and optionally apply a fine-tuned state_dict checkpoint."""
    if device is None:
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    model = HFAudioClassifier.from_pretrained(model_id)
    if checkpoint_path:
        state_dict = torch.load(checkpoint_path, map_location=device)
        model.load_state_dict(state_dict)

    model = model.to(device)
    model.eval()
    return model, device


def extract_fake_probability(outputs) -> float:
    """Convert raw model outputs (1-logit, 2-logit, or dict) into P(fake)."""
    if isinstance(outputs, dict) and "logits" in outputs:
        logits = outputs["logits"]
        if logits.shape[-1] == 2:
            return torch.softmax(logits, dim=-1)[0, 1].item()
        return torch.sigmoid(logits).squeeze().item()

    if isinstance(outputs, torch.Tensor):
        if outputs.shape[-1] == 2:
            return torch.softmax(outputs, dim=-1)[0, 1].item()
        return torch.sigmoid(outputs).squeeze().item()

    raise ValueError(f"Unsupported model output type: {type(outputs)}")


def predict_single_file(
    model: torch.nn.Module,
    filepath: str,
    device: torch.device,
    target_sr: int = TARGET_SAMPLE_RATE,
    target_samples: int = TARGET_SAMPLES,
) -> float:
    """Run inference on a single audio file and return its synthetic probability."""
    waveform, sr = load_audio_with_retry(filepath)
    waveform = preprocess_waveform(
        waveform,
        orig_sr=sr,
        target_sr=target_sr,
        target_samples=target_samples,
    ).to(device)

    with torch.no_grad():
        outputs = model(waveform)
    return extract_fake_probability(outputs)


def evaluate_split(
    model: torch.nn.Module,
    split_dir: str,
    device: torch.device,
    threshold: float = 0.5,
    extensions: Tuple[str, ...] = SUPPORTED_AUDIO_EXTS,
) -> Dict[Tuple[str, int], Dict[str, float]]:
    """Evaluate a split containing real/ and fake/ folders, keyed by (stem, label)."""
    records: Dict[Tuple[str, int], Dict[str, float]] = {}

    for label_str, true_label in [("real", 0), ("fake", 1)]:
        folder = os.path.join(split_dir, label_str)
        if not os.path.exists(folder):
            continue

        for filename in sorted(os.listdir(folder)):
            if not filename.lower().endswith(extensions):
                continue
            file_key = os.path.splitext(filename)[0]
            full_path = os.path.join(folder, filename)
            try:
                score = predict_single_file(model, full_path, device)
                records[(file_key, true_label)] = {
                    "score": score,
                    "pred": 1 if score >= threshold else 0,
                }
            except Exception as exc:
                print(f"Error reading {full_path}: {exc}")

    return records
