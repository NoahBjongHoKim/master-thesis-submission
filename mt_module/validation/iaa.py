"""
Inter-annotator agreement (IAA) — Section 4a.

Computes Cohen's Kappa (overall adaptation + per-child binary labels) and
Krippendorff's Alpha (primary sector, nominal) from an overlap subsample
annotated by two independent annotators.

Prerequisites:
    pip install scikit-learn krippendorff

Usage:
    # Edit RUN_IAA = True and ANNOTATOR2_FILE in config.py, then:
    python -m mt_module.validation.iaa
"""

import os
import sys

import numpy as np
import pandas as pd

repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

from mt_module.validation.config import (
    STRATIFIED_ANNOTATION_FILE,
    ANNOTATOR2_FILE,
    TEXT_HASH_COL,
    CHILD_COLS,
    SECTOR_VALUES,
    ANN_PREFIX,
    RUN_IAA,
)


def _load_imports():
    try:
        from sklearn.metrics import cohen_kappa_score
        import krippendorff
        return cohen_kappa_score, krippendorff
    except ImportError as e:
        print(f"Missing dependency: {e}")
        print("Install with: pip install scikit-learn krippendorff")
        sys.exit(1)


def compute_iaa(ann1_file: str, ann2_file: str) -> None:
    cohen_kappa_score, krippendorff = _load_imports()

    if not os.path.exists(ann1_file):
        print(f"Annotator-1 file not found: {ann1_file}")
        sys.exit(1)
    if not os.path.exists(ann2_file):
        print(f"Annotator-2 file not found: {ann2_file}")
        sys.exit(1)

    df1 = pd.read_csv(ann1_file)
    df2 = pd.read_csv(ann2_file)

    overlap = df1.merge(df2, on=TEXT_HASH_COL, suffixes=("_a1", "_a2"))
    print(f"Overlap rows for IAA: {len(overlap):,}")
    if len(overlap) < 10:
        print("WARNING: fewer than 10 overlap rows — IAA estimates will be unreliable.")

    # ── Cohen's Kappa: overall adaptation (binary) ────────────────────────────
    col_ov = f"{ANN_PREFIX}always_adaptation"
    y1 = pd.to_numeric(overlap[f"{col_ov}_a1"], errors="coerce")
    y2 = pd.to_numeric(overlap[f"{col_ov}_a2"], errors="coerce")
    mask = y1.notna() & y2.notna()
    if mask.sum() >= 2:
        kappa_ov = cohen_kappa_score(y1[mask].astype(int), y2[mask].astype(int))
        print(f"\nCohen's Kappa (always_adaptation): {kappa_ov:.3f}  (n={mask.sum()})")
    else:
        print(f"\nCohen's Kappa (always_adaptation): skipped (n={mask.sum()} < 2)")

    # ── Krippendorff's Alpha: primary sector (nominal) ────────────────────────
    col_ps = f"{ANN_PREFIX}primary_sector"
    sector_map = {s: i for i, s in enumerate(SECTOR_VALUES)}
    s1 = overlap[f"{col_ps}_a1"].map(sector_map)
    s2 = overlap[f"{col_ps}_a2"].map(sector_map)
    mask_s = s1.notna() & s2.notna()
    if mask_s.sum() >= 2:
        reliability_data = np.array([s1[mask_s].values, s2[mask_s].values], dtype=float)
        alpha = krippendorff.alpha(reliability_data=reliability_data, level_of_measurement="nominal")
        print(f"Krippendorff's Alpha (primary_sector): {alpha:.3f}  (n={mask_s.sum()})")
    else:
        print(f"Krippendorff's Alpha (primary_sector): skipped (n={mask_s.sum()} < 2)")

    # ── Cohen's Kappa: per-child binary ───────────────────────────────────────
    print("\nPer-child Cohen's Kappa:")
    available_children = [c for c in CHILD_COLS if f"{ANN_PREFIX}{c}_a1" in overlap.columns]
    for child in available_children:
        col = f"{ANN_PREFIX}{child}"
        c1 = pd.to_numeric(overlap[f"{col}_a1"], errors="coerce")
        c2 = pd.to_numeric(overlap[f"{col}_a2"], errors="coerce")
        mask_c = c1.notna() & c2.notna()
        if mask_c.sum() >= 10:
            k = cohen_kappa_score(c1[mask_c].astype(int), c2[mask_c].astype(int))
            print(f"  {child:<16}: {k:.3f}  (n={mask_c.sum()})")
        else:
            print(f"  {child:<16}: skipped  (n={mask_c.sum()} < 10)")


def main():
    if not RUN_IAA:
        print("IAA computation is disabled (RUN_IAA=False in config.py).")
        print("Set RUN_IAA=True and provide ANNOTATOR2_FILE to enable.")
        return
    compute_iaa(STRATIFIED_ANNOTATION_FILE, ANNOTATOR2_FILE)


if __name__ == "__main__":
    main()
