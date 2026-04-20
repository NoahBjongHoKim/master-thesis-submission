"""
aggregate_data.py
=================
Adds vulnerability-weighted columns to CRS_2023_main.parquet:

  1. any_climate_link  – 1 if at least one sector flag == 1, else 0
  2. w_<sector>        – sector_flag × ND-GAIN sector vulnerability score
                         for that country × year
                         Sectors: food, water, health, ecosystem,
                                  human_habitat, infrastructure, general, other
                         (general & other both use vulnerability/vulnerability.csv)
  3. adaptation_share  – Σ[T(s)·A(s)·V(s)] / N_touched
                         where N_touched = len(relevant_sectors)

ND-GAIN files used
------------------
  vulnerability/food.csv          → food
  vulnerability/water.csv         → water
  vulnerability/health.csv        → health
  vulnerability/ecosystems.csv    → ecosystem   (note: CRS col = "ecosystem")
  vulnerability/habitat.csv       → human_habitat
  vulnerability/infrastructure.csv→ infrastructure
  vulnerability/vulnerability.csv → general & other

Input  : data/processed/CRS_2023_main.parquet
Output : data/processed/CRS_2023_main.parquet  (overwritten in place)

Usage
-----
    python scripts/aggregate_data.py
"""

from pathlib import Path

import polars as pl

# ── Paths ──────────────────────────────────────────────────────────────────
PROJ_ROOT   = Path(__file__).resolve().parents[1]
MAIN_FILE   = PROJ_ROOT / "data/processed/CRS_2023_main.parquet"
VULN_DIR    = PROJ_ROOT / "data/external/nd_gain_countryindex_2025/resources/vulnerability"

# Mapping: CRS sector column  →  ND-GAIN CSV stem
SECTOR_VULN_FILE: dict[str, str] = {
    "food":           "food",
    "water":          "water",
    "health":         "health",
    "ecosystem":      "ecosystems",   # CRS col "ecosystem" → ecosystems.csv
    "human_habitat":  "habitat",
    "infrastructure": "infrastructure",
    "general":        "vulnerability",
    "other":          "vulnerability",
}

SECTOR_COLS = list(SECTOR_VULN_FILE.keys())


# ── Helpers ────────────────────────────────────────────────────────────────

def load_vuln_long(csv_path: Path) -> pl.DataFrame:
    """
    Read a wide ND-GAIN CSV (ISO3, Name, 1995..2023) and return a long
    DataFrame with columns: iso3 (str), year (i64), score (f64).
    """
    wide = pl.read_csv(csv_path, infer_schema_length=0)   # all strings first

    # year columns are the ones that look numeric
    year_cols = [c for c in wide.columns if c.isdigit()]

    long = wide.unpivot(
        on=year_cols,
        index=["ISO3"],
        variable_name="year",
        value_name="score",
    ).rename({"ISO3": "iso3"})

    long = long.with_columns([
        pl.col("year").cast(pl.Int64),
        pl.col("score").cast(pl.Float64),   # empty strings → null
    ])

    return long.select(["iso3", "year", "score"])


def build_lookup(sector: str) -> pl.DataFrame:
    """
    Return a DataFrame [iso3, year, <sector>_score] for the given sector.
    Multiple sectors may share the same CSV (general & other → vulnerability.csv),
    so we just rename the score column uniquely.
    """
    csv_path = VULN_DIR / f"{SECTOR_VULN_FILE[sector]}.csv"
    long = load_vuln_long(csv_path)
    return long.rename({"score": f"{sector}_score"})


# ── Main ───────────────────────────────────────────────────────────────────

def main() -> None:
    print(f"Reading {MAIN_FILE} …")
    df = pl.read_parquet(MAIN_FILE)
    print(f"  {df.shape[0]:,} rows × {df.shape[1]} columns")

    # Normalise key columns
    # ISO3 country code
    iso_col  = "DERecipientcode"
    year_col = "Year"

    # ── 1. any_climate_link ───────────────────────────────────────────────
    df = df.with_columns(
        pl.when(
            pl.any_horizontal(*[pl.col(c) == 1 for c in SECTOR_COLS])
        )
        .then(1)
        .otherwise(0)
        .cast(pl.Int8)
        .alias("any_climate_link")
    )
    n_flagged = df["any_climate_link"].sum()
    print(f"  any_climate_link=1 : {n_flagged:,} rows ({n_flagged/len(df)*100:.1f}%)")

    # ── 2. Load all vulnerability lookups & join ──────────────────────────
    # Build a single wide lookup: iso3, year, food_score, water_score, …
    print("  Loading ND-GAIN vulnerability files …")
    lookup = None
    for sector in SECTOR_COLS:
        tbl = build_lookup(sector)
        if lookup is None:
            lookup = tbl
        else:
            lookup = lookup.join(tbl, on=["iso3", "year"], how="outer_coalesce")

    # Join onto main df
    df = df.join(
        lookup.rename({"iso3": iso_col, "year": year_col}),
        on=[iso_col, year_col],
        how="left",
    )

    # ── 3. Weighted sector columns ────────────────────────────────────────
    w_cols = []
    for sector in SECTOR_COLS:
        w_col = f"w_{sector}"
        df = df.with_columns(
            (pl.col(sector).cast(pl.Float64) * pl.col(f"{sector}_score"))
            .alias(w_col)
        )
        w_cols.append(w_col)
        print(f"  {w_col} : non-null = {df[w_col].drop_nulls().len():,}")

    # Drop the intermediate _score columns (keep output clean)
    score_cols = [f"{s}_score" for s in SECTOR_COLS]
    df = df.drop(score_cols)

    # ── 4. adaptation_share = Σ[T(s)·A(s)·V(s)] / N_touched  ───────────────
    # N_touched = len(relevant_sectors); guard against division by zero
    df = df.with_columns(
        pl.when(pl.col("relevant_sectors").list.len() > 0)
        .then(
            pl.sum_horizontal(*[pl.col(c) for c in w_cols])
            / pl.col("relevant_sectors").list.len().cast(pl.Float64)
        )
        .otherwise(pl.lit(None))
        .alias("adaptation_share")
    )
    print(f"  adaptation_share > 0 : {(df['adaptation_share'] > 0).sum():,} rows")

    # ── Save ──────────────────────────────────────────────────────────────
    df.write_parquet(MAIN_FILE)
    print(f"\nSaved → {MAIN_FILE}")
    print(f"Final shape: {df.shape[0]:,} rows × {df.shape[1]} columns")
    print("New columns added:", ["any_climate_link"] + w_cols + ["adaptation_share"])


if __name__ == "__main__":
    main()
