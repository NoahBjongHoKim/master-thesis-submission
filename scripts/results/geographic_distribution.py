#!/usr/bin/env python3
"""
Results Section 4 — Geographic Distribution.

Produces four publication-quality figures saved to
    reports/figures/geographic_distribution/

Figures:
  1. fig1_bilateral_net_adaptation_flows.png
       Diverging Blue→Red net choropleth (received − committed).
       Bilateral only. Metric: adaptation_share × USD_Commitment.
       Flow arcs overlaid.

  2. fig2_classifier_vs_rio_contrast_stacked.png
       Stacked two-panel contrast figure: donor countries (top), recipient countries (bottom).
       Index = (clf_usd − rio_usd) / (clf_usd + rio_usd). Raw USD million values.
       Both panels share the same linear diverging scale. Bilateral only.

  4. fig4_stacked_recipients.png
       Stacked two-panel figure: bilateral recipients (top) + multi-bi recipients (bottom).
       Both panels share the same LogNorm colour scale.

Usage:
    python scripts/results/geographic_distribution.py

All figures saved at 300 DPI. Edit config_analysis/style_config.yaml to change styling.
"""

from __future__ import annotations

import warnings
from pathlib import Path

import geopandas as gpd
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
import polars as pl

from mt_module.analysis import DataLoader
from mt_module.config import FIGURES_DIR
from mt_module.viz.maps import (
    SHAPEFILE,
    BI_MULTI_BILATERAL,
    EU_DONOR_NAME,
    _ISO_COL,
    _load_donor_mapping,
    _load_recipient_mapping,
)
from mt_module.viz.style import (
    apply_matplotlib_style,
    get_color,
    save_figure,
)

warnings.filterwarnings("ignore", category=UserWarning)

OUT_DIR = FIGURES_DIR / "geographic_distribution"
OUT_DIR.mkdir(parents=True, exist_ok=True)

USD_TO_BILLION = 1e3
BI_MULTI_MULTIBIL = {4}


# ── ISO3 helper ────────────────────────────────────────────────────────────────

def _resolve_iso(row) -> str:
    if row[_ISO_COL] == "-99" and "ISO_A3_EH" in row.index:
        return row["ISO_A3_EH"]
    return row[_ISO_COL]


# ── Data loading ───────────────────────────────────────────────────────────────

def load_data() -> pl.DataFrame:
    """Load full 2023 dataset (USD_Commitment > 0). No flow-type filter applied here."""
    loader = DataLoader()
    df = loader.load_dataset("2023_all")
    return df.filter(pl.col("USD_Commitment") > 0)


# ── Shared shapefile loader ────────────────────────────────────────────────────

def _load_world() -> gpd.GeoDataFrame:
    world = gpd.read_file(SHAPEFILE)
    world["_iso"] = world.apply(_resolve_iso, axis=1)
    return world


# ── Aggregation helpers ────────────────────────────────────────────────────────

def _recipient_sums(
    df: pl.DataFrame,
    value_col: str,
    recipient_col: str = "RecipientName",
) -> dict[str, float]:
    """
    Sum `value_col` per recipient ISO3. Regional recipients split equally.
    Returns {ISO3: value}.
    """
    countries, regions, skip = _load_recipient_mapping()
    result: dict[str, float] = {}
    for (recipient, val) in df.select([recipient_col, value_col]).iter_rows():
        name = str(recipient).strip() if recipient is not None else ""
        if not name or name in skip:
            continue
        if name in countries:
            iso3s = [countries[name]]
        elif name in regions:
            iso3s = regions[name]
        else:
            continue
        v = float(val) if val is not None else 0.0
        w = 1.0 / len(iso3s)
        for iso3 in iso3s:
            result[iso3] = result.get(iso3, 0.0) + v * w
    return result


