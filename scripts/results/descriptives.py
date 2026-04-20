#!/usr/bin/env python3
"""
Results Section 1 — Descriptive Overview.

Produces four publication-quality figures saved to
    reports/figures/descriptives/

Figures:
  1. fig1_donor_type_overview.png
       Project counts and committed USD (billion) by donor type
       (bilateral vs. multilateral), with share of any-adaptation-flagged
       projects shown as an overlaid bar.

  2. fig2_sector_frequencies.png
       Horizontal bar chart: how often each of the 8 sectors is flagged
       (count of projects where sector == 1), sorted descending.
       Annotated with the absolute count and share of all projects.

  3. fig3_adaptation_share_distribution.png
       Distribution of `adaptation_share` values for projects that have
       any climate link (adaptation_share > 0).  Histogram + KDE.

  4. fig4_sector_cooccurrence.png
       Sector co-occurrence heatmap: for each pair of sectors, the number
       of projects tagged with both.  Diagonal = marginal count.

Usage:
    python scripts/results/descriptives.py

All figures are saved at 300 DPI in the descriptives output directory.
To change styling globally edit config_analysis/style_config.yaml.
"""

from __future__ import annotations

import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import polars as pl
from mt_module.analysis import DataLoader
from mt_module.config import FIGURES_DIR, PROJ_ROOT, SECTORS
from mt_module.viz.style import (
    apply_matplotlib_style,
    get_color,
    get_colors,
    save_figure,
)

warnings.filterwarnings("ignore", category=UserWarning)

# ── Output directory ───────────────────────────────────────────────────────────
OUT_DIR = FIGURES_DIR / "descriptives"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# ── Sector display labels ──────────────────────────────────────────────────────
SECTOR_LABELS: dict[str, str] = {
    "food":           "Food",
    "water":          "Water",
    "health":         "Health",
    "ecosystem":      "Ecosystem",
    "human_habitat":  "Human Habitat",
    "infrastructure": "Infrastructure",
    "general":        "General",
    "other":          "Other",
}

# ── Donor type classification via Bi_Multi code ───────────────────────────────
# 1, 3, 7, 8 → bilateral | 4 → multilateral
BILATERAL_CODES = {1, 3, 7, 8}
MULTI_BI_CODES  = {4}

# USD_Commitment is stored in USD millions (OECD CRS standard).
# Divide by 1e3 to express values in USD billions on charts.
USD_TO_BILLION = 1e3


# ── Data loading ───────────────────────────────────────────────────────────────

def load_data() -> pl.DataFrame:
    """
    Load the 2023 classified dataset.

    USD_Commitment is in USD millions (OECD CRS convention).
    Only projects with USD_Commitment > 0 are kept — projects without a
    commitment amount are not counted anywhere.
    """
    loader = DataLoader()
    df = loader.load_dataset("2023_all")
    df = df.filter(pl.col("USD_Commitment") > 0)
    return df


def donor_type_label(code) -> str:
    try:
        c = int(code)
    except (TypeError, ValueError):
        return "Other"
    if c in BILATERAL_CODES:
        return "Bilateral"
    if c in MULTI_BI_CODES:
        return "Multi-Bi"
    return "Other"


# ── Figure 1: Donor-type overview ─────────────────────────────────────────────

