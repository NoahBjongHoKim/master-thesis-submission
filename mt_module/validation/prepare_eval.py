"""
Section 4b: Merge completed annotations with hidden LLM predictions and
produce the evaluation-ready file for pipeline `mode: evaluate`.

Run this AFTER annotation is complete.

Convention used downstream by evaluation.py:
    true_<col>  — ground-truth (annotator) columns
    <col>       — LLM prediction columns (no prefix)

Usage:
    python -m mt_module.validation.prepare_eval
"""

import os
import sys

import pandas as pd

repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

from mt_module.pipeline import pipeline_utils
from mt_module.validation.config import (
    STRATIFIED_ANNOTATION_FILE,
    LLM_PREDS_FILE,
    EVAL_READY_FILE,
    TEXT_HASH_COL,
    CHILD_COLS,
    ANN_PREFIX,
)


def check_annotation_completeness(df: pd.DataFrame) -> None:
    primary_col = f"{ANN_PREFIX}primary_sector"
    adaptation_col = f"{ANN_PREFIX}always_adaptation"

    missing_primary = df[primary_col].isin(["", None]).sum() if primary_col in df.columns else "N/A"
    missing_overall = df[adaptation_col].isin(["", None]).sum() if adaptation_col in df.columns else "N/A"

    print(f"Rows with missing {primary_col}:    {missing_primary}")
    print(f"Rows with missing {adaptation_col}: {missing_overall}")

    if isinstance(missing_primary, int) and missing_primary > 0:
        print("WARNING: incomplete annotations — fix before computing metrics.")
    if isinstance(missing_overall, int) and missing_overall > 0:
        print("WARNING: incomplete annotations — fix before computing metrics.")

    print("\nLabel distribution (primary_sector):")
    if primary_col in df.columns:
        print(df[primary_col].value_counts().to_string())

    print("\nLabel distribution (always_adaptation):")
    if adaptation_col in df.columns:
        print(df[adaptation_col].value_counts().to_string())


def build_eval_file(annotation_file: str, llm_preds_file: str, output_file: str) -> pd.DataFrame:
    if not os.path.exists(annotation_file):
        print(f"Annotation file not found: {annotation_file}")
        sys.exit(1)
    if not os.path.exists(llm_preds_file):
        print(f"LLM predictions file not found: {llm_preds_file}")
        sys.exit(1)

    df_ann = pd.read_csv(annotation_file)
    df_preds = pd.read_csv(llm_preds_file)

    print(f"Loaded {len(df_ann):,} annotated rows")
    check_annotation_completeness(df_ann)

    df_eval = df_ann.merge(df_preds, on=TEXT_HASH_COL, how="inner")
    print(f"\nJoined rows (annotation ∩ LLM preds): {len(df_eval):,}")

    # Rename ann_* → true_* as expected by evaluation.py
    available_children = [c for c in CHILD_COLS if c in df_preds.columns]
    rename_map = {
        f"{ANN_PREFIX}primary_sector": "true_primary_sector",
        f"{ANN_PREFIX}always_adaptation": "true_overall_adaptation",
    }
    for child in available_children:
        rename_map[f"{ANN_PREFIX}{child}"] = f"true_{child}"

    df_eval = df_eval.rename(columns=rename_map)

    # Cast binary true columns to numeric; non-numeric → NaN
    binary_true_cols = [f"true_{c}" for c in available_children] + ["true_overall_adaptation"]
    for col in binary_true_cols:
        if col in df_eval.columns:
            df_eval[col] = pd.to_numeric(df_eval[col], errors="coerce")

    n_incomplete = df_eval[
        [c for c in binary_true_cols if c in df_eval.columns]
    ].isna().any(axis=1).sum()
    if n_incomplete > 0:
        print(
            f"WARNING: {n_incomplete} rows have non-numeric annotation values "
            "and will be excluded from binary metrics."
        )

    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    pipeline_utils.write_data(df_eval, output_file)
    print(f"\nEvaluation-ready file saved: {output_file}")
    print(f"Columns: {df_eval.columns.tolist()}")
    print(f"\nTo run pipeline evaluation, set:")
    print(f"  mode: evaluate")
    print(f"  input_file: {output_file}")

    return df_eval


def main():
    build_eval_file(STRATIFIED_ANNOTATION_FILE, LLM_PREDS_FILE, EVAL_READY_FILE)


if __name__ == "__main__":
    main()
