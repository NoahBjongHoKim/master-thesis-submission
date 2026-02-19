"""
Compute Neyman allocation weights for stratified sampling.

Strata definition: primary_sector × any_linked  (the human-annotated "linked" flag).

Inputs
------
- Pilot annotation CSV  (even_stratified_annotation.csv)
    Contains ann_* columns; any_linked is derived as:
    any_linked = 1 if any ann_<child> == 1, else 0.
- Pilot LLM-predictions sidecar (even_stratified_annotation_llm_preds.csv)
    Provides primary_sector (and any_climate_linked) per text_hash.
- Population CSV  (CRS-adaptation-testset_classified_FINAL.csv)
    Used to get Nh — the total population count per stratum.

Outputs
-------
DataFrame with columns:
    stratum, primary_sector, any_linked,
    N_h      – population size
    n_h_pilot – pilot sample size in stratum
    p_h      – estimated proportion linked in stratum (from pilot)
    S_h      – Bernoulli SD = sqrt(p_h * (1 - p_h))
    NhSh     – N_h * S_h
    W_h      – Neyman weight = NhSh / sum(NhSh)
    n_h_neyman – Neyman-optimal allocation for a budget of n (illustrative, n=100)

Usage
-----
    python -m mt_module.validation.neyman_weights
    # or
    python mt_module/validation/neyman_weights.py
"""

import os
import sys

import numpy as np
import pandas as pd

repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

from mt_module.validation.config import (
    CLASSIFIED_FILE,
    PILOT_ANNOTATION_FILE,
    PILOT_LLM_PREDS_FILE,
    CHILD_COLS,
    TEXT_HASH_COL,
    PRIMARY_SECTOR_COL,
    ANN_PREFIX,
)


# ── helpers ───────────────────────────────────────────────────────────────────

def _bernoulli_sd(p: float) -> float:
    """sqrt(p*(1-p)), clamped so p=0 or p=1 don't collapse to 0."""
    p = float(np.clip(p, 1e-6, 1 - 1e-6))
    return float(np.sqrt(p * (1 - p)))


# ── core function ─────────────────────────────────────────────────────────────