def _donor_sums(
    df: pl.DataFrame,
    value_col: str,
    donor_col: str = "DonorName",
) -> dict[str, float]:
    """
    Sum `value_col` per bilateral donor ISO3 (EU Institutions excluded).
    Returns {ISO3: value}.
    """
    iso3_map = _load_donor_mapping()
    result: dict[str, float] = {}
    for (donor, val) in df.select([donor_col, value_col]).iter_rows():
        name = str(donor).strip() if donor is not None else ""
        if name == EU_DONOR_NAME:
            continue
        iso3 = iso3_map.get(name)
        if iso3:
            result[iso3] = result.get(iso3, 0.0) + (float(val) if val is not None else 0.0)
    return result


def _net_flow(received: dict[str, float], committed: dict[str, float]) -> dict[str, float]:
    all_codes = set(received) | set(committed)
    return {iso3: received.get(iso3, 0.0) - committed.get(iso3, 0.0) for iso3 in all_codes}


# ── Flow arcs ─────────────────────────────────────────────────────────────────

def _donor_recipient_flows(
    df: pl.DataFrame,
    value_col: str,
) -> list[tuple[str, str, float]]:
    """Aggregate value_col by (donor ISO3, recipient ISO3) pair."""
    iso3_donors = _load_donor_mapping()
    countries_r, regions_r, skip_r = _load_recipient_mapping()

    flows: dict[tuple[str, str], float] = {}
    for (donor, recipient, val) in df.select(["DonorName", "RecipientName", value_col]).iter_rows():
        dname = str(donor).strip() if donor is not None else ""
        rname = str(recipient).strip() if recipient is not None else ""
        if dname == EU_DONOR_NAME or not dname or not rname or rname in skip_r:
            continue
        d_iso = iso3_donors.get(dname)
        if not d_iso:
            continue
        if rname in countries_r:
            r_iso3s = [countries_r[rname]]
        elif rname in regions_r:
            r_iso3s = regions_r[rname]
        else:
            continue
        v = float(val) if val is not None else 0.0
        w = 1.0 / len(r_iso3s)
        for r_iso in r_iso3s:
            if d_iso != r_iso:
                key = (d_iso, r_iso)
                flows[key] = flows.get(key, 0.0) + v * w

    return sorted(
        [(d, r, v) for (d, r), v in flows.items() if v > 0],
        key=lambda x: x[2], reverse=True,
    )


def _draw_arcs(
    ax: plt.Axes,
    flows: list[tuple[str, str, float]],
    centroids: dict[str, tuple[float, float]],
    top_n: int = 200,
    alpha: float = 0.45,
    color: str = "#222222",
    lw_min: float = 0.4,
    lw_max: float = 4.0,
    curve: float = 0.25,
    n_points: int = 50,
) -> None:
    drawable = [(d, r, v) for d, r, v in flows if d in centroids and r in centroids and d != r][:top_n]
    if not drawable:
        return
    log_vals = np.log1p([v for _, _, v in drawable])
    log_min, log_max = log_vals.min(), log_vals.max()
    log_range = log_max - log_min if log_max > log_min else 1.0
    t_arr = np.linspace(0, 1, n_points)
    for (d_iso, r_iso, _), lv in zip(drawable, log_vals):
        lon0, lat0 = centroids[d_iso]
        lon1, lat1 = centroids[r_iso]
        mx, my = (lon0 + lon1) / 2, (lat0 + lat1) / 2
        dx, dy = lon1 - lon0, lat1 - lat0
        length = np.hypot(dx, dy) or 1.0
        cx = mx + (-dy / length) * length * curve
        cy = my + ( dx / length) * length * curve
        x = (1 - t_arr)**2 * lon0 + 2 * t_arr * (1 - t_arr) * cx + t_arr**2 * lon1
        y = (1 - t_arr)**2 * lat0 + 2 * t_arr * (1 - t_arr) * cy + t_arr**2 * lat1
        lw = lw_min + (lv - log_min) / log_range * (lw_max - lw_min)
        ax.plot(x, y, color=color, alpha=alpha, linewidth=lw, solid_capstyle="round", zorder=5)


