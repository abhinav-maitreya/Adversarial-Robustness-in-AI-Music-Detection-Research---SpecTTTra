"""Dynamic pitch-augmentation fine-tuning pipeline for SpecTTTra Gamma-120s."""

import argparse
import os

import torch
import torch.nn as nn
from sonics import HFAudioClassifier
from torch.optim import AdamW
from torch.utils.data import DataLoader

from dataset import RobustFineTuneDataset, collect_labeled_audio_paths
from inference import DEFAULT_MODEL_ID, configure_audio_backend


def finetune_spectttra(
    real_dir: str,
    fake_dir: str,
    output_checkpoint: str,
    model_id: str = DEFAULT_MODEL_ID,
    epochs: int = 4,
    batch_size: int = 4,
    lr: float = 1e-5,
    weight_decay: float = 1e-4,
    pitch_prob: float = 0.6,
    seed: int = 42,
) -> None:
    """Fine-tune SpecTTTra with on-the-fly pitch shifting and save state_dict."""
    configure_audio_backend()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")

    paths, labels = collect_labeled_audio_paths(real_dir, fake_dir, seed=seed)
    print(f"Loaded {len(paths)} tracks for fine-tuning.")

    dataset = RobustFineTuneDataset(paths, labels, pitch_prob=pitch_prob)
    train_loader = DataLoader(
        dataset,
        batch_size=batch_size,
        shuffle=True,
        num_workers=0,
        pin_memory=False,
    )

    model = HFAudioClassifier.from_pretrained(model_id).to(device)
    criterion = nn.BCEWithLogitsLoss()
    optimizer = AdamW(model.parameters(), lr=lr, weight_decay=weight_decay)

    model.train()
    for epoch in range(epochs):
        running_loss = 0.0
        for step, (waveforms, batch_labels) in enumerate(train_loader):
            waveforms = waveforms.to(device)
            batch_labels = batch_labels.to(device)

            optimizer.zero_grad()
            outputs = model(waveforms)
            if outputs.dim() > 1:
                outputs = outputs.squeeze(-1)

            loss = criterion(outputs, batch_labels)
            loss.backward()
            optimizer.step()

            running_loss += loss.item()
            if (step + 1) % 15 == 0 or (step + 1) == len(train_loader):
                avg_loss = running_loss / (step + 1)
                print(
                    f"Epoch [{epoch + 1}/{epochs}] | "
                    f"Step [{step + 1}/{len(train_loader)}] | Avg Loss: {avg_loss:.4f}"
                )

    os.makedirs(os.path.dirname(os.path.abspath(output_checkpoint)), exist_ok=True)
    torch.save(model.state_dict(), output_checkpoint)
    print(f"Robust checkpoint saved to: {output_checkpoint}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Fine-tune SpecTTTra with dynamic pitch shifts.")
    parser.add_argument("--real-dir", required=True, help="Directory of real training tracks.")
    parser.add_argument("--fake-dir", required=True, help="Directory of synthetic training tracks.")
    parser.add_argument("--output-checkpoint", required=True, help="Output .pt weights path.")
    parser.add_argument("--model-id", default=DEFAULT_MODEL_ID, help="Hugging Face model ID.")
    parser.add_argument("--epochs", type=int, default=4)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--lr", type=float, default=1e-5)
    parser.add_argument("--weight-decay", type=float, default=1e-4)
    parser.add_argument("--pitch-prob", type=float, default=0.6)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    finetune_spectttra(
        real_dir=args.real_dir,
        fake_dir=args.fake_dir,
        output_checkpoint=args.output_checkpoint,
        model_id=args.model_id,
        epochs=args.epochs,
        batch_size=args.batch_size,
        lr=args.lr,
        weight_decay=args.weight_decay,
        pitch_prob=args.pitch_prob,
        seed=args.seed,
    )


if __name__ == "__main__":
    main()
