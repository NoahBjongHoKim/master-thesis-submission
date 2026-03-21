#!/usr/bin/env python3
"""
World map visualizations: aid recipient and donor countries by sector.

Produces:
  - One choropleth map per sector showing which countries most often receive aid.
  - Two donor choropleth maps (project count and total USD disbursement).
  - A printed summary of bilateral vs. multilateral aid shares.

Scale can be set to "log" (default) or "linear" at the top of this file.

Usage:
    python scripts/recipient_world_maps.py
    python scripts/recipient_world_maps.py --dataset main_processed
    python scripts/recipient_world_maps.py --output-dir reports/figures/maps
"""

import argparse

import matplotlib.pyplot as plt

from mt_module.analysis import DataLoader
from mt_module.config import FIGURES_DIR
from mt_module.viz.maps import (
    build_donor_counts,
    build_donor_disbursements,
    build_recipient_counts,
    compute_bilateral_multilateral_share,
    plot_donor_world_map,
    plot_recipient_world_map,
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
    """Run recipient and donor world map analysis."""

    if output_dir is None:
        output_dir = FIGURES_DIR / "recipient_maps"
    output_dir.mkdir(parents=True, exist_ok=True)

    # ========================================
    # 1. Load Data
    # ========================================
    print("Loading data...")
    loader = DataLoader()

    print(f"Available datasets: {loader.list_datasets()}")

    df = loader.load_dataset('full_timeseries')
    print(f"Loaded {len(df):,} rows")
    print(f"Columns: {df.columns}\n")

    # ========================================
    # 2. Aggregations
    # ========================================

    # — Recipient counts per sector —
    print("Computing recipient counts per sector...")
    if "RecipientName" not in df.columns:
        raise ValueError("Dataset must contain a 'RecipientName' column")

    recipient_counts: dict[str, dict[str, float]] = {}
    for sector in SECTORS:
        if sector not in df.columns:
            print(f"  Skipping '{sector}' — column not found")
            continue
        counts = build_recipient_counts(df, sector=sector)
        n = sum(1 for v in counts.values() if v > 0)
        total = sum(counts.values())
        print(f"  {sector:15s}: {n} countries, {total:,.0f} total project weight")
        recipient_counts[sector] = counts

    # — Donor project counts and disbursements —
    print("\nComputing donor project counts...")
    donor_proj = build_donor_counts(df, sector_cols=SECTORS)
    print(f"  {len(donor_proj)} bilateral donor countries, "
          f"{sum(donor_proj.values()):,.0f} total projects")

    print("Computing donor disbursements...")
    donor_disb = build_donor_disbursements(df, sector_cols=SECTORS)
    print(f"  {len(donor_disb)} bilateral donor countries, "
          f"USD {sum(donor_disb.values()):,.0f}M total disbursement")

    # — Bilateral / multilateral share —
    print("\nComputing bilateral vs. multilateral share...")
    shares = compute_bilateral_multilateral_share(df, sector_cols=SECTORS)
    print(f"\n  {'Bilateral projects:':<35} {shares['bilateral_projects']:>10,} "
          f"({shares['bilateral_project_share']:.1%})")
    print(f"  {'Multilateral projects:':<35} {shares['multilateral_projects']:>10,} "
          f"({shares['multilateral_project_share']:.1%})")
    print(f"  {'Unknown/unclassified projects:':<35} {shares['unknown_projects']:>10,}")
    print(f"  {'Total projects:':<35} {shares['total_projects']:>10,}")
    print(f"\n  {'Bilateral disbursement:':<35} USD {shares['bilateral_disbursement']:>14,.0f}M "
          f"({shares['bilateral_disbursement_share']:.1%})")
    print(f"  {'Multilateral disbursement:':<35} USD {shares['multilateral_disbursement']:>14,.0f}M "
          f"({shares['multilateral_disbursement_share']:.1%})")
    print(f"  {'Unknown/unclassified disbursement:':<35} USD {shares['unknown_disbursement']:>14,.0f}M")
    print(f"  {'Total disbursement:':<35} USD {shares['total_disbursement']:>14,.0f}M")

    # ========================================
    # 3. Visualizations
    # ========================================
    print(f"\nCreating world maps (scale={SCALE!r})...")

    # — Recipient maps: one per sector —
    for sector, counts in recipient_counts.items():
        fig, ax = plt.subplots(figsize=(16, 9))
        plot_recipient_world_map(
            counts,
            title=f"Aid recipients – sector: {sector.replace('_', ' ').title()}",
            ax=ax,
            scale=SCALE,
        )
        out_path = output_dir / f"recipient_map_{sector}.png"
        save_figure(fig, out_path)
        plt.close(fig)
        print(f"  Saved: {out_path}")

    # — Donor map: project count —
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

    # — Donor map: total disbursement —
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
        description="World maps of aid recipients and donors by sector."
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
        help="Directory to save map images (default: reports/figures/recipient_maps)",
    )
    args = parser.parse_args()
    main(dataset=args.dataset, output_dir=args.output_dir)