def fig1_donor_type_overview(df: pl.DataFrame) -> plt.Figure:
    """
    Two-panel bar chart.

    Left — project counts:
      Three bars per donor type: all projects, adaptation-flagged (any sector==1),
      and Rio-flagged (ClimateAdaptation ≥ 1).
      Total count on top (black); share % inside the adaptation and Rio bars.

    Right — committed USD (billion):
      Four bars per donor type:
        1. All projects (total commitment)
        2. Flagged projects (unweighted: sum of USD_Commitment where any sector==1)
        3. Adaptation volume (weighted: sum of adaptation_share × USD_Commitment)
        4. Rio-flagged (sum of USD_Commitment where ClimateAdaptation ≥ 1) — orange
      Total amount on top of bar 1 (black); share % inside other bars.
    """
    present_sectors = [s for s in SECTORS if s in df.columns]
    any_adapt = pl.any_horizontal(*[pl.col(s) == 1 for s in present_sectors])

    # Rio weighting logic:
    #   adapt=2, no other marker=2  → 92.5% of commitment
    #   adapt=2, another marker=2   → 0%
    #   adapt=1, another marker=2   → 0%
    #   adapt=1, no other marker=2  → 40% of commitment
    _other_rio = [c for c in ["Biodiversity", "ClimateMitigation", "Desertification"]
                  if c in df.columns]
    _other_is_2 = pl.any_horizontal(*[pl.col(c) == 2 for c in _other_rio]) \
                  if _other_rio else pl.lit(False)

    rio_weight = (
        pl.when((pl.col("ClimateAdaptation") == 2) & ~_other_is_2)
          .then(0.85)
        .when((pl.col("ClimateAdaptation") == 1) & ~_other_is_2)
          .then(0.40)
        .otherwise(0.0)
        .alias("rio_weight")
    )

    df2 = df.with_columns([
        pl.col("Bi_Multi")
          .map_elements(donor_type_label, return_dtype=pl.String)
          .alias("donor_type"),
        any_adapt.cast(pl.Int8).alias("any_adapt"),
        rio_weight,
    ])

    df2 = df2.filter(pl.col("donor_type").is_in(["Bilateral", "Multi-Bi"]))
    types = ["Bilateral", "Multi-Bi"]

    agg = (
        df2
        .group_by("donor_type")
        .agg([
            pl.len().alias("n_total"),
            (pl.col("any_adapt") == 1).sum().alias("n_adapt"),
            pl.col("ClimateAdaptation").is_in([1, 2]).sum().alias("n_rio"),
            (pl.col("USD_Commitment") / USD_TO_BILLION).sum().alias("usd_total"),
            # Unweighted flagged: sum of commitment for adaptation-flagged projects
            (
                pl.col("USD_Commitment").filter(pl.col("any_adapt") == 1) / USD_TO_BILLION
            ).sum().alias("usd_flagged"),
            # Weighted: adaptation_share × commitment
            (
                pl.col("USD_Commitment") * pl.col("adaptation_share").fill_null(0) / USD_TO_BILLION
            ).sum().alias("usd_adapt"),
            # Rio-weighted: apply per-project weight based on marker exclusivity
            (
                pl.col("USD_Commitment") * pl.col("rio_weight") / USD_TO_BILLION
            ).sum().alias("usd_rio"),
        ])
        .sort("donor_type")
    )

    row_map = {r["donor_type"]: r for r in agg.iter_rows(named=True)}

    n_total   = [row_map[t]["n_total"]   for t in types]
    n_adapt   = [row_map[t]["n_adapt"]   for t in types]
    n_rio     = [row_map[t]["n_rio"]     for t in types]
    u_total   = [row_map[t]["usd_total"]   for t in types]
    u_flagged = [row_map[t]["usd_flagged"] for t in types]
    u_adapt   = [row_map[t]["usd_adapt"]   for t in types]
    u_rio     = [row_map[t]["usd_rio"]     for t in types]

    blues     = get_colors("blues")
    c_all     = blues[2]      # light blue  — left panel: all projects
    c_flagged = blues[4]      # mid blue    — left panel: classifier-flagged
    c_rio_l   = blues[6]      # deep navy   — left panel: Rio-flagged
    c_all_r   = "#fde0b8"     # very light orange — right panel: all projects
    c_flg_r   = "#f5b87a"     # light orange      — right panel: classifier-flagged
    c_ada_r   = "#F07D00"     # full orange        — right panel: adaptation volume
    c_rio_r   = "#c46000"     # dark orange        — right panel: Rio-flagged

    x = np.arange(len(types))
    w = 0.22   # bar width

    fig, axes = plt.subplots(1, 2, figsize=(13, 5),
                             gridspec_kw={"width_ratios": [2, 3]})
    fig.subplots_adjust(wspace=0.48)

    # ── Left: project counts (3 bars) ────────────────────────────────────────
    ax = axes[0]
    offsets_l = np.array([-1.0, 0.0, 1.0]) * w

    ax.bar(x + offsets_l[0], n_total, w, label="All projects",
           color=c_all,   edgecolor="white", linewidth=0.5, zorder=3)
    ax.bar(x + offsets_l[1], n_adapt, w, label="Classifier-flagged",
           color=c_flagged, edgecolor="white", linewidth=0.5, zorder=3)
    ax.bar(x + offsets_l[2], n_rio,   w, label="Rio-flagged (marker ≥ 1)",
           color=c_rio_l,   edgecolor="white", linewidth=0.5, zorder=3)

    y_top = max(n_total) * 1.20
    for i, (tot, ada, rio) in enumerate(zip(n_total, n_adapt, n_rio)):
        share_ada = ada / tot * 100 if tot else 0
        share_rio = rio / tot * 100 if tot else 0
        # Totals above bars
        ax.text(i + offsets_l[0], tot + max(n_total) * 0.01, f"{tot:,}",
                ha="center", va="bottom", fontsize=11, color="black")
        ax.text(i + offsets_l[1], ada + max(n_total) * 0.01, f"{ada:,}",
                ha="center", va="bottom", fontsize=11, color="black")
        ax.text(i + offsets_l[2], rio + max(n_total) * 0.01, f"{rio:,}",
                ha="center", va="bottom", fontsize=11, color="black")
        # Share % inside bars
        if ada > max(n_total) * 0.06:
            ax.text(i + offsets_l[1], ada / 2, f"{share_ada:.1f}%",
                    ha="center", va="center", fontsize=10.5,
                    color="white", fontweight="bold")
        if rio > max(n_total) * 0.06:
            ax.text(i + offsets_l[2], rio / 2, f"{share_rio:.1f}%",
                    ha="center", va="center", fontsize=10.5,
                    color="white", fontweight="bold")

    ax.set_xticks(x)
    ax.set_xticklabels(types, fontsize=12)
    ax.set_ylim(0, y_top)
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: f"{int(v):,}"))
    ax.tick_params(axis="y", labelsize=10)
    ax.set_ylabel("Number of projects", fontsize=12)
    ax.set_title("Projects by flow type", pad=10, fontsize=13)
    ax.legend(fontsize=11, framealpha=0.9)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis="y", linestyle="--", alpha=0.3, linewidth=0.5)

    # ── Right: committed USD (4 bars) ─────────────────────────────────────────
    ax = axes[1]
    offsets_r = np.array([-1.5, -0.5, 0.5, 1.5]) * w
    bars_data  = [u_total,  u_flagged, u_adapt,  u_rio]
    bar_colors = [c_all_r,  c_flg_r,   c_ada_r,  c_rio_r]
    bar_labels = [
        "All projects",
        "Classifier-flagged\n(unweighted)",
        "Adaptation volume\n(share-weighted)",
        "Rio-flagged\n(marker ≥ 1)",
    ]

    for offset, vals, color, label in zip(offsets_r, bars_data, bar_colors, bar_labels):
        ax.bar(x + offset, vals, w, label=label,
               color=color, edgecolor="white", linewidth=0.5, zorder=3)

    y_top_usd = max(u_total) * 1.22
    for i, (tot, flg, ada, rio) in enumerate(zip(u_total, u_flagged, u_adapt, u_rio)):
        # Amounts above bars
        ax.text(i + offsets_r[0], tot + max(u_total) * 0.01, f"${tot:.1f}B",
                ha="center", va="bottom", fontsize=10, color="black")
        ax.text(i + offsets_r[1], flg + max(u_total) * 0.01, f"${flg:.1f}B",
                ha="center", va="bottom", fontsize=10, color="black")
        ax.text(i + offsets_r[2], ada + max(u_total) * 0.01, f"${ada:.1f}B",
                ha="center", va="bottom", fontsize=10, color="black")
        ax.text(i + offsets_r[3], rio + max(u_total) * 0.01, f"${rio:.1f}B",
                ha="center", va="bottom", fontsize=10, color="black")
        # Share % inside bars
        if flg > max(u_total) * 0.04:
            ax.text(i + offsets_r[1], flg / 2, f"{flg/tot*100:.1f}%",
                    ha="center", va="center", fontsize=9.5,
                    color="white", fontweight="bold")
        if ada > max(u_total) * 0.04:
            ax.text(i + offsets_r[2], ada / 2, f"{ada/tot*100:.1f}%",
                    ha="center", va="center", fontsize=9.5,
                    color="white", fontweight="bold")
        if rio > max(u_total) * 0.04:
            ax.text(i + offsets_r[3], rio / 2, f"{rio/tot*100:.1f}%",
                    ha="center", va="center", fontsize=9.5,
                    color="white", fontweight="bold")

    ax.set_xticks(x)
    ax.set_xticklabels(types, fontsize=12)
    ax.set_ylim(0, y_top_usd)
    ax.tick_params(axis="y", labelsize=10)
    ax.set_ylabel("Committed (USD billion)", fontsize=12)
    ax.set_title("Committed funding by flow type", pad=10, fontsize=13)
    ax.legend(fontsize=10, framealpha=0.9, ncol=2)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis="y", linestyle="--", alpha=0.3, linewidth=0.5)

    fig.tight_layout()
    return fig


