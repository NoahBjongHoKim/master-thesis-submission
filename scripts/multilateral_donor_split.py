#!/usr/bin/env python3
"""
Multilateral donor breakdown: project count and disbursement by institution.

Produces:
  1. Horizontal bar chart – top N multilateral institutions by project count.
  2. Horizontal bar chart – top N multilateral institutions by USD disbursement.
  3. Stacked bar chart – bilateral vs. multilateral share in projects and
     disbursement (a single figure with two side-by-side bars).

Bilateral (sovereign country) donors are excluded from charts 1 and 2.

Usage:
    python scripts/multilateral_donor_split.py
    python scripts/multilateral_donor_split.py --dataset main_processed
    python scripts/multilateral_donor_split.py --top-n 20
    python scripts/multilateral_donor_split.py --output-dir reports/figures/donors
"""

import argparse

import matplotlib.pyplot as plt
import polars as pl

from mt_module.analysis import DataLoader
from mt_module.config import FIGURES_DIR
from mt_module.viz.maps import (
    build_multilateral_counts,
    compute_bilateral_multilateral_share,
)
from mt_module.viz.style import apply_matplotlib_style, save_figure


# ── Options ───────────────────────────────────────────────────────────────────

TOP_N = 20

SECTORS = [
    "health", "water", "food", "infrastructure",
    "human_habitat", "ecosystem", "other", "general",
]


# ── Plot helpers ──────────────────────────────────────────────────────────────

def _horizontal_bar(
    names: list[str],
    values: list[float],
    title: str,
    xlabel: str,
    color: str,
    ax: plt.Axes,
) -> None:
    """Draw a horizontal bar chart, highest value at top."""
    # Reverse so largest bar appears at top
    names_r = names[::-1]
    values_r = values[::-1]

    bars = ax.barh(names_r, values_r, color=color, edgecolor="black", linewidth=0.4,
                   alpha=0.85)

    # Value labels at end of each bar
    for bar, val in zip(bars, values_r):
        ax.text(
            bar.get_width() * 1.005,
            bar.get_y() + bar.get_height() / 2,
            f"{val:,.0f}",
            va="center", ha="left", fontsize=8,
        )

    ax.set_xlabel(xlabel)
    ax.set_title(title, pad=12)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", linestyle="--", alpha=0.4, linewidth=0.5)
    ax.set_axisbelow(True)


def _bilateral_multilateral_stacked(shares: dict, ax: plt.Axes) -> None:
    """
    Draw a grouped stacked bar showing bilateral/multilateral/unknown shares
    for both project count and disbursement.
    """
    categories = ["Projects", "Disbursement (USD)"]
    bilateral = [
        shares["bilateral_project_share"] * 100,
        shares["bilateral_disbursement_share"] * 100,
    ]
    multilateral = [
        shares["multilateral_project_share"] * 100,
        shares["multilateral_disbursement_share"] * 100,
    ]
    unknown = [
        (1 - shares["bilateral_project_share"] - shares["multilateral_project_share"]) * 100,
        (1 - shares["bilateral_disbursement_share"] - shares["multilateral_disbursement_share"]) * 100,
    ]

    x = range(len(categories))
    bar_w = 0.5

    b1 = ax.bar(x, bilateral, bar_w, label="Bilateral", color="#2A9D8F", edgecolor="black",
                linewidth=0.4)
    b2 = ax.bar(x, multilateral, bar_w, bottom=bilateral, label="Multilateral",
                color="#E9C46A", edgecolor="black", linewidth=0.4)
    b3 = ax.bar(x, unknown, bar_w,
                bottom=[b + m for b, m in zip(bilateral, multilateral)],
                label="Unknown / unclassified", color="#cccccc", edgecolor="black",
                linewidth=0.4)

    # Percentage labels inside segments (only if segment > 3%)
    for bars, bottoms in [(b1, [0, 0]), (b2, bilateral),
                          (b3, [b + m for b, m in zip(bilateral, multilateral)])]:
        for bar, bot in zip(bars, bottoms):
            h = bar.get_height()
            if h > 3:
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    bot + h / 2,
                    f"{h:.1f}%",
                    ha="center", va="center", fontsize=10, fontweight="bold",
                )

    ax.set_xticks(list(x))
    ax.set_xticklabels(categories)
    ax.set_ylabel("Share (%)")
    ax.set_ylim(0, 105)
    ax.set_title("Bilateral vs. multilateral donor share", pad=12)
    ax.legend(loc="upper right", framealpha=0.9)
    ax.spines[["top", "right"]].set_visible(False)

    # Totals below x-axis
    totals = [
        f"n = {shares['total_projects']:,}",
        f"USD {shares['total_disbursement']:,.0f}",
    ]
    for i, label in enumerate(totals):
        ax.text(i, -6, label, ha="center", va="top", fontsize=9, color="#555555")


