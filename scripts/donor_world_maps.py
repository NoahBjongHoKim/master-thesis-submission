#!/usr/bin/env python3
"""
World map visualizations: bilateral aid donor countries.

Produces two choropleth maps for bilateral (sovereign country) donors:
  1. Number of aid projects (a project counts when at least one sector is flagged).
  2. Total USD disbursement across flagged projects.

Multilateral institutions are excluded from these maps.
See scripts/multilateral_donor_split.py for the multilateral breakdown.

Scale can be set to "log" (default) or "linear" at the top of this file.

Usage:
    python scripts/donor_world_maps.py
    python scripts/donor_world_maps.py --dataset main_processed
    python scripts/donor_world_maps.py --output-dir reports/figures/maps
"""

import argparse

import matplotlib.pyplot as plt

from mt_module.analysis import DataLoader
from mt_module.config import FIGURES_DIR
from mt_module.viz.maps import (
    build_donor_counts,
    build_donor_disbursements,
    plot_donor_world_map,
)
from mt_module.viz.style import save_figure


# ── Options ───────────────────────────────────────────────────────────────────

# Set to "log" or "linear"
SCALE = "log"

SECTORS = [
    "health", "water", "food", "infrastructure",
    "human_habitat", "ecosystem", "other", "general",
]


# ── Main ──────────────────────────────────────────────────────────────────────

def main(dataset: str = "full_timeseries", output_dir=None):
    """Run bilateral donor world map analysis."""

    if output_dir is None:
        output_dir = FIGURES_DIR / "donor_maps"
    output_dir.mkdir(parents=True, exist_ok=True)

    # ========================================
    # 1. Load Data
    # ========================================
    print("Loading data...")
    loader = DataLoader()

    print(f"Available datasets: {loader.list_datasets()}")

    df = loader.load_dataset(dataset)
    print(f"Loaded {len(df):,} rows")
    print(f"Columns: {df.columns}\n")

    # ========================================
    # 2. Aggregations
    # ========================================
    print("Computing bilateral donor project counts...")
    donor_proj = build_donor_counts(df, sector_cols=SECTORS)
    print(f"  {len(donor_proj)} bilateral donor countries, "
          f"{sum(donor_proj.values()):,.0f} total projects")

    print("Computing bilateral donor disbursements...")
    donor_disb = build_donor_disbursements(df, sector_cols=SECTORS)
    print(f"  {len(donor_disb)} bilateral donor countries, "
          f"USD {sum(donor_disb.values()):,.0f} total disbursement")

    # ========================================
    # 3. Visualizations
    # ========================================
    print(f"\nCreating donor world maps (scale={SCALE!r})...")

    # — Map 1: project count —
    fig, ax = plt.subplots(figsize=(16, 9))
    plot_donor_world_map(
        donor_proj,
        title="Bilateral donors – number of aid projects",
        ax=ax,
        scale=SCALE,
        legend_label="Number of projects",
    )
    out_path = output_dir / "donor_map_projects.png"
    save_figure(fig, out_path)
    plt.close(fig)
    print(f"  Saved: {out_path}")

    # — Map 2: total disbursement —
    fig, ax = plt.subplots(figsize=(16, 9))
    plot_donor_world_map(
        donor_disb,
        title="Bilateral donors – total disbursement (USD)",
        ax=ax,
        scale=SCALE,
        legend_label="USD disbursement",
    )
    out_path = output_dir / "donor_map_disbursement.png"
    save_figure(fig, out_path)
    plt.close(fig)
    print(f"  Saved: {out_path}")

    print(f"\nAnalysis complete! Maps saved to {output_dir}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Choropleth world maps of bilateral aid donor countries."
    )
    parser.add_argument(
        "--dataset",
        default="full_timeseries",
        help="Dataset key from data_paths.yaml (default: full_timeseries)",
    )
    parser.add_argument(
        "--output-dir",
        type=lambda p: __import__("pathlib").Path(p),
        default=None,
        help="Directory to save map images (default: reports/figures/donor_maps)",
    )
    args = parser.parse_args()
    main(dataset=args.dataset, output_dir=args.output_dir)