# ── Figure 2: Sector flag frequencies ─────────────────────────────────────────

def fig2_sector_frequencies(df: pl.DataFrame) -> plt.Figure:
    """
    Grouped vertical bar chart per sector, sorted by project count descending.
    Narrow format suitable for report column width.

    Three bars per sector:
      Left   (deep blue)   — project count where sector == 1  → left y-axis.
      Middle (mid blue)    — unweighted USD commitment for flagged projects → right y-axis.
      Right  (light blue)  — adaptation volume (share-weighted USD) → right y-axis.

    Count + share annotated above the left bar.
    USD amounts annotated above the middle and right bars.
    """
    n_total = len(df)
    present_sectors = [s for s in SECTORS if s in df.columns]

    counts = {s: int(df[s].sum()) for s in present_sectors}
    usd_unweighted = {}
    usd_adapt = {}
    for s in present_sectors:
        flagged = df.filter(pl.col(s) == 1)
        usd_unweighted[s] = float(flagged["USD_Commitment"].sum()) / USD_TO_BILLION
        usd_adapt[s] = float(
            (flagged["USD_Commitment"] * flagged["adaptation_share"].fill_null(0)).sum()
        ) / USD_TO_BILLION

    # Sort descending by project count
    ordered      = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)
    sectors_ord  = [s for s, _ in ordered]
    labels       = [SECTOR_LABELS[s] for s in sectors_ord]
    cnt_vals     = [counts[s]         for s in sectors_ord]
    unwt_vals    = [usd_unweighted[s] for s in sectors_ord]
    usd_vals     = [usd_adapt[s]      for s in sectors_ord]
    shares       = [v / n_total * 100 for v in cnt_vals]

    blues        = get_colors("blues")
    c_count      = blues[4]              # mid-strong blue — project count
    c_unweighted = get_color("accent")   # orange — unweighted USD
    c_adapt      = "#f5b87a"             # light orange — weighted USD

    # All three bars share the same width, touching each other (gap = 0).
    # Group span = 3*w; sectors are spaced 1.0 apart.
    # With w=0.28: span = 0.84, leaving 0.08 margin on each side.
    w   = 0.28
    x = np.arange(len(labels))

    fig, ax1 = plt.subplots(figsize=(12, 6))
    ax2 = ax1.twinx()

    # Centre the group: bars touch, no gap
    off_count = -w       # left bar centre
    off_mid   = 0.0      # middle bar centre
    off_right = w        # right bar centre

    # Left bars: project count (orange)
    ax1.bar(x + off_count, cnt_vals, w, color=c_count,
            edgecolor="white", linewidth=0.5, zorder=3, label="Projects flagged")

    # Middle bars: unweighted USD (mid blue)
    ax2.bar(x + off_mid, unwt_vals, w, color=c_unweighted,
            edgecolor="white", linewidth=0.5, zorder=3, label="Committed USD (unweighted)")

    # Right bars: adaptation volume (light blue)
    ax2.bar(x + off_right, usd_vals, w, color=c_adapt,
            edgecolor="white", linewidth=0.5, zorder=3, label="Adapt. USD (share-weighted)")

    usd_max = max(max(unwt_vals), max(usd_vals))

    # Annotations above left bars: count
    for i, v in enumerate(cnt_vals):
        ax1.text(x[i] + off_count, v + max(cnt_vals) * 0.015,
                 f"{v:,}",
                 ha="center", va="bottom", fontsize=7.5, color="#333333")

    # Share % inside left bars
    min_height_for_label = max(cnt_vals) * 0.07
    for i, (v, sh) in enumerate(zip(cnt_vals, shares)):
        if v > min_height_for_label:
            ax1.text(x[i] + off_count, v / 2,
                     f"{sh:.1f}%",
                     ha="center", va="center", fontsize=7, color="white", fontweight="bold")

    # Annotations above middle bars: unweighted USD
    for i, u in enumerate(unwt_vals):
        ax2.text(x[i] + off_mid, u + usd_max * 0.015,
                 f"${u:.1f}B",
                 ha="center", va="bottom", fontsize=7.5, color="#333333")

    # Annotations above right bars: weighted USD
    for i, u in enumerate(usd_vals):
        ax2.text(x[i] + off_right, u + usd_max * 0.015,
                 f"${u:.1f}B",
                 ha="center", va="bottom", fontsize=7.5, color="#333333")

    # L-shaped arrows: start exactly at the top of the unweighted bar,
    # go horizontally to above the weighted bar, then drop to its top.
    arrow_pad = usd_max * 0.06   # vertical clearance for the horizontal leg
    for i, (unwt, wt) in enumerate(zip(unwt_vals, usd_vals)):
        if unwt > 0:
            pct_drop = (unwt - wt) / unwt * 100
            x_start = x[i] + off_mid
            x_end   = x[i] + off_right
            y_horiz = unwt + arrow_pad   # horizontal leg height = top of unweighted bar
            y_end   = wt   + arrow_pad   # arrowhead lands just above weighted bar top
            # Horizontal segment: top of unweighted bar → above weighted bar
            ax2.annotate(
                "",
                xy=(x_end, y_horiz), xytext=(x_start, y_horiz),
                arrowprops=dict(arrowstyle="-", color="#555555", lw=0.9),
            )
            # Vertical segment with arrowhead: drop to weighted bar top
            ax2.annotate(
                "",
                xy=(x_end, y_end), xytext=(x_end, y_horiz),
                arrowprops=dict(
                    arrowstyle="-|>", color="#555555", lw=0.9, mutation_scale=7,
                ),
            )
            # Label centred above the horizontal segment
            ax2.text(
                (x_start + x_end) / 2,
                y_horiz + usd_max * 0.015,
                f"−{pct_drop:.0f}%",
                ha="center", va="bottom", fontsize=8, color="#555555",
            )

    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, rotation=40, ha="right", fontsize=9)
    ax1.set_ylabel("Number of projects flagged", fontsize=10)
    ax1.set_ylim(0, max(cnt_vals) * 1.35)
    ax1.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: f"{int(v):,}"))
    ax1.spines[["top"]].set_visible(False)
    ax1.set_axisbelow(True)
    ax1.grid(axis="y", linestyle="--", alpha=0.3, linewidth=0.5)

    ax2.set_ylabel("Committed (USD billion)", fontsize=10)
    ax2.set_ylim(0, usd_max * 1.35)
    ax2.spines[["top"]].set_visible(False)

    # Combined legend
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, fontsize=8, framealpha=0.9, loc="upper right")

    ax1.set_title(
        f"Sector tag frequencies\n(n = {n_total:,} projects)",
        pad=10,
    )

    fig.tight_layout()
    return fig