# ── Shared choropleth renderers ────────────────────────────────────────────────

def _diverging_choropleth(
    world: gpd.GeoDataFrame,
    net: dict[str, float],
    title: str,
    footnote: str,
    centroids: dict[str, tuple[float, float]] | None = None,
    flows: list[tuple[str, str, float]] | None = None,
) -> plt.Figure:
    """
    Blue→Red diverging choropleth (net = received − committed).
    Optionally overlays flow arcs.
    """
    world = world.copy()
    world["_val"] = world["_iso"].map(net)
    has_data = world["_val"].notna()

    vals = np.array(list(net.values()))
    abs_max = np.abs(vals).max()
    linthresh = max(abs_max * 0.01, 1.0)
    norm = mcolors.SymLogNorm(linthresh=linthresh, linscale=0.5, vmin=-abs_max, vmax=abs_max)

    no_data_color = get_color("no_data")
    edge_color = "#aaaaaa"

    fig, ax = plt.subplots(figsize=(16, 9))
    world[~has_data].plot(ax=ax, color=no_data_color, edgecolor=edge_color, linewidth=0.3)
    world[has_data].plot(
        column="_val", ax=ax, cmap="RdBu_r", norm=norm,
        edgecolor=edge_color, linewidth=0.3, legend=True,
        missing_kwds={"color": no_data_color},
        legend_kwds={
            "label": "Net adaptation finance (USD million, received − committed)",
            "orientation": "horizontal", "shrink": 0.50, "pad": 0.02, "aspect": 35,
            "extend": "both",
        },
    )

    if flows is not None and centroids is not None:
        _draw_arcs(ax, flows, centroids)

    ax.set_title(title, pad=12, fontsize=12, fontweight="bold")
    ax.set_xlim(-180, 180)
    ax.set_ylim(-60, 90)
    ax.axis("off")
    fig.text(0.5, 0.04, footnote, ha="center", va="bottom",
             fontsize=7.5, color="#555555", style="italic")
    fig.tight_layout(rect=[0, 0.05, 1, 1])
    return fig


def _recipient_choropleth(
    world: gpd.GeoDataFrame,
    received: dict[str, float],
    title: str,
    footnote: str,
    legend_label: str = "Weighted adaptation finance received (USD million)",
) -> plt.Figure:
    """
    Single red-shaded choropleth for recipient countries only.
    Log scale.
    """
    world = world.copy()
    world["_val"] = world["_iso"].map(received)
    has_data = world["_val"].notna() & (world["_val"] > 0)

    no_data_color = get_color("no_data")
    edge_color = "#aaaaaa"

    vals = [v for v in received.values() if v > 0]
    vmin = max(min(vals), 1e-3) if vals else 1e-3
    vmax = max(vals) if vals else 1.0
    norm = mcolors.LogNorm(vmin=vmin, vmax=vmax)

    fig, ax = plt.subplots(figsize=(16, 9))
    world[~has_data].plot(ax=ax, color=no_data_color, edgecolor=edge_color, linewidth=0.3)
    world[has_data].plot(
        column="_val", ax=ax, cmap="Reds", norm=norm,
        edgecolor=edge_color, linewidth=0.3, legend=True,
        missing_kwds={"color": no_data_color},
        legend_kwds={
            "label": legend_label + " (log scale)",
            "orientation": "horizontal", "shrink": 0.50, "pad": 0.02, "aspect": 35,
        },
    )

    ax.set_title(title, pad=12, fontsize=12, fontweight="bold")
    ax.set_xlim(-180, 180)
    ax.set_ylim(-60, 90)
    ax.axis("off")
    fig.text(0.5, 0.04, footnote, ha="center", va="bottom",
             fontsize=7.5, color="#555555", style="italic")
    fig.tight_layout(rect=[0, 0.05, 1, 1])
    return fig


# ── Figure functions ───────────────────────────────────────────────────────────