def compute_neyman_weights(
    pilot_annotation_file: str = PILOT_ANNOTATION_FILE,
    pilot_llm_preds_file: str = PILOT_LLM_PREDS_FILE,
    classified_file: str = CLASSIFIED_FILE,
    child_cols: list = None,
    verbose: bool = True,
) -> pd.DataFrame:
    """
    Compute per-stratum Neyman allocation weights.

    Parameters
    ----------
    pilot_annotation_file : path to the annotated pilot CSV (ann_* columns).
    pilot_llm_preds_file  : path to the LLM-predictions sidecar (primary_sector).
    classified_file       : path to the full classified population CSV.
    child_cols            : list of child-sector column names; defaults to CHILD_COLS.
    verbose               : print summary table when True.

    Returns
    -------
    pd.DataFrame with one row per stratum and columns:
        stratum, primary_sector, any_linked,
        N_h, n_h_pilot, p_h, S_h, NhSh, W_h
    """
    if child_cols is None:
        child_cols = CHILD_COLS

    # ── 1. Load pilot annotation ──────────────────────────────────────────────
    ann = pd.read_csv(pilot_annotation_file, dtype=str)

    # Identify annotation child columns present in this file
    ann_child_cols = [f"{ANN_PREFIX}{c}" for c in child_cols if f"{ANN_PREFIX}{c}" in ann.columns]

    # Convert to numeric (empty string → 0)
    for col in ann_child_cols:
        ann[col] = pd.to_numeric(ann[col], errors="coerce").fillna(0).astype(int)

    # Derive any_linked from human annotations
    ann["any_linked"] = (ann[ann_child_cols].sum(axis=1) > 0).astype(int)

    pilot_ann = ann[[TEXT_HASH_COL, "any_linked"]].copy()

    # ── 2. Load pilot LLM preds (provides primary_sector per hash) ────────────
    preds = pd.read_csv(pilot_llm_preds_file, dtype={TEXT_HASH_COL: str})
    pilot = pilot_ann.merge(preds[[TEXT_HASH_COL, PRIMARY_SECTOR_COL]], on=TEXT_HASH_COL, how="inner")

    if verbose:
        print(f"Pilot rows matched: {len(pilot)} / {len(pilot_ann)}")
        print("\nPilot stratum counts (primary_sector × any_linked):")
        print(pilot.groupby([PRIMARY_SECTOR_COL, "any_linked"]).size().to_string())

    # ── 3. Pilot statistics per stratum: n_pilot, p_h, S_h ───────────────────
    pilot_stats = (
        pilot
        .groupby([PRIMARY_SECTOR_COL, "any_linked"])
        .agg(n_h_pilot=("any_linked", "count"), sum_linked=("any_linked", "sum"))
        .reset_index()
    )
    pilot_stats["p_h"] = pilot_stats["sum_linked"] / pilot_stats["n_h_pilot"]
    pilot_stats["S_h"] = pilot_stats["p_h"].apply(_bernoulli_sd)

    # ── 4. Population sizes Nh from the full classified dataset ───────────────
    pop = pd.read_csv(classified_file)

    available_children = [c for c in child_cols if c in pop.columns]
    pop["any_climate_linked"] = (pop[available_children].sum(axis=1) > 0).astype(int)

    pop_strata = (
        pop
        .groupby([PRIMARY_SECTOR_COL, "any_climate_linked"])
        .size()
        .reset_index(name="N_h")
        .rename(columns={"any_climate_linked": "any_linked"})
    )

    # ── 5. Join pilot stats with population sizes ─────────────────────────────
    result = pop_strata.merge(pilot_stats, on=[PRIMARY_SECTOR_COL, "any_linked"], how="left")

    # Strata in population that have no pilot observations get S_h from p_h=0.5
    # (maximum-variance prior — conservative choice)
    missing_mask = result["S_h"].isna()
    if missing_mask.any():
        missing = result.loc[missing_mask, [PRIMARY_SECTOR_COL, "any_linked"]].values.tolist()
        if verbose:
            print(f"\nWARNING: {missing_mask.sum()} population strata have no pilot data.")
            print(f"  Strata: {missing}")
            print("  Using S_h = 0.5 (maximum-variance prior) for these.")
        result.loc[missing_mask, "p_h"] = 0.5
        result.loc[missing_mask, "S_h"] = _bernoulli_sd(0.5)
        result.loc[missing_mask, "n_h_pilot"] = 0
        result.loc[missing_mask, "sum_linked"] = 0

    # ── 6. Neyman weights W_h = N_h * S_h / sum(N_h' * S_h') ────────────────
    result["NhSh"] = result["N_h"] * result["S_h"]
    total_NhSh = result["NhSh"].sum()
    result["W_h"] = result["NhSh"] / total_NhSh

    # Stratum label for convenience
    result["stratum"] = result.apply(
        lambda r: f"{r[PRIMARY_SECTOR_COL]}_{'linked' if r['any_linked'] else 'not_linked'}",
        axis=1,
    )

    # Tidy column order
    result = result[
        ["stratum", PRIMARY_SECTOR_COL, "any_linked",
         "N_h", "n_h_pilot", "p_h", "S_h", "NhSh", "W_h"]
    ].reset_index(drop=True)

    if verbose:
        print("\n=== Neyman weights ===")
        pd.set_option("display.float_format", "{:.4f}".format)
        print(result.to_string(index=False))
        print(f"\nSum of W_h: {result['W_h'].sum():.6f}  (should be 1.0)")

    return result


# ── CLI entry point ────────────────────────────────────────────────────────────

if __name__ == "__main__":
    weights = compute_neyman_weights(verbose=True)
