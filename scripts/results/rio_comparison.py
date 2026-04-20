#!/usr/bin/env python3
"""
Results Section 2 — RIO Marker Comparison.

Two figures saved to reports/figures/rio_comparison/

Figures:

  fig1_over_under_flagging.png
      Two panels:
        Left  — narrow stacked 100% bar by Rio category.
                "Not screened" excluded; bars show share classifier-flagged vs. not.
                An extra "Any marker (1 or 2)" aggregate bar is appended.
        Right — wider horizontal stacked 100% bar per sector INCLUDING other,
                general, and an "Overall" summary row.
                Four colour segments: Rio=2 (principal), Rio=1 (significant),
                Rio=0 (not targeted), Rio=NaN (not screened).
                Shading and style mirror classifier_vs_rio_overlap_chart2.png.
                Sorted by (Rio ≥ 1) overlap share ascending; Overall at bottom.

Usage:
    python scripts/results/rio_comparison.py

USD_Commitment is in USD millions (OECD CRS). Divide by 1e3 → billions.
"""

from __future__ import annotations

import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import polars as pl

from mt_module.analysis import DataLoader
from mt_module.config import FIGURES_DIR, SECTORS
from mt_module.viz.style import (
    apply_matplotlib_style,
    get_color,
    get_colors,
    save_figure,
)

warnings.filterwarnings("ignore", category=UserWarning)

# ── Constants ──────────────────────────────────────────────────────────────────
OUT_DIR       = FIGURES_DIR / "rio_comparison"
OUT_DIR.mkdir(parents=True, exist_ok=True)

RIO_COL       = "ClimateAdaptation"
USD_TO_BILLION = 1e3   # USD_Commitment is in USD millions

BILATERAL_CODES = {1, 3, 7, 8}
MULTI_BI_CODES  = {4}

# Rio marker display order and labels
RIO_ORDER  = [None, 0, 1, 2]          # None = not screened
RIO_LABELS = {
    None: "Not screened",
    0:    "0 — not targeted",
    1:    "1 — significant",
    2:    "2 — principal",
}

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

# Colour semantics — consistent across all three figures
# Use theme colours so they inherit any future style changes


def _c_classifier() -> str:
    return get_colors("blues")[4]       # stronger blue = classifier-flagged


def _c_overlap() -> str:
    return get_color("primary")         # deep navy = overlap (both)


def _c_rio() -> str:
    return get_color("accent")          # orange = Rio-only


def _c_neutral() -> str:
    return get_color("no_data")         # light grey = not flagged by either


# ── Data loading ───────────────────────────────────────────────────────────────

def load_data() -> pl.DataFrame:
    """
    Load 2023 classified dataset, filter to USD_Commitment > 0.
    Includes both country-level and regional recipients (regional recipients
    do not affect Rio marker analysis).
    """
    loader = DataLoader()
    df = loader.load_dataset("2023_all")
    return df.filter(pl.col("USD_Commitment") > 0)


def _donor_type(code) -> str:
    try:
        c = int(code)
    except (TypeError, ValueError):
        return "Other"
    if c in BILATERAL_CODES:
        return "Bilateral"
    if c in MULTI_BI_CODES:
        return "Multi-Bi"
    return "Other"


def _prepare(df: pl.DataFrame) -> pl.DataFrame:
    """Add helper columns used by all three figures."""
    present = [s for s in SECTORS if s in df.columns]
    any_adapt = pl.any_horizontal(*[pl.col(s) == 1 for s in present])

    # Normalise Rio marker to int or None
    rio_norm = (
        pl.when(pl.col(RIO_COL).is_null()).then(pl.lit(None))
        .otherwise(pl.col(RIO_COL).cast(pl.Int32))
        .alias("ClimateAdaptation")
    )
    rio_label = (
        pl.col("ClimateAdaptation")
        .map_elements(
            lambda v: RIO_LABELS.get(v, "Other"),
            return_dtype=pl.String,
        )
        .alias("rio_label")
    )

    return df.with_columns([
        any_adapt.cast(pl.Int8).alias("any_adapt"),
        rio_norm,
        rio_label,
        pl.col("Bi_Multi")
          .map_elements(_donor_type, return_dtype=pl.String)
          .alias("donor_type"),
    ])


# ── Shared layout constants (keep both figures visually aligned) ───────────────
# Both figures use the same width, right margin, bar height, and row pitch so
# that when placed one above the other in a report the bars line up exactly.
_FIG_WIDTH      = 10.0   # inches — identical for both figures
_FIG_RIGHT      = 0.80   # axes right edge as fraction (leaves room for n= labels)
_ROW_PITCH      = 1.0    # data-units between consecutive bar centres
_BAR_HEIGHT     = 0.55   # bar height in data-units
_EXTRA_GAP      = 0.8    # extra y gap before the aggregate/summary row
_TOP_PAD        = 0.55   # extra inches of top whitespace (title)
_BOT_PAD        = 0.55   # extra inches of bottom whitespace (xlabel)
_INCHES_PER_ROW = 0.52   # figure height contribution per row

