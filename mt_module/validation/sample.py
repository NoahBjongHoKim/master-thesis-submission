"""
Stratified sampling of the classified CRS dataset for annotation.

Allocation strategies
---------------------
Equal (default off):
    Draw N_MIN_PER_STRATUM items from every stratum, regardless of stratum size
    or variability.

Neyman-balanced (default on):
    Guarantees a minimum of n_min items per stratum, then distributes the
    remaining budget proportionally to Neyman weights (N_h * S_h):

        n_h_bal = n_min  +  (n_total - n_min * H) * W_h

    where W_h are the per-stratum Neyman weights computed from the pilot
    annotation set (see neyman_weights.py).

Usage
-----
    python -m mt_module.validation.sample [options]
    python mt_module/validation/sample.py [options]

Options
-------
    --use-neyman / --no-neyman
        Use Neyman-balanced allocation (default: USE_NEYMAN from config).
    --n-min N
        Minimum items guaranteed per stratum (default: N_MIN_PER_STRATUM from config).
    --n-total N
        Total sample budget across all strata (default: N_TOTAL from config).
    --append / --no-append
        Append to existing annotation file, or start fresh (default: APPEND_EXISTING).
    --seed N
        Random seed (default: RANDOM_SEED from config).

Re-run whenever you want to extend the annotation set. With --append (the
default), already-sampled items are never re-sampled or overwritten.
"""

import argparse
import hashlib
import os
import sys

import numpy as np
import pandas as pd

repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

from mt_module.pipeline import pipeline_utils
from mt_module.validation.config import (
    CLASSIFIED_FILE,
    STRATIFIED_ANNOTATION_FILE,
    LLM_PREDS_FILE,
    TEXT_COL,
    TEXT_HASH_COL,
    PRIMARY_SECTOR_COL,
    CHILD_COLS,
    N_MIN_PER_STRATUM,
    N_TOTAL,
    USE_NEYMAN,
    APPEND_EXISTING,
    RANDOM_SEED,
    ANN_PREFIX,
)
from mt_module.validation.neyman_weights import compute_neyman_weights


# ── Text hash creation ────────────────────────────────────────────────────────

def create_text_hash(row, cols):
    """Creates a stable SHA256 hash for a row's text columns."""
    text_to_hash = ""
    for col in cols:
        text_to_hash += str(row.get(col, "")) + "||"

    return hashlib.sha256(text_to_hash.encode('utf-8')).hexdigest()


# ── Section 1: Load & inspect ─────────────────────────────────────────────────

def load_and_inspect(classified_file: str) -> pd.DataFrame:
    df = pipeline_utils.read_data(classified_file)
    print(f"Loaded {len(df):,} rows from {classified_file}")
    print(f"Columns: {df.columns.tolist()}")

    # Create text_hash column if it doesn't exist
    if TEXT_HASH_COL not in df.columns:
        print(f"\n{TEXT_HASH_COL} column not found. Creating it from {TEXT_COL}...")
        df[TEXT_HASH_COL] = df.apply(
            lambda row: create_text_hash(row, [TEXT_COL]),
            axis=1
        )
        print(f"Created {TEXT_HASH_COL} column with {df[TEXT_HASH_COL].nunique():,} unique hashes")
    else:
        print(f"\n{TEXT_HASH_COL} column already exists with {df[TEXT_HASH_COL].nunique():,} unique hashes")

    available_children = [c for c in CHILD_COLS if c in df.columns]
    df["any_climate_linked"] = (df[available_children].sum(axis=1) > 0).astype(int)

    print("\n=== Primary sector distribution ===")
    print(df[PRIMARY_SECTOR_COL].value_counts())

    print("\n=== Overall climate-linked distribution ===")
    print(df["any_climate_linked"].value_counts())

    print("\n=== Per-child climate-link counts ===")
    print(df[available_children].sum().sort_values(ascending=False))

    print("\n=== Stratum sizes (primary_sector × any_climate_linked) ===")
    strata = (
        df.groupby([PRIMARY_SECTOR_COL, "any_climate_linked"])
        .size()
        .reset_index(name="count")
    )
    print(strata.to_string(index=False))

    return df