# ── Figure 3: Sector co-occurrence heatmap ────────────────────────────────────

def fig3_sector_cooccurrence(df: pl.DataFrame) -> plt.Figure:
    """
    Heatmap of sector-pair co-occurrence counts.

    Excludes 'other' and 'general' — these are catch-all categories that
    co-occur with everything and add little structural information.
    All counts are raw project headcounts (no weighting).
    Diagonal: projects per sector.
    Upper triangle: raw co-occurrence count.
    Lower triangle: share of row-sector projects also tagged with column sector.
    """
    import matplotlib.colors as mcolors

    EXCLUDE = {"other", "general"}
    present_sectors = [s for s in SECTORS if s in df.columns and s not in EXCLUDE]
    n = len(present_sectors)
    labels = [SECTOR_LABELS[s] for s in present_sectors]

    # Build co-occurrence matrix
    mat = np.zeros((n, n), dtype=int)
    for i, si in enumerate(present_sectors):
        for j, sj in enumerate(present_sectors):
            mat[i, j] = int(
                df.filter((pl.col(si) == 1) & (pl.col(sj) == 1)).height
            )

    # Share matrix (row-normalised): share of si projects also tagged sj
    marginals = mat.diagonal().astype(float)
    share_mat = np.where(marginals[:, None] > 0, mat / marginals[:, None], 0.0)


    fig, ax = plt.subplots(figsize=(9, 7))

    # Draw lower-triangle (shares) using a blue cmap
    cmap_blues = plt.get_cmap("Blues")
    for i in range(n):
        for j in range(n):
            if i == j:
                # Diagonal — marginal count + share of total projects
                ax.add_patch(
                    plt.Rectangle((j - 0.5, i - 0.5), 1, 1,
                                  color=get_color("primary"), zorder=2)
                )
                ax.text(j, i, f"{mat[i, j]:,}",
                        ha="center", va="center",
                        fontsize=8.5, color="white", fontweight="bold")
            elif i > j:
                # Lower triangle — share of row sector that has column sector
                val = share_mat[i, j]
                color = cmap_blues(0.15 + val * 0.75)
                ax.add_patch(
                    plt.Rectangle((j - 0.5, i - 0.5), 1, 1, color=color, zorder=2)
                )
                ax.text(j, i, f"{val:.0%}", ha="center", va="center",
                        fontsize=7.5, color="black" if val < 0.6 else "white")
            else:
                # Upper triangle — raw count
                val = mat[i, j]
                max_off_diag = mat[mat != np.diag(mat)].max() if n > 1 else 1
                intensity = val / max_off_diag if max_off_diag else 0
                color = cmap_blues(0.08 + intensity * 0.5)
                ax.add_patch(
                    plt.Rectangle((j - 0.5, i - 0.5), 1, 1, color=color, zorder=2)
                )
                ax.text(j, i, f"{val:,}", ha="center", va="center",
                        fontsize=7.5, color="black" if intensity < 0.6 else "white")

    ax.set_xlim(-0.5, n - 0.5)
    ax.set_ylim(-0.5, n - 0.5)
    ax.set_xticks(range(n))
    ax.set_xticklabels(labels, rotation=35, ha="right", fontsize=8.5)
    ax.set_yticks(range(n))
    ax.set_yticklabels(labels, fontsize=8.5)
    ax.invert_yaxis()

    ax.set_title("Sector co-occurrence", pad=12)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0)
    ax.set_aspect("equal")

    fig.tight_layout()
    return fig


