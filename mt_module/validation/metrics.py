"""
Section 5: Extended metrics on the evaluation-ready file.

Computes:
  - Primary sector accuracy and macro-F1
  - Per-child binary precision / recall / F1 / AUC-ROC
  - Multilabel Hamming loss across all child columns
  - End-to-end overall adaptation F1 (any_climate_linked vs true_overall_adaptation)

Prerequisites:
    pip install scikit-learn

Usage:
    # Run prepare_eval.py first to produce EVAL_READY_FILE, then:
    python -m mt_module.validation.metrics
"""

import os
import sys

import numpy as np
import pandas as pd

repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

from mt_module.pipeline import pipeline_utils
from mt_module.validation.config import (
    EVAL_READY_FILE,
    PRIMARY_SECTOR_COL,
    CHILD_COLS,
)


def _import_sklearn():
    try:
        from sklearn.metrics import (
            hamming_loss, roc_auc_score, f1_score,
            precision_score, recall_score, accuracy_score,
        )
        return hamming_loss, roc_auc_score, f1_score, precision_score, recall_score, accuracy_score
    except ImportError:
        print("scikit-learn is required: pip install scikit-learn")
        sys.exit(1)


# ── Primary sector ────────────────────────────────────────────────────────────

def primary_sector_metrics(df: pd.DataFrame) -> None:
    _, _, f1_score, _, _, accuracy_score = _import_sklearn()

    mask = df["true_primary_sector"].notna() & df[PRIMARY_SECTOR_COL].notna()
    n = mask.sum()
    if n == 0:
        print("Primary sector metrics: no annotated rows.")
        return

    y_true = df.loc[mask, "true_primary_sector"].str.strip().str.lower()
    y_pred = df.loc[mask, PRIMARY_SECTOR_COL].str.strip().str.lower()

    acc = accuracy_score(y_true, y_pred)
    f1 = f1_score(y_true, y_pred, average="macro", zero_division=0)

    print("=== Primary sector ===")
    print(f"  Accuracy : {acc:.3f}  (n={n})")
    print(f"  Macro-F1 : {f1:.3f}")


# ── Per-child binary metrics ──────────────────────────────────────────────────

def per_child_metrics(df: pd.DataFrame) -> pd.DataFrame:
    hamming_loss, roc_auc_score, f1_score, precision_score, recall_score, _ = _import_sklearn()

    available_children = [c for c in CHILD_COLS if c in df.columns]
    rows = []

    for child in available_children:
        true_col = f"true_{child}"
        if true_col not in df.columns:
            continue

        mask = df[true_col].notna()
        if mask.sum() < 5:
            print(f"  {child}: skipped (n={mask.sum()} < 5)")
            continue

        yt = df.loc[mask, true_col].astype(int)
        yp = df.loc[mask, child].fillna(0).astype(int)

        p = precision_score(yt, yp, zero_division=0)
        r = recall_score(yt, yp, zero_division=0)
        f1 = f1_score(yt, yp, zero_division=0)

        try:
            auc = roc_auc_score(yt, yp) if yt.nunique() > 1 else float("nan")
        except Exception:
            auc = float("nan")

        rows.append({
            "child": child,
            "n_annotated": int(mask.sum()),
            "n_positive_true": int(yt.sum()),
            "n_positive_pred": int(yp.sum()),
            "precision": round(p, 3),
            "recall": round(r, 3),
            "f1": round(f1, 3),
            "auc_roc": round(auc, 3) if not np.isnan(auc) else "—",
        })

    results = pd.DataFrame(rows)
    print("\n=== Per-child binary metrics ===")
    print(results.to_string(index=False))
    return results


# ── Hamming loss ──────────────────────────────────────────────────────────────

def hamming_loss_multilabel(df: pd.DataFrame) -> None:
    hamming_loss, *_ = _import_sklearn()

    available_children = [c for c in CHILD_COLS if c in df.columns]
    true_cols = [f"true_{c}" for c in available_children if f"true_{c}" in df.columns]
    pred_cols = [c for c in available_children if f"true_{c}" in df.columns]  # aligned

    mask = df[true_cols].notna().all(axis=1)
    if mask.sum() == 0:
        print("\nHamming loss: no fully-annotated rows.")
        return

    Y_true = df.loc[mask, true_cols].fillna(0).astype(int).values
    Y_pred = df.loc[mask, pred_cols].fillna(0).astype(int).values
    hl = hamming_loss(Y_true, Y_pred)

    print(f"\n=== Hamming loss (sector assignment, multilabel) ===")
    print(f"  {hl:.4f}  (0 = perfect, 1 = all labels wrong, n={mask.sum()})")


# ── End-to-end adaptation ─────────────────────────────────────────────────────

def end_to_end_metrics(df: pd.DataFrame) -> None:
    _, _, f1_score, precision_score, recall_score, _ = _import_sklearn()

    if "true_overall_adaptation" not in df.columns or "any_climate_linked" not in df.columns:
        print("\nEnd-to-end metrics: required columns missing.")
        return

    mask = df["true_overall_adaptation"].notna()
    if mask.sum() == 0:
        print("\nEnd-to-end metrics: no annotated rows.")
        return

    yt = df.loc[mask, "true_overall_adaptation"].astype(int)
    yp = df.loc[mask, "any_climate_linked"].fillna(0).astype(int)

    p = precision_score(yt, yp, zero_division=0)
    r = recall_score(yt, yp, zero_division=0)
    f1 = f1_score(yt, yp, zero_division=0)

    print("\n=== End-to-end adaptation classification ===")
    print(f"  Precision : {p:.3f}")
    print(f"  Recall    : {r:.3f}")
    print(f"  F1        : {f1:.3f}")
    print(f"  n={mask.sum()}  (positive={yt.sum()})")


# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    if not os.path.exists(EVAL_READY_FILE):
        print(f"Eval-ready file not found: {EVAL_READY_FILE}")
        print("Run prepare_eval.py first.")
        sys.exit(1)

    df = pipeline_utils.read_data(EVAL_READY_FILE)
    print(f"Loaded {len(df):,} rows from {EVAL_READY_FILE}\n")

    primary_sector_metrics(df)
    per_child_metrics(df)
    hamming_loss_multilabel(df)
    end_to_end_metrics(df)


if __name__ == "__main__":
    main()