# ── Section 2: Compute per-stratum target sizes ───────────────────────────────

def compute_stratum_targets(
    df_pool: pd.DataFrame,
    n_min: int,
    n_total: int,
    use_neyman: bool,
    seed: int,
) -> pd.Series:
    """
    Return a Series indexed by (primary_sector, any_climate_linked) with the
    integer target sample size for each stratum, capped to the pool size.

    Equal strategy:   target = n_min  for every stratum.
    Neyman strategy:  target = n_min + (n_total - n_min*H) * W_h,
                      rounded to integers (largest-remainder method),
                      then capped to pool availability.
    """
    strata_keys = list(df_pool.groupby([PRIMARY_SECTOR_COL, "any_climate_linked"]).groups.keys())
    H = len(strata_keys)
    pool_sizes = df_pool.groupby([PRIMARY_SECTOR_COL, "any_climate_linked"]).size()

    if not use_neyman:
        targets = pd.Series({k: n_min for k in strata_keys}, name="target")
        targets = targets.clip(upper=pool_sizes).fillna(0).astype(int)
        return targets

    # ── Neyman-balanced allocation ────────────────────────────────────────────
    weights_df = compute_neyman_weights(verbose=False)
    weights_df = weights_df.set_index([PRIMARY_SECTOR_COL, "any_linked"])["W_h"]

    n_tilde = n_min * H           # total guaranteed minimum budget
    remainder = n_total - n_tilde  # budget to distribute proportionally

    if remainder < 0:
        print(
            f"WARNING: n_total ({n_total}) < n_min * H ({n_tilde}). "
            "Falling back to equal allocation with n_min per stratum."
        )
        targets = pd.Series({k: n_min for k in strata_keys}, name="target")
        targets = targets.clip(upper=pool_sizes).fillna(0).astype(int)
        return targets

    # Continuous allocations
    continuous = {}
    for (sector, linked) in strata_keys:
        w = weights_df.get((sector, linked), None)
        if w is None:
            # Stratum exists in pool but not in weights (no population data): use equal share
            w = 1.0 / H
        continuous[(sector, linked)] = n_min + remainder * float(w)

    # Largest-remainder rounding to preserve n_total exactly
    floors = {k: int(np.floor(v)) for k, v in continuous.items()}
    remainders_lr = {k: continuous[k] - floors[k] for k in continuous}
    allocated = sum(floors.values())
    shortfall = n_total - allocated

    # Distribute shortfall to strata with largest fractional remainders
    sorted_keys = sorted(remainders_lr, key=lambda k: remainders_lr[k], reverse=True)
    for i, k in enumerate(sorted_keys):
        if i < shortfall:
            floors[k] += 1

    targets = pd.Series(floors, name="target")

    # Cap each stratum to available pool size
    for k in targets.index:
        pool_avail = pool_sizes.get(k, 0)
        if targets[k] > pool_avail:
            targets[k] = pool_avail

    return targets.astype(int)


# ── Section 3: Incremental stratified sampling ────────────────────────────────

