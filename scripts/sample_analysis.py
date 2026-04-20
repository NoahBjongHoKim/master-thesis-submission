"""
Sample analysis script: draws random text samples and prints sector distributions
for specific donor/recipient filter sets from CRS_2023_main.parquet.
"""

import random
from pathlib import Path

import polars as pl

DATA_PATH = Path(
    "/Users/noahkim/Library/Mobile Documents/com~apple~CloudDocs/Documents/"
    "Studium/Master_Thesis/mt-repository/data/processed/CRS_2023_main.parquet"
)
OUTPUT_DIR = Path(
    "/Users/noahkim/Library/Mobile Documents/com~apple~CloudDocs/Documents/"
    "Studium/Master_Thesis/mt-repository/data/samples"
)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

SECTOR_COLS = ["food", "water", "health", "ecosystem", "human_habitat", "infrastructure", "other", "general"]
SAMPLE_SIZE = 50
RANDOM_SEED = 42

# ---------------------------------------------------------------------------
# Filter sets
# Each entry: (label, filter_column, filter_value, bi_multi_exclude, climate_adaptation_values, any_climate_link)
# climate_adaptation_values: list of accepted values (None-safe)
# any_climate_link: int or None (None means accept blank/null)
# ---------------------------------------------------------------------------

FILTER_SETS = [
    # Donor sets
    {
        "label": "Japan_donor_CA0orBlank_ACL1",
        "filter_col": "DonorName",
        "filter_val": "Japan",
        "bi_multi_exclude": 4,
        "climate_adaptation_include": [0, None],   # 0 or Blank
        "any_climate_link": 1,
    },
    {
        "label": "SaudiArabia_donor_CA0orBlank_ACL1",
        "filter_col": "DonorName",
        "filter_val": "Saudi Arabia",
        "bi_multi_exclude": 4,
        "climate_adaptation_include": [0, None],
        "any_climate_link": 1,
    },
    {
        "label": "Germany_donor_CA1or2_ACL0",
        "filter_col": "DonorName",
        "filter_val": "Germany",
        "bi_multi_exclude": 4,
        "climate_adaptation_include": [1, 2],
        "any_climate_link": 0,
    },
    {
        "label": "France_donor_CA1or2_ACL0",
        "filter_col": "DonorName",
        "filter_val": "France",
        "bi_multi_exclude": 4,
        "climate_adaptation_include": [1, 2],
        "any_climate_link": 0,
    },
    # Recipient sets
    {
        "label": "India_recipient_CA0orBlank_ACL1",
        "filter_col": "RecipientName",
        "filter_val": "India",
        "bi_multi_exclude": 4,
        "climate_adaptation_include": [0, None],
        "any_climate_link": 1,
    },
    {
        "label": "Indonesia_recipient_CA1or2_ACL0",
        "filter_col": "RecipientName",
        "filter_val": "Indonesia",
        "bi_multi_exclude": 4,
        "climate_adaptation_include": [1, 2],
        "any_climate_link": 0,
    },
    {
        "label": "Bangladesh_recipient_CA1or2_ACL0",
        "filter_col": "RecipientName",
        "filter_val": "Bangladesh",
        "bi_multi_exclude": 4,
        "climate_adaptation_include": [1, 2],
        "any_climate_link": 0,
    },
]


def apply_filters(df: pl.DataFrame, fs: dict) -> pl.DataFrame:
    # Filter on donor/recipient name
    filtered = df.filter(pl.col(fs["filter_col"]) == fs["filter_val"])

    # Exclude Bi_Multi == 4
    if "Bi_Multi" in filtered.columns:
        filtered = filtered.filter(pl.col("Bi_Multi") != fs["bi_multi_exclude"])

    # ClimateAdaptation filter
    ca_vals = fs["climate_adaptation_include"]
    if "ClimateAdaptation" in filtered.columns:
        non_null_vals = [v for v in ca_vals if v is not None]
        include_null = None in ca_vals

        if include_null and non_null_vals:
            filtered = filtered.filter(
                pl.col("ClimateAdaptation").is_null() |
                pl.col("ClimateAdaptation").is_in(non_null_vals)
            )
        elif include_null:
            filtered = filtered.filter(pl.col("ClimateAdaptation").is_null())
        else:
            filtered = filtered.filter(pl.col("ClimateAdaptation").is_in(non_null_vals))

    # any_climate_link filter
    acl = fs["any_climate_link"]
    if "any_climate_link" in filtered.columns:
        filtered = filtered.filter(pl.col("any_climate_link") == acl)

    return filtered


def print_sector_distribution(df: pl.DataFrame, label: str) -> None:
    present = [c for c in SECTOR_COLS if c in df.columns]
    total = len(df)
    print(f"\n  Sector flag distribution (n={total}):")
    for col in present:
        count = df.filter(pl.col(col) == 1).height
        pct = 100 * count / total if total > 0 else 0
        print(f"    {col:<18}: {count:>5}  ({pct:.1f}%)")


def process_set(df: pl.DataFrame, fs: dict) -> None:
    label = fs["label"]
    print(f"\n{'='*60}")
    print(f"  {label}")
    print(f"{'='*60}")

    filtered = apply_filters(df, fs)
    n = len(filtered)
    print(f"  Rows after filtering: {n}")

    if n == 0:
        print("  WARNING: No rows matched this filter set — skipping.")
        return

    # Sector distribution
    print_sector_distribution(filtered, label)

    # Random sample
    if "text" not in filtered.columns:
        print("  WARNING: 'text' column not found — skipping sample output.")
        return

    # Drop rows where text is null
    text_df = filtered.filter(pl.col("text").is_not_null())
    n_text = len(text_df)
    sample_n = min(SAMPLE_SIZE, n_text)

    random.seed(RANDOM_SEED)
    indices = random.sample(range(n_text), sample_n)
    texts = text_df["text"].to_list()
    sample_texts = [texts[i] for i in sorted(indices)]

    out_file = OUTPUT_DIR / f"{label}_sample.txt"
    with open(out_file, "w", encoding="utf-8") as f:
        f.write(f"Filter set: {label}\n")
        f.write(f"Total rows after filtering: {n}\n")
        f.write(f"Rows with text: {n_text}\n")
        f.write(f"Sample size: {sample_n}\n")
        f.write("=" * 60 + "\n\n")
        for i, text in enumerate(sample_texts, 1):
            f.write(f"--- Entry {i} ---\n")
            f.write(str(text).strip())
            f.write("\n\n")

    print(f"  Sample written to: {out_file}")


def main():
    print(f"Loading data from:\n  {DATA_PATH}\n")
    df = pl.read_parquet(DATA_PATH)
    print(f"Loaded {len(df):,} rows, {len(df.columns)} columns.")
    print(f"Columns: {df.columns}\n")

    for fs in FILTER_SETS:
        process_set(df, fs)

    print(f"\n\nAll samples written to: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