# ── Main ──────────────────────────────────────────────────────────────────────

def main(dataset: str = "full_timeseries", top_n: int = TOP_N, output_dir=None):
    """Run multilateral donor breakdown analysis."""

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
    print("Computing multilateral institution counts...")
    mul_proj, mul_disb = build_multilateral_counts(df, sector_cols=SECTORS)
    print(f"  {len(mul_proj)} multilateral institutions found")

    print("Computing bilateral vs. multilateral share...")
    shares = compute_bilateral_multilateral_share(df, sector_cols=SECTORS)
    print(f"\n  {'Bilateral projects:':<35} {shares['bilateral_projects']:>10,} "
          f"({shares['bilateral_project_share']:.1%})")
    print(f"  {'Multilateral projects:':<35} {shares['multilateral_projects']:>10,} "
          f"({shares['multilateral_project_share']:.1%})")
    print(f"  {'Unknown/unclassified projects:':<35} {shares['unknown_projects']:>10,}")
    print(f"  {'Total projects:':<35} {shares['total_projects']:>10,}")
    print(f"\n  {'Bilateral disbursement:':<35} USD {shares['bilateral_disbursement']:>14,.0f} "
          f"({shares['bilateral_disbursement_share']:.1%})")
    print(f"  {'Multilateral disbursement:':<35} USD {shares['multilateral_disbursement']:>14,.0f} "
          f"({shares['multilateral_disbursement_share']:.1%})")
    print(f"  {'Unknown/unclassified disbursement:':<35} USD {shares['unknown_disbursement']:>14,.0f}")
    print(f"  {'Total disbursement:':<35} USD {shares['total_disbursement']:>14,.0f}")

    # Sort and trim to top_n
    top_proj = sorted(mul_proj.items(), key=lambda x: x[1], reverse=True)[:top_n]
    top_disb = sorted(mul_disb.items(), key=lambda x: x[1], reverse=True)[:top_n]

    proj_names, proj_vals = zip(*top_proj) if top_proj else ([], [])
    disb_names, disb_vals = zip(*top_disb) if top_disb else ([], [])

    # ========================================
    # 3. Visualizations
    # ========================================
    apply_matplotlib_style()

    # — Chart 1: top multilateral by project count —
    print(f"\nCreating top-{top_n} multilateral institutions by project count...")
    fig, ax = plt.subplots(figsize=(12, max(6, top_n * 0.4)))
    _horizontal_bar(
        list(proj_names), list(proj_vals),
        title=f"Top {top_n} multilateral donors – project count",
        xlabel="Number of projects",
        color="#E9C46A",
        ax=ax,
    )
    fig.tight_layout()
    out_path = output_dir / "multilateral_top_projects.png"
    save_figure(fig, out_path)
    plt.close(fig)
    print(f"  Saved: {out_path}")

    # — Chart 2: top multilateral by disbursement —
    print(f"Creating top-{top_n} multilateral institutions by disbursement...")
    fig, ax = plt.subplots(figsize=(12, max(6, top_n * 0.4)))
    _horizontal_bar(
        list(disb_names), list(disb_vals),
        title=f"Top {top_n} multilateral donors – total disbursement (USD)",
        xlabel="USD disbursement",
        color="#2A9D8F",
        ax=ax,
    )
    fig.tight_layout()
    out_path = output_dir / "multilateral_top_disbursement.png"
    save_figure(fig, out_path)
    plt.close(fig)
    print(f"  Saved: {out_path}")

    # — Chart 3: bilateral vs. multilateral share —
    print("Creating bilateral vs. multilateral share chart...")
    fig, ax = plt.subplots(figsize=(7, 6))
    _bilateral_multilateral_stacked(shares, ax)
    fig.tight_layout()
    out_path = output_dir / "bilateral_multilateral_share.png"
    save_figure(fig, out_path)
    plt.close(fig)
    print(f"  Saved: {out_path}")

    print(f"\nAnalysis complete! Charts saved to {output_dir}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Multilateral donor breakdown: project count and disbursement."
    )
    parser.add_argument(
        "--dataset",
        default="full_timeseries",
        help="Dataset key from data_paths.yaml (default: full_timeseries)",
    )
    parser.add_argument(
        "--top-n",
        type=int,
        default=TOP_N,
        help=f"Number of top institutions to show (default: {TOP_N})",
    )
    parser.add_argument(
        "--output-dir",
        type=lambda p: __import__("pathlib").Path(p),
        default=None,
        help="Directory to save charts (default: reports/figures/donor_maps)",
    )
    args = parser.parse_args()
    main(dataset=args.dataset, top_n=args.top_n, output_dir=args.output_dir)
