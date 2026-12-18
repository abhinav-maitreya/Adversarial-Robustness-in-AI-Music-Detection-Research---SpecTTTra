"""PyTorch streaming dataset with stochastic phase-vocoded pitch augmentation."""

import os
import random
from typing import Iterable, List, Sequence, Tuple

import torch
import torchaudio.transforms as T
from torch.utils.data import Dataset

from audio_utils import (
    TARGET_DURATION_SEC,
    TARGET_SAMPLE_RATE,
    load_audio_with_retry,
    preprocess_waveform,
)


def collect_labeled_audio_paths(
    real_dir: str,
    fake_dir: str,
    seed: int = 42,
    extensions: Tuple[str, ...] = (".mp3", ".wav"),
) -> Tuple[List[str], List[int]]:
    """Collect and deterministically shuffle real (0) and fake (1) audio paths."""
    real_paths = [
        os.path.join(real_dir, f)
        for f in sorted(os.listdir(real_dir))
        if f.lower().endswith(extensions)
    ]
    fake_paths = [
        os.path.join(fake_dir, f)
        for f in sorted(os.listdir(fake_dir))
        if f.lower().endswith(extensions)
    ]

    all_paths = real_paths + fake_paths
    all_labels = [0] * len(real_paths) + [1] * len(fake_paths)

    combined = list(zip(all_paths, all_labels))
    rng = random.Random(seed)
    rng.shuffle(combined)
    shuffled_paths, shuffled_labels = zip(*combined) if combined else ([], [])
    return list(shuffled_paths), list(shuffled_labels)


class RobustFineTuneDataset(Dataset):
    """In-memory streaming Dataset applying stochastic pitch shifting on the fly."""

    def __init__(
        self,
        paths: Sequence[str],
        labels: Sequence[int],
        sample_rate: int = TARGET_SAMPLE_RATE,
        duration: int = TARGET_DURATION_SEC,
        pitch_prob: float = 0.6,
        pitch_steps: Iterable[int] = (-2, -1, 1, 2),
    ):
        self.paths = list(paths)
        self.labels = list(labels)
        self.sample_rate = sample_rate
        self.target_length = sample_rate * duration
        self.pitch_prob = pitch_prob
        self.pitch_steps = tuple(pitch_steps)

        # Pre-instantiate PitchShift transforms to avoid per-sample allocation overhead.
        self.pitch_shifters = {
            step: T.PitchShift(sample_rate=self.sample_rate, n_steps=step)
            for step in self.pitch_steps
        }

    def __len__(self) -> int:
        return len(self.paths)

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor]:
        file_path = self.paths[idx]
        label = self.labels[idx]

        # Keep augmentation detached from autograd inside DataLoader workers.
        with torch.no_grad():
            waveform, sr = load_audio_with_retry(file_path)
            waveform = preprocess_waveform(
                waveform,
                orig_sr=sr,
                target_sr=self.sample_rate,
                target_samples=self.target_length,
            )

            if self.pitch_steps and random.random() < self.pitch_prob:
                step = random.choice(self.pitch_steps)
                waveform = self.pitch_shifters[step](waveform)

            waveform = waveform.squeeze(0).detach().float()
            label_tensor = torch.tensor(label, dtype=torch.float32).detach()

        return waveform, label_tensor