def fig1_bilateral_net_adaptation_flows(df: pl.DataFrame, world: gpd.GeoDataFrame) -> plt.Figure:
    """Diverging net choropleth — bilateral, weighted adaptation finance."""
    bil = df.filter(pl.col("Bi_Multi").is_in(list(BI_MULTI_BILATERAL)))
    bil = bil.with_columns(
        (pl.col("USD_Commitment") * pl.col("adaptation_share").fill_null(0.0)).alias("_af")
    )

    received  = _recipient_sums(bil, "_af")
    committed = _donor_sums(bil, "_af")
    net       = _net_flow(received, committed)
    flows     = _donor_recipient_flows(bil, "_af")

    centroids = {
        row["_iso"]: (row["LABEL_X"], row["LABEL_Y"])
        for _, row in world.iterrows()
        if row["_iso"] not in ("-99", None, "")
    }

    n = len(bil)
    tot_r = sum(received.values())  / USD_TO_BILLION
    tot_c = sum(committed.values()) / USD_TO_BILLION

    return _diverging_choropleth(
        world=world, net=net,
        title=(
            "Bilateral climate adaptation finance — net flows (2023)\n"
            "Blue = net donor  ·  Red = net recipient  ·  Grey = no data"
        ),
        footnote=(
            f"n = {n:,} bilateral projects  ·  "
            f"Total received: USD {tot_r:.1f}B  ·  Total committed: USD {tot_c:.1f}B  ·  "
            "Weighted adaptation finance = adaptation_share × USD_Commitment  ·  "
            "Bilateral ODA only (Bi_Multi ∈ {1,3,7,8})  ·  EU Institutions excluded"
        ),
        centroids=centroids,
        flows=flows,
    )