# ── Runner ─────────────────────────────────────────────────────────────────────

def run(output_dir: Path | None = None) -> dict[str, plt.Figure]:
    """
    Generate all descriptive figures.

    Args:
        output_dir: Where to save PNGs. Defaults to reports/figures/descriptives/.

    Returns:
        Dict mapping figure names to Figure objects (useful in notebooks).
    """
    if output_dir is None:
        output_dir = OUT_DIR
    output_dir.mkdir(parents=True, exist_ok=True)

    apply_matplotlib_style()

    print("Loading data …")
    df = load_data()
    print(f"  {len(df):,} rows loaded")

    figures: dict[str, plt.Figure] = {}

    print("Generating fig1: donor type overview …")
    fig = fig1_donor_type_overview(df)
    save_figure(fig, output_dir / "fig1_donor_type_overview.png")
    figures["fig1_donor_type_overview"] = fig
    plt.close(fig)

    print("Generating fig2: sector frequencies …")
    fig = fig2_sector_frequencies(df)
    save_figure(fig, output_dir / "fig2_sector_frequencies.png")
    figures["fig2_sector_frequencies"] = fig
    plt.close(fig)

    print("Generating fig3: sector co-occurrence heatmap …")
    fig = fig3_sector_cooccurrence(df)
    save_figure(fig, output_dir / "fig3_sector_cooccurrence.png")
    figures["fig3_sector_cooccurrence"] = fig
    plt.close(fig)

    print(f"\nAll figures saved to {output_dir}")
    return figures


if __name__ == "__main__":
    run()