def incremental_sample(
    df: pd.DataFrame,
    n_min: int,
    n_total: int,
    use_neyman: bool,
    append: bool,
    seed: int,
    annotation_file: str = STRATIFIED_ANNOTATION_FILE,
) -> pd.DataFrame:
    """Return only the newly sampled rows (not yet in annotation_file)."""

    # Load existing hashes to exclude from pool
    if append and os.path.exists(annotation_file):
        existing_hashes = set(
            pd.read_csv(annotation_file, usecols=[TEXT_HASH_COL])[TEXT_HASH_COL]
        )
        print(f"\nExisting annotation file found: {len(existing_hashes)} items excluded from pool.")
    else:
        existing_hashes = set()
        if not append:
            print("\n--no-append: ignoring any existing annotation file, starting fresh.")
        else:
            print("\nNo existing annotation file found. Starting fresh.")

    df_pool = df[~df[TEXT_HASH_COL].isin(existing_hashes)].copy()
    print(f"Available pool: {len(df_pool):,} rows  (was {len(df):,} total)")

    strata_keys = list(df_pool.groupby([PRIMARY_SECTOR_COL, "any_climate_linked"]).groups.keys())
    if not strata_keys:
        print("\nPool exhausted — no new samples.")
        return pd.DataFrame()

    allocation = compute_stratum_targets(df_pool, n_min, n_total, use_neyman, seed)

    strategy = "Neyman-balanced" if use_neyman else "equal"
    print(f"\nAllocation strategy : {strategy}")
    print(f"n_min per stratum   : {n_min}")
    print(f"n_total budget      : {n_total}")
    print(f"Strata (H)          : {len(strata_keys)}")
    if use_neyman:
        print(f"ñ (= n_min × H)     : {n_min * len(strata_keys)}")

    samples = []
    for (sector, linked), group in df_pool.groupby([PRIMARY_SECTOR_COL, "any_climate_linked"]):
        target = allocation.get((sector, linked), n_min)
        n = min(len(group), target)
        if n == 0:
            continue
        s = group.sample(n=n, random_state=seed).copy()
        s["_stratum"] = f"{sector}_{'linked' if linked else 'not_linked'}"
        samples.append(s)
        label = "linked" if linked else "not_linked"
        print(f"  {sector} × {label}: target={target}, sampled={n} / {len(group)} available")

    if not samples:
        print("\nPool exhausted — no new samples.")
        return pd.DataFrame()

    df_new = pd.concat(samples).reset_index(drop=True)
    df_new = df_new.sample(frac=1, random_state=seed).reset_index(drop=True)
    print(f"\nNew samples this round : {len(df_new):,}")
    print(f"Cumulative total        : {len(existing_hashes) + len(df_new):,}")
    return df_new


# ── Section 4: Export annotation CSV ─────────────────────────────────────────

def _make_annotation_df(df: pd.DataFrame) -> pd.DataFrame:
    available_children = [c for c in CHILD_COLS if c in df.columns]
    ann = pd.DataFrame()
    ann[TEXT_HASH_COL] = df[TEXT_HASH_COL]
    ann[TEXT_COL] = df[TEXT_COL]
    ann[f"{ANN_PREFIX}primary_sector"] = ""
    for child in available_children:
        ann[f"{ANN_PREFIX}{child}"] = ""
    ann[f"{ANN_PREFIX}always_adaptation"] = ""
    ann[f"{ANN_PREFIX}notes"] = ""
    return ann


def export_annotation_csv(
    df_new: pd.DataFrame,
    append: bool,
    annotation_file: str = STRATIFIED_ANNOTATION_FILE,
    llm_preds_file: str = LLM_PREDS_FILE,
) -> None:
    if df_new.empty:
        print("No new samples to export.")
        return

    available_children = [c for c in CHILD_COLS if c in df_new.columns]
    os.makedirs(os.path.dirname(annotation_file), exist_ok=True)

    # Blind annotation CSV (shown to annotators)
    ann_new = _make_annotation_df(df_new)
    file_exists = os.path.exists(annotation_file)
    if append and file_exists:
        ann_new.to_csv(annotation_file, mode="a", header=False, index=False)
        print(f"Appended {len(ann_new):,} rows → {annotation_file}")
    else:
        ann_new.to_csv(annotation_file, index=False)
        print(f"{'Created' if not file_exists else 'Overwrote'} annotation CSV → {annotation_file}")

    # LLM predictions sidecar (hidden from annotators)
    pred_cols = [TEXT_HASH_COL, PRIMARY_SECTOR_COL] + available_children + ["any_climate_linked"]
    llm_new = df_new[[c for c in pred_cols if c in df_new.columns]].copy()
    llm_file_exists = os.path.exists(llm_preds_file)
    if append and llm_file_exists:
        llm_new.to_csv(llm_preds_file, mode="a", header=False, index=False)
        print(f"Appended LLM preds      → {llm_preds_file}")
    else:
        llm_new.to_csv(llm_preds_file, index=False)
        print(f"{'Created' if not llm_file_exists else 'Overwrote'} LLM preds file → {llm_preds_file}")

    print(f"\nAnnotation columns: {ann_new.columns.tolist()}")
    print(f"\nKEEP THE LLM PREDS FILE HIDDEN FROM ANNOTATORS: {llm_preds_file}")