def fig3_classifier_vs_rio_contrast_stacked(df: pl.DataFrame, world: gpd.GeoDataFrame) -> plt.Figure:
    """
    Stacked two-panel contrast figure:
      Top:    scaled contrast per donor country
      Bottom: scaled contrast per recipient country

    Scoring: sign comes from the contrast index (c−r)/(c+r), but magnitude is
    normalised separately for positive and negative sides so the most extreme
    blue country = +1 and the most extreme red country = −1:

        if c > r:  score =  (c − r) / max_positive_diff
        if c < r:  score = −(r − c) / max_negative_diff

    This uses both ends of the colour scale fully while keeping small-flow
    countries visually muted relative to large-flow ones.
    Both panels share the same normalisation (computed over all countries in
    both panels combined).
    Bilateral only.
    """
    bil = df.filter(pl.col("Bi_Multi").is_in(list(BI_MULTI_BILATERAL)))

    _other_rio = [c for c in ["Biodiversity", "ClimateMitigation", "Desertification"]
                  if c in bil.columns]
    _other_is_2 = pl.any_horizontal(*[pl.col(c) == 2 for c in _other_rio]) \
                  if _other_rio else pl.lit(False)

    clf = bil.with_columns(
        (pl.col("USD_Commitment") * pl.col("adaptation_share").fill_null(0.0)).alias("_af"),
        # Rio weighted amount per project
        (
            pl.col("USD_Commitment") *
            pl.when((pl.col("ClimateAdaptation") == 2) & ~_other_is_2).then(0.85)
              .when((pl.col("ClimateAdaptation") == 1) & ~_other_is_2).then(0.40)
              .otherwise(0.0)
        ).alias("_rio_wt"),
    )

    clf_committed = _donor_sums(clf, "_af")
    rio_committed = _donor_sums(clf, "_rio_wt")
    clf_received  = _recipient_sums(clf, "_af")
    rio_received  = _recipient_sums(clf, "_rio_wt")

    def _raw_diff(a: dict[str, float], b: dict[str, float]) -> dict[str, float]:
        """Return raw (c − r) per ISO."""
        result = {}
        for iso in set(a) | set(b):
            result[iso] = a.get(iso, 0.0) - b.get(iso, 0.0)
        return result

    donor_diff     = _raw_diff(clf_committed, rio_committed)
    recipient_diff = _raw_diff(clf_received,  rio_received)

    def _scale(diff: dict[str, float]) -> dict[str, float]:
        """Asymmetric per-panel normalisation: +1 = largest clf surplus, −1 = largest Rio surplus."""
        max_pos = max((v for v in diff.values() if v > 0), default=1.0)
        max_neg = max((abs(v) for v in diff.values() if v < 0), default=1.0)
        result = {}
        for iso, v in diff.items():
            if v > 0:
                result[iso] = v / max_pos
            elif v < 0:
                result[iso] = v / max_neg
            else:
                result[iso] = 0.0
        return result

    donor_contrast     = _scale(donor_diff)
    recipient_contrast = _scale(recipient_diff)

    norm = mcolors.TwoSlopeNorm(vmin=-1.0, vcenter=0.0, vmax=1.0)

    no_data_color = get_color("no_data")
    edge_color = "#aaaaaa"
    cmap = "RdBu"

    fig, axes = plt.subplots(2, 1, figsize=(16, 14))
    fig.subplots_adjust(hspace=0.12, bottom=0.10)

    panels = [
        (axes[0], donor_contrast,     "Donor countries"),
        (axes[1], recipient_contrast, "Recipient countries"),
    ]

    for ax, contrast, label in panels:
        w = world.copy()
        w["_val"] = w["_iso"].map(contrast)
        has_data = w["_val"].notna()
        w[~has_data].plot(ax=ax, color=no_data_color, edgecolor=edge_color, linewidth=0.3)
        w[has_data].plot(
            column="_val", ax=ax, cmap=cmap, norm=norm,
            edgecolor=edge_color, linewidth=0.3, legend=False,
            missing_kwds={"color": no_data_color},
        )
        ax.set_title(label, fontsize=11, fontweight="bold", pad=6)
        ax.set_xlim(-180, 180)
        ax.set_ylim(-60, 90)
        ax.axis("off")

    # Shared colorbar
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cbar_ax = fig.add_axes([0.15, 0.075, 0.70, 0.018])
    cb = fig.colorbar(sm, cax=cbar_ax, orientation="horizontal", extend="both")
    cb.set_label(
        "Scaled contrast  (+1 = largest classifier surplus  ·  −1 = largest Rio surplus)",
        fontsize=8,
    )
    cb.ax.xaxis.set_major_formatter(
        plt.FuncFormatter(lambda x, _: f"{x*100:.0f}%")
    )

    fig.suptitle(
        "Contrast Map Classifier vs. Rio marker\n"
        "Blue = classifier assigns more  ·  Red = Rio marker assigns more  ·  Grey = no data",
        fontsize=12, fontweight="bold", y=0.98,
    )
    return fig