def _fig_height(n_rows: int) -> float:
    """Derive figure height so rows occupy the same vertical space in both figs."""
    return n_rows * _INCHES_PER_ROW + _TOP_PAD + _BOT_PAD

def _rio_colors() -> dict:
    return {
        "cls":  _c_classifier(),        # stronger blue — classifier-flagged
        "none": "#AAAAAA",              # medium grey   — not flagged / not screened
        "rio2": get_color("primary"),   # deep navy     — Rio=2 principal
        "rio1": get_colors("blues")[4], # stronger blue — Rio=1 significant
        "rio0": get_colors("blues")[1], # very light blue — Rio=0
        "nan":  "#AAAAAA",              # medium grey   — not screened
    }


# ── Figure 1: classifier recall per Rio category ───────────────────────────────

def fig1_classifier_recall(df: pl.DataFrame) -> plt.Figure:
    """
    Horizontal stacked 100% bar chart — one bar per Rio marker category.

    Bottom to top: 0, 1, 2, then "Any marker (1 or 2)" with separator gap (bold),
    mirroring the Overall row in fig2.

    Left segment: Classifier-flagged (blue). Right: Not classifier-flagged (grey).
    Legend placed at the height of the separator line, inside the axes.
    n= counts right of each bar via blended transform, clip_on=False.
    """
    import matplotlib.transforms as transforms

    C = _rio_colors()

    cats   = [0, 1, 2, "any"]
    labels = ["Not targeted (0)", "Significant (1)", "Principal (2)", "Any Marker (1 or 2)"]

    cls_pct, not_pct, totals = [], [], []
    for cat in cats:
        if cat == "any":
            sub = df.filter(pl.col("ClimateAdaptation").is_in([1, 2]))
        else:
            sub = df.filter(pl.col("ClimateAdaptation") == cat)
        tot = len(sub)
        cls = int(sub["any_adapt"].sum())
        totals.append(tot)
        cls_pct.append(cls / tot * 100 if tot else 0.0)
        not_pct.append((tot - cls) / tot * 100 if tot else 0.0)

    n_rows = len(cats)
    y = np.arange(n_rows, dtype=float) * _ROW_PITCH
    y[-1] += _EXTRA_GAP   # gap before "Any marker" row

    fig, ax = plt.subplots(figsize=(_FIG_WIDTH, _fig_height(n_rows)))

    for i, (cp, np_, tot, yi) in enumerate(zip(cls_pct, not_pct, totals, y)):
        # Classifier-flagged (blue) — left
        ax.barh(yi, cp, _BAR_HEIGHT, left=0,
                color=C["cls"], edgecolor="white", linewidth=0.4, zorder=3,
                label="Classifier-flagged" if i == 0 else None)
        if cp > 4:
            ax.text(cp / 2, yi, f"{cp:.1f}%",
                    ha="center", va="center", fontsize=8,
                    color="white", fontweight="bold")

        # Not classifier-flagged (grey) — right
        ax.barh(yi, np_, _BAR_HEIGHT, left=cp,
                color=C["none"], edgecolor="white", linewidth=0.4, zorder=3,
                label="Not classifier-flagged" if i == 0 else None)
        if np_ > 4:
            ax.text(cp + np_ / 2, yi, f"{np_:.1f}%",
                    ha="center", va="center", fontsize=8,
                    color="#333333", fontweight="bold")

    # n= annotations right of each bar
    trans = transforms.blended_transform_factory(ax.transAxes, ax.transData)
    for tot, yi in zip(totals, y):
        ax.text(1.01, yi, f"n={tot:,}",
                ha="left", va="center", fontsize=7.5, color="#333333",
                transform=trans, clip_on=False)

    # Separator before "Any marker" row
    sep_y = (y[-2] + y[-1]) / 2
    ax.axhline(sep_y, color="#aaaaaa", linewidth=0.8, linestyle="--")

    # y-axis limits: a little below first bar, a little above last bar
    y_min = y[0]  - _ROW_PITCH * 0.6
    y_max = y[-1] + _ROW_PITCH * 0.6
    ax.set_ylim(y_min, y_max)

    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=9)
    ax.get_yticklabels()[-1].set_fontweight("bold")
    ax.set_xlim(0, 100)
    ax.set_xlabel("Share of Rio-marker projects (%)")
    ax.set_title("Classifier recall within each Rio marker category", pad=10)

    fig.tight_layout()
    fig.subplots_adjust(right=_FIG_RIGHT)

    # Place legend after layout is finalised so axes limits are stable
    y_min_final, y_max_final = ax.get_ylim()
    sep_y_frac = (sep_y - y_min_final) / (y_max_final - y_min_final)
    ax.legend(fontsize=7, framealpha=0.9,
              loc="center right",
              bbox_to_anchor=(1.0, sep_y_frac))

    ax.spines[["top", "right"]].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis="x", linestyle="--", alpha=0.3, linewidth=0.5)

    return fig


