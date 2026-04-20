"""
validation_sets.py

Creates two validation subsets from CRS_2023_main.parquet:

1. stratified_validation_set.csv  (~80 rows)
   Stratified sample ensuring >= 10 positives per sector.
   Sectors are used only for stratification; ann_ columns are empty for annotation.

2. population_validation_set.csv  (60 rows)
   Random sample of 60 projects from the original (non-deduplicated) dataset.
   Reports how many of those have at least one sector flag == 1.

Output columns: text_hash, text, ann_food, ann_water, ann_health,
                ann_ecosystem, ann_human_habitat, ann_infrastructure,
                ann_general, ann_other
"""

import hashlib
import os
import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE_FILE = os.path.join(BASE_DIR, "data", "processed", "CRS_2023_main.parquet")
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "processed", "validation")

STRATIFIED_OUT = os.path.join(OUTPUT_DIR, "stratified_validation_set.csv")
POPULATION_OUT = os.path.join(OUTPUT_DIR, "population_validation_set.csv")

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
SECTORS = ["food", "water", "health", "ecosystem", "human_habitat", "infrastructure", "general", "other"]
ANN_COLS = [f"ann_{s}" for s in SECTORS]

STRATIFIED_TARGET = 80
MIN_POSITIVES_PER_SECTOR = 10

POPULATION_SIZE = 60

RANDOM_SEED = 42


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def create_text_hash(row, cols):
    """SHA256 hash matching the pipeline's deduplicate.py implementation."""
    text_to_hash = ""
    for col in cols:
        text_to_hash += str(row.get(col, "")) + "||"
    return hashlib.sha256(text_to_hash.encode("utf-8")).hexdigest()


def build_output(df_subset):
    """Return DataFrame with only text_hash, text, and empty ann_ columns."""
    out = df_subset[["text_hash", "text"]].copy().reset_index(drop=True)
    for col in ANN_COLS:
        out[col] = np.nan
    return out


# ---------------------------------------------------------------------------
# Set 1: Stratified sample (deduplicated)
# ---------------------------------------------------------------------------

def make_stratified_set(df, rng):
    """
    Stratified sample with >= MIN_POSITIVES_PER_SECTOR positives per sector.
    Fills the remaining budget with random rows from the classified == 1 pool.
    Works on the deduplicated dataset.
    """
    selected_indices = set()

    # Step 1: Guarantee MIN_POSITIVES_PER_SECTOR per sector
    for sector in SECTORS:
        positives = df[df[sector] == 1].index.tolist()
        if len(positives) < MIN_POSITIVES_PER_SECTOR:
            print(f"  WARNING: sector '{sector}' has only {len(positives)} positives (need {MIN_POSITIVES_PER_SECTOR})")
            selected_indices.update(positives)
        else:
            chosen = rng.choice(positives, size=MIN_POSITIVES_PER_SECTOR, replace=False)
            selected_indices.update(chosen.tolist())

    print(f"  After sector guarantees: {len(selected_indices)} unique rows")

    # Step 2: Fill remaining budget with random rows from the full population
    budget_left = STRATIFIED_TARGET - len(selected_indices)
    if budget_left > 0:
        remaining_pool = df.index.difference(list(selected_indices)).tolist()
        if remaining_pool:
            n_fill = min(budget_left, len(remaining_pool))
            fill_idx = rng.choice(remaining_pool, size=n_fill, replace=False)
            selected_indices.update(fill_idx.tolist())
            print(f"  Filled {n_fill} more rows from full population pool")

    return df.loc[list(selected_indices)]


# ---------------------------------------------------------------------------
# Set 2: Population sample (original, non-deduplicated)
# ---------------------------------------------------------------------------

def make_population_set(df_original, rng):
    """
    Randomly sample POPULATION_SIZE rows from the original dataset.
    Reports how many have at least one sector flag == 1.
    """
    sample = df_original.sample(n=POPULATION_SIZE, random_state=int(rng.integers(0, 2**31)))
    any_flagged = (sample[SECTORS].max(axis=1) == 1).sum()
    print(f"  Of {POPULATION_SIZE} random projects, {any_flagged} have at least one sector flag == 1")
    return sample


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    rng = np.random.default_rng(RANDOM_SEED)

    print(f"Loading {SOURCE_FILE} ...")
    df_original = pd.read_parquet(SOURCE_FILE)
    print(f"Loaded {len(df_original):,} rows")

    # Compute text_hash on original
    print("Computing text_hash ...")
    df_original["text_hash"] = df_original.apply(
        lambda row: create_text_hash(row, ["text"]), axis=1
    )

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # --- Stratified set (deduplicated) ---
    print("\n--- Building stratified validation set ---")
    df_dedup = df_original.drop_duplicates(subset="text_hash").reset_index(drop=True)
    print(f"{len(df_dedup):,} rows after deduplication")

    strat_df = make_stratified_set(df_dedup, rng)
    strat_out = build_output(strat_df)
    strat_out.to_csv(STRATIFIED_OUT, index=False)
    print(f"Saved {len(strat_out)} rows -> {STRATIFIED_OUT}")

    print("  Sector coverage (positives in source data):")
    for sector in SECTORS:
        n_pos = strat_df[sector].sum()
        print(f"    {sector}: {int(n_pos)}")

    # --- Population set (original) ---
    print("\n--- Building population validation set ---")
    pop_df = make_population_set(df_original, rng)
    pop_out = build_output(pop_df)
    pop_out.to_csv(POPULATION_OUT, index=False)
    print(f"Saved {len(pop_out)} rows -> {POPULATION_OUT}")

    print("  Sector coverage (positives in source data):")
    for sector in SECTORS:
        n_pos = pop_df[sector].sum()
        print(f"    {sector}: {int(n_pos)}")

    # Check overlap
    overlap = set(strat_out["text_hash"]) & set(pop_out["text_hash"])
    print(f"\nOverlap between sets: {len(overlap)} rows")


if __name__ == "__main__":
    main()