def fig4_stacked_recipients(df: pl.DataFrame, world: gpd.GeoDataFrame) -> plt.Figure:
    """
    Stacked two-panel figure: bilateral recipients (top) + multi-bi recipients (bottom).
    Both panels share the same LogNorm colour scale.
    """
    from matplotlib.colorbar import ColorbarBase

    # Bilateral
    bil = df.filter(pl.col("Bi_Multi").is_in(list(BI_MULTI_BILATERAL)))
    bil = bil.with_columns(
        (pl.col("USD_Commitment") * pl.col("adaptation_share").fill_null(0.0)).alias("_af")
    )
    bil_received = _recipient_sums(bil, "_af")

    # Multi-bi
    multibil = df.filter(pl.col("Bi_Multi").is_in(list(BI_MULTI_MULTIBIL)))
    multibil = multibil.with_columns(
        (pl.col("USD_Commitment") * pl.col("adaptation_share").fill_null(0.0)).alias("_af")
    )
    mb_received = _recipient_sums(multibil, "_af")

    # Shared linear colour scale across both datasets
    all_vals = [v for v in list(bil_received.values()) + list(mb_received.values()) if v > 0]
    vmin = 0.0
    vmax = max(all_vals) if all_vals else 1.0
    norm = mcolors.Normalize(vmin=vmin, vmax=vmax)

    no_data_color = get_color("no_data")
    edge_color = "#aaaaaa"
    cmap = plt.cm.Reds

    fig, axes = plt.subplots(2, 1, figsize=(16, 14))
    fig.subplots_adjust(hspace=0.12, bottom=0.10)

    datasets = [
        (axes[0], bil_received, "Bilateral", f"n = {len(bil):,} bilateral projects (Bi_Multi ∈ {{1,3,7,8}})  ·  Total: USD {sum(bil_received.values())/USD_TO_BILLION:.1f}B"),
        (axes[1], mb_received,  "Multi-bi",  f"n = {len(multibil):,} multi-bi projects (Bi_Multi = 4)  ·  Total: USD {sum(mb_received.values())/USD_TO_BILLION:.1f}B"),
    ]

    for ax, received, label, sub_note in datasets:
        w = world.copy()
        w["_val"] = w["_iso"].map(received)
        has_data = w["_val"].notna() & (w["_val"] > 0)

        w[~has_data].plot(ax=ax, color=no_data_color, edgecolor=edge_color, linewidth=0.3)
        w[has_data].plot(
            column="_val", ax=ax, cmap=cmap, norm=norm,
            edgecolor=edge_color, linewidth=0.3, legend=False,
            missing_kwds={"color": no_data_color},
        )
        ax.set_title(label, fontsize=11, fontweight="bold", pad=6)
        ax.set_xlim(-180, 180)
        ax.set_ylim(-60, 90)
        ax.axis("off")
        ax.text(0.5, -0.02, sub_note, transform=ax.transAxes,
                ha="center", va="top", fontsize=7, color="#555555", style="italic")

    # Shared colorbar
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cbar_ax = fig.add_axes([0.15, 0.05, 0.70, 0.018])
    cb = fig.colorbar(sm, cax=cbar_ax, orientation="horizontal")
    cb.set_label("Weighted adaptation finance received (USD million)", fontsize=8)

    fig.suptitle(
        "Climate adaptation finance — recipient countries (2023)\n"
        "Weighted adaptation finance = adaptation_share × USD_Commitment",
        fontsize=12, fontweight="bold", y=0.98,
    )
    return fig


# ── Runner ─────────────────────────────────────────────────────────────────────

def run(output_dir: Path | None = None) -> dict[str, plt.Figure]:
    if output_dir is None:
        output_dir = OUT_DIR
    output_dir.mkdir(parents=True, exist_ok=True)

    apply_matplotlib_style()

    print("Loading data …")
    df = load_data()
    print(f"  {len(df):,} rows loaded")

    print("Loading shapefile …")
    world = _load_world()

    figures: dict[str, plt.Figure] = {}

    print("Generating fig1: bilateral net adaptation finance …")
    fig = fig1_bilateral_net_adaptation_flows(df, world)
    save_figure(fig, output_dir / "fig1_bilateral_net_adaptation_flows.png")
    figures["fig1_bilateral_net_adaptation_flows"] = fig
    plt.close(fig)

    print("Generating fig2: classifier vs. Rio contrast stacked (donors + recipients) …")
    fig = fig3_classifier_vs_rio_contrast_stacked(df, world)
    save_figure(fig, output_dir / "fig2_classifier_vs_rio_contrast_stacked.png")
    figures["fig2_classifier_vs_rio_contrast_stacked"] = fig
    plt.close(fig)

    print("Generating fig3: stacked bilateral + multi-bi recipients …")
    fig = fig4_stacked_recipients(df, world)
    save_figure(fig, output_dir / "fig3_stacked_recipients.png")
    figures["fig3_stacked_recipients"] = fig
    plt.close(fig)

    print(f"\nAll figures saved to {output_dir}")
    return figures


if __name__ == "__main__":
    run()
