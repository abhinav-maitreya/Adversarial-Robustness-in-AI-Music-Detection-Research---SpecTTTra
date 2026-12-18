"""Robustness benchmarking suite with paired McNemar's test and BH-FDR correction."""

import argparse
import gc
import os
from typing import Dict, Optional, Tuple

import numpy as np
import pandas as pd
import torch
from scipy.interpolate import interp1d
from scipy.optimize import brentq
from sklearn.metrics import confusion_matrix, f1_score, roc_curve
from statsmodels.stats.contingency_tables import mcnemar
from statsmodels.stats.multitest import multipletests

from inference import (
    DEFAULT_MODEL_ID,
    configure_audio_backend,
    evaluate_split,
    load_spectttra_model,
)


def calculate_metrics(records: Dict[Tuple[str, int], Dict[str, float]]) -> Dict[str, object]:
    """Compute F1, Equal Error Rate (EER), Sensitivity, Specificity, and prediction map."""
    y_true = np.array([k[1] for k in records.keys()])
    y_pred = np.array([v["pred"] for v in records.values()])
    scores = np.array([v["score"] for v in records.values()])

    f1 = f1_score(y_true, y_pred, zero_division=0)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    sensitivity = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    specificity = tn / (tn + fp) if (tn + fp) > 0 else 0.0

    try:
        fpr, tpr, _ = roc_curve(y_true, scores)
        eer = brentq(lambda x: 1.0 - x - interp1d(fpr, tpr)(x), 0.0, 1.0)
    except Exception:
        eer = np.nan

    return {
        "F1": f1,
        "EER": eer,
        "Sensitivity": sensitivity,
        "Specificity": specificity,
        "y_pred_map": {k: v["pred"] for k, v in records.items()},
    }


def paired_mcnemar_test(
    clean_pred_map: Dict[Tuple[str, int], int],
    perturb_pred_map: Dict[Tuple[str, int], int],
) -> Tuple[float, float]:
    """Run paired McNemar's test (exact when discordant pairs < 25) against clean."""
    shared_keys = set(clean_pred_map.keys()) & set(perturb_pred_map.keys())
    n00 = n01 = n10 = n11 = 0
    for key in shared_keys:
        true_lbl = key[1]
        clean_ok = clean_pred_map[key] == true_lbl
        perturb_ok = perturb_pred_map[key] == true_lbl
        if clean_ok and perturb_ok:
            n00 += 1
        elif clean_ok and not perturb_ok:
            n01 += 1
        elif not clean_ok and perturb_ok:
            n10 += 1
        else:
            n11 += 1

    use_exact = (n01 + n10) < 25
    result = mcnemar([[n00, n01], [n10, n11]], exact=use_exact, correction=True)
    return float(result.statistic), float(result.pvalue)


def apply_fdr_correction(
    df: pd.DataFrame,
    clean_folder: str = "clean",
    alpha: float = 0.05,
) -> pd.DataFrame:
    """Apply Benjamini-Hochberg FDR correction across all non-clean benchmark rows."""
    df["p_value_fdr"] = np.nan
    df["Significant? (Y/N)"] = "-"

    mask = (df["Condition"] != clean_folder) & df["p_value_raw"].notna()
    if mask.sum() > 0:
        raw_pvals = df.loc[mask, "p_value_raw"].astype(float).values
        reject, pvals_corrected, _, _ = multipletests(raw_pvals, alpha=alpha, method="fdr_bh")
        df.loc[mask, "p_value_fdr"] = pvals_corrected
        df.loc[mask, "Significant? (Y/N)"] = ["Y" if r else "N" for r in reject]
    return df


def run_benchmark(
    benchmark_dir: str,
    output_excel: str,
    clean_folder: str = "clean",
    model_id: str = DEFAULT_MODEL_ID,
    checkpoint_path: Optional[str] = None,
) -> pd.DataFrame:
    """Evaluate clean + all perturbation subdirectories and export Excel/CSV results."""
    configure_audio_backend()
    model, device = load_spectttra_model(model_id=model_id, checkpoint_path=checkpoint_path)

    clean_path = os.path.join(benchmark_dir, clean_folder)
    if not os.path.exists(clean_path):
        raise FileNotFoundError(f"Clean directory not found: {clean_path}")

    clean_records = evaluate_split(model, clean_path, device)
    clean_metrics = calculate_metrics(clean_records)

    results = [
        {
            "Condition": clean_folder,
            "F1": clean_metrics["F1"],
            "ΔF1": 0.0,
            "EER": clean_metrics["EER"],
            "ΔEER": 0.0,
            "Sensitivity": clean_metrics["Sensitivity"],
            "Specificity": clean_metrics["Specificity"],
            "McNemar_Stat": np.nan,
            "p_value_raw": np.nan,
        }
    ]

    perturb_dirs = sorted(
        d
        for d in os.listdir(benchmark_dir)
        if os.path.isdir(os.path.join(benchmark_dir, d))
        and not d.startswith(".")
        and d != clean_folder
    )

    for folder_name in perturb_dirs:
        records = evaluate_split(model, os.path.join(benchmark_dir, folder_name), device)
        if not records:
            continue

        metrics = calculate_metrics(records)
        stat, pval = paired_mcnemar_test(clean_metrics["y_pred_map"], metrics["y_pred_map"])

        results.append(
            {
                "Condition": folder_name,
                "F1": metrics["F1"],
                "ΔF1": metrics["F1"] - clean_metrics["F1"],
                "EER": metrics["EER"],
                "ΔEER": (
                    metrics["EER"] - clean_metrics["EER"]
                    if not (np.isnan(metrics["EER"]) or np.isnan(clean_metrics["EER"]))
                    else np.nan
                ),
                "Sensitivity": metrics["Sensitivity"],
                "Specificity": metrics["Specificity"],
                "McNemar_Stat": stat,
                "p_value_raw": pval,
            }
        )

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        gc.collect()

    df = apply_fdr_correction(pd.DataFrame(results), clean_folder=clean_folder)
    for col in ["F1", "ΔF1", "EER", "ΔEER", "Sensitivity", "Specificity"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").round(4)
    df["McNemar_Stat"] = pd.to_numeric(df["McNemar_Stat"], errors="coerce").round(3)

    os.makedirs(os.path.dirname(os.path.abspath(output_excel)), exist_ok=True)
    df.to_excel(output_excel, index=False)
    df.to_csv(output_excel.replace(".xlsx", ".csv"), index=False)
    return df


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark SpecTTTra across audio perturbations.")
    parser.add_argument("--benchmark-dir", required=True, help="Root folder of perturbation splits.")
    parser.add_argument("--output-excel", required=True, help="Destination .xlsx results path.")
    parser.add_argument("--clean-folder", default="clean", help="Name of clean baseline split.")
    parser.add_argument("--model-id", default=DEFAULT_MODEL_ID, help="Hugging Face model ID.")
    parser.add_argument("--checkpoint", default=None, help="Optional fine-tuned .pt state_dict.")
    args = parser.parse_args()

    df = run_benchmark(
        benchmark_dir=args.benchmark_dir,
        output_excel=args.output_excel,
        clean_folder=args.clean_folder,
        model_id=args.model_id,
        checkpoint_path=args.checkpoint,
    )
    print(df[["Condition", "F1", "ΔF1", "p_value_fdr", "Significant? (Y/N)"]])


if __name__ == "__main__":
    main()