# ── Annotation guidelines ─────────────────────────────────────────────────────

ANNOTATION_GUIDELINES = """
╔══════════════════════════════════════════════════════════════════════════════╗
║                        ANNOTATION GUIDELINES                               ║
╚══════════════════════════════════════════════════════════════════════════════╝

For each project description ALL fields require a forced binary choice.
Genuine ambiguity is captured through inter-annotator disagreement (IAA),
not by an "uncertain" option.

1. ann_primary_sector
   Which ND-GAIN sector best describes the PRIMARY focus?
   Options: food | water | health | ecosystem | human_habitat | infrastructure | other
   → Pick the single best fit. If genuinely cross-sectoral, pick the dominant one.

2. ann_food … ann_other
   Does this project reduce climate vulnerability in that sector?
   Values: 1 (yes, climate adaptation-relevant) | 0 (no)
   → Multiple sectors can be 1. Commit to your best judgement; use ann_notes for
     borderline cases.

3. ann_always_adaptation
   Taking everything into account, is this project climate adaptation-relevant?
   Values: 1 (yes) | 0 (no)

4. ann_notes
   Free text for borderline reasoning. Express uncertainty here, not by leaving
   other columns blank.

IAA: If using two annotators, annotate a 10–20 % overlap subsample independently
before reconciling. Low agreement is a valid result — it signals genuinely
ambiguous cases and should be reported.
"""


# ── CLI ───────────────────────────────────────────────────────────────────────

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Stratified sampling for annotation (equal or Neyman-balanced)."
    )
    neyman_group = parser.add_mutually_exclusive_group()
    neyman_group.add_argument(
        "--use-neyman", dest="use_neyman", action="store_true", default=None,
        help="Use Neyman-balanced allocation (overrides config).",
    )
    neyman_group.add_argument(
        "--no-neyman", dest="use_neyman", action="store_false",
        help="Use equal per-stratum allocation (overrides config).",
    )
    parser.add_argument(
        "--n-min", type=int, default=None, metavar="N",
        help=f"Minimum items guaranteed per stratum (default: {N_MIN_PER_STRATUM}).",
    )
    parser.add_argument(
        "--n-total", type=int, default=None, metavar="N",
        help=f"Total sample budget (default: {N_TOTAL}). Ignored with --no-neyman.",
    )
    append_group = parser.add_mutually_exclusive_group()
    append_group.add_argument(
        "--append", dest="append", action="store_true", default=None,
        help="Append to existing annotation file (overrides config).",
    )
    append_group.add_argument(
        "--no-append", dest="append", action="store_false",
        help="Overwrite / start fresh (overrides config).",
    )
    parser.add_argument(
        "--seed", type=int, default=RANDOM_SEED, metavar="N",
        help=f"Random seed (default: {RANDOM_SEED}).",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    use_neyman = USE_NEYMAN if args.use_neyman is None else args.use_neyman
    n_min      = N_MIN_PER_STRATUM if args.n_min is None else args.n_min
    n_total    = N_TOTAL if args.n_total is None else args.n_total
    append     = APPEND_EXISTING if args.append is None else args.append
    seed       = args.seed

    df = load_and_inspect(CLASSIFIED_FILE)
    df_new = incremental_sample(
        df,
        n_min=n_min,
        n_total=n_total,
        use_neyman=use_neyman,
        append=append,
        seed=seed,
    )
    export_annotation_csv(df_new, append=append)
    print(ANNOTATION_GUIDELINES)


if __name__ == "__main__":
    main()