# ── Figure 2: Rio marker share within classifier-flagged, by sector ────────────

def fig2_rio_share_by_sector(df: pl.DataFrame) -> plt.Figure:
    """
    Horizontal stacked 100% bar chart — one bar per sector + Overall row.

    Four colour segments per bar (left to right):
      Rio=2 (principal)     — deep navy,  white text
      Rio=1 (significant)   — mid blue,   white text
      Rio=0 (not targeted)  — light blue, black text
      Rio=NaN (not screened) — medium grey + // hatch, black text
        of which multi-bi   — XX double-hatch overlay

    Sorted ascending by Rio ≥ 1 share; Overall pinned at bottom with separator.
    n= counts right of each bar via blended transform (clip_on=False).
    Legend outside to the right.
    """
    import matplotlib.patches as mpatches
    import matplotlib.transforms as transforms

    all_sectors = [s for s in SECTORS if s in df.columns]
    C = _rio_colors()

    def _sec_stats(sec_filter):
        base        = df.filter(sec_filter)
        n_cls       = len(base)
        n_rio2      = int(base.filter(pl.col("ClimateAdaptation") == 2).height)
        n_rio1      = int(base.filter(pl.col("ClimateAdaptation") == 1).height)
        n_rio0      = int(base.filter(pl.col("ClimateAdaptation") == 0).height)
        n_nan       = int(base.filter(pl.col("ClimateAdaptation").is_null()).height)
        n_nan_multi = int(
            base.filter(
                pl.col("ClimateAdaptation").is_null() &
                (pl.col("donor_type") == "Multi-Bi")
            ).height
        )
        return {"n": n_cls, "rio2": n_rio2, "rio1": n_rio1,
                "rio0": n_rio0, "nan": n_nan, "nan_multi": n_nan_multi}

    sec_data: dict[str, dict] = {}
    for sec in all_sectors:
        sec_data[sec] = _sec_stats(pl.col(sec) == 1)
    sec_data["_overall"] = _sec_stats(pl.col("any_adapt") == 1)

    def _rio1plus(key):
        d = sec_data[key]
        return (d["rio2"] + d["rio1"]) / d["n"] if d["n"] > 0 else 0.0

    sorted_keys = sorted(all_sectors, key=_rio1plus) + ["_overall"]
    row_labels  = [SECTOR_LABELS.get(k, "Overall") for k in sorted_keys]

    n_rows = len(sorted_keys)
    fig, ax = plt.subplots(figsize=(_FIG_WIDTH, _fig_height(n_rows)))

    y = np.arange(n_rows, dtype=float) * _ROW_PITCH
    y[-1] += _EXTRA_GAP   # extra gap before Overall
    h = _BAR_HEIGHT

    def _draw_row(ax, yi, d):
        n = d["n"]
        if n == 0:
            return
        rio2_pct      = d["rio2"]      / n * 100
        rio1_pct      = d["rio1"]      / n * 100
        rio0_pct      = d["rio0"]      / n * 100
        nan_pct       = d["nan"]       / n * 100
        nan_multi_pct = d["nan_multi"] / n * 100
        left = 0.0

        ax.barh(yi, rio2_pct, h, left=left,
                color=C["rio2"], edgecolor="white", linewidth=0.4, zorder=3)
        if rio2_pct > 4:
            ax.text(left + rio2_pct / 2, yi, f"{rio2_pct:.0f}%",
                    ha="center", va="center", fontsize=7.5,
                    color="white", fontweight="bold")
        left += rio2_pct

        ax.barh(yi, rio1_pct, h, left=left,
                color=C["rio1"], edgecolor="white", linewidth=0.4, zorder=3)
        if rio1_pct > 4:
            ax.text(left + rio1_pct / 2, yi, f"{rio1_pct:.0f}%",
                    ha="center", va="center", fontsize=7.5,
                    color="white", fontweight="bold")
        left += rio1_pct

        ax.barh(yi, rio0_pct, h, left=left,
                color=C["rio0"], edgecolor="white", linewidth=0.4, zorder=3)
        if rio0_pct > 4:
            ax.text(left + rio0_pct / 2, yi, f"{rio0_pct:.0f}%",
                    ha="center", va="center", fontsize=7.5,
                    color="#333333", fontweight="bold")
        left += rio0_pct

        # NaN base — grey + // hatch
        ax.barh(yi, nan_pct, h, left=left,
                color=C["nan"], edgecolor="white", linewidth=0.4,
                hatch="//", alpha=0.7, zorder=3)
        # Multi-bi overlay — XX double-hatch
        if nan_multi_pct > 0:
            ax.barh(yi, nan_multi_pct, h, left=left,
                    color=C["nan"], edgecolor="white", linewidth=0.4,
                    hatch="XX", alpha=0.85, zorder=4)
        # NaN text above both hatch layers
        if nan_pct > 4:
            ax.text(left + nan_pct / 2, yi, f"{nan_pct:.0f}%",
                    ha="center", va="center", fontsize=7.5,
                    color="#333333", fontweight="bold", zorder=5)

    for i, k in enumerate(sorted_keys):
        _draw_row(ax, y[i], sec_data[k])

    # n= annotations
    trans = transforms.blended_transform_factory(ax.transAxes, ax.transData)
    for i, k in enumerate(sorted_keys):
        ax.text(1.01, y[i], f"n={sec_data[k]['n']:,}",
                ha="left", va="center", fontsize=7.5, color="#333333",
                transform=trans, clip_on=False)

    # Separator before Overall
    sep_y = (y[-2] + y[-1]) / 2
    ax.axhline(sep_y, color="#aaaaaa", linewidth=0.8, linestyle="--")

    # y-axis limits — same formula as fig1 for visual consistency
    y_min = y[0]  - _ROW_PITCH * 0.6
    y_max = y[-1] + _ROW_PITCH * 0.6
    ax.set_ylim(y_min, y_max)

    ax.set_yticks(y)
    ax.set_yticklabels(row_labels, fontsize=9)
    ax.get_yticklabels()[-1].set_fontweight("bold")
    ax.set_xlim(0, 100)
    ax.set_xlabel("Share of classifier-flagged projects (%)")
    ax.set_title("Rio marker share within classifier-flagged projects", pad=10)

    legend_handles = [
        mpatches.Patch(color=C["rio2"], label="Rio = 2 (principal)"),
        mpatches.Patch(color=C["rio1"], label="Rio = 1 (significant)"),
        mpatches.Patch(color=C["rio0"], label="Rio = 0 (not targeted)"),
        mpatches.Patch(color=C["nan"],  label="Rio = NaN (not screened)", hatch="//", alpha=0.7),
        mpatches.Patch(color=C["nan"],  label="  of which: multi-bi", hatch="XX", alpha=0.85),
    ]

    ax.spines[["top", "right"]].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis="x", linestyle="--", alpha=0.3, linewidth=0.5)

    fig.tight_layout()
    fig.subplots_adjust(right=_FIG_RIGHT)

    # Place legend after layout is finalised so axes limits are stable
    y_min_final, y_max_final = ax.get_ylim()
    sep_y_frac = (sep_y - y_min_final) / (y_max_final - y_min_final)
    ax.legend(handles=legend_handles, fontsize=7, framealpha=0.9,
              loc="upper right",
              bbox_to_anchor=(1.0, 0.935))
    print(sep_y_frac)
    return fig


# ── Runner ─────────────────────────────────────────────────────────────────────

def run(output_dir: Path | None = None) -> dict[str, plt.Figure]:
    """
    Generate all RIO comparison figures.

    Returns:
        Dict mapping figure names to Figure objects (useful in notebooks).
    """
    if output_dir is None:
        output_dir = OUT_DIR
    output_dir.mkdir(parents=True, exist_ok=True)

    apply_matplotlib_style()

    print("Loading data …")
    df_raw = load_data()
    print(f"  {len(df_raw):,} rows loaded")

    df = _prepare(df_raw)

    figures: dict[str, plt.Figure] = {}

    print("Generating fig1: classifier recall by Rio category …")
    fig = fig1_classifier_recall(df)
    save_figure(fig, output_dir / "fig1_classifier_recall.png")
    figures["fig1_classifier_recall"] = fig
    plt.close(fig)

    print("Generating fig2: Rio marker share by sector …")
    fig = fig2_rio_share_by_sector(df)
    save_figure(fig, output_dir / "fig2_rio_share_by_sector.png")
    figures["fig2_rio_share_by_sector"] = fig
    plt.close(fig)

    print(f"\nAll figures saved to {output_dir}")
    return figures


if __name__ == "__main__":
    run()
