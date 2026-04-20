#!/usr/bin/env python3
"""
Results Section — Readiness as an Allocating Factor.

Produces publication-quality figures saved to
    reports/figures/readiness_allocation/

Research question:
    After controlling for vulnerability, does higher governance/economic
    readiness predict *more* adaptation finance received?

    A positive readiness coefficient (controlling for vulnerability) would
    indicate that donors systematically favour better-governed, more
    "absorptive-capacity" countries — a potential misallocation relative to
    need.  A negative or null coefficient would suggest donors allocate on
    need.

Methodology:
    Finance proxy: same vulnerability-unweighted measure as vulnerability_finance.py
        raw_adapt_usd_pc = Σ (USD_Commitment × raw_adapt_share) / population
        raw_adapt_share  = Σ A(s) / N_touched   (no V weighting)

    We log10-transform the per-capita finance before regression.

    Three figures:
    1. fig1_readiness_finance_scatter.png
         Raw scatter: ND-GAIN readiness vs. log10(adapt_finance_pc).
         Points sized by total ODA.  OLS regression line + r/p annotation.

    2. fig2_partial_regression_plot.png
         Added-variable (partial regression) plot:
             X residual = readiness | vulnerability  (regress readiness on vulnerability, take residuals)
             Y residual = log10(finance_pc) | vulnerability  (regress log-finance on vulnerability, take residuals)
         This isolates the unique readiness effect after removing the shared
         variance with vulnerability.
         Includes OLS line + r/p annotation on the residual scale.

    3. fig3_ols_coefficient_summary.png
         Coefficient plot from the full OLS model:
             log10(finance_pc) ~ vulnerability + readiness + log10(gdp_pc)
         Displays standardised coefficients ± 95% CI so magnitudes are comparable.
         GDP per capita is included as a third control (wealthier countries may
         receive less ODA on need grounds but have higher absorptive capacity).

Usage:
    python scripts/results/readiness_allocation.py

All figures are saved at 300 DPI.
To change styling globally edit config_analysis/style_config.yaml.
"""

from __future__ import annotations

import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import pandas as pd
import polars as pl
from scipy import stats

from mt_module.analysis import (
    DataLoader,
    load_gdp,
    load_population,
    load_readiness,
    load_vulnerability,
)
from mt_module.config import FIGURES_DIR
from mt_module.viz.scatter import add_regression_line
from mt_module.viz.style import (
    apply_matplotlib_style,
    get_color,
    get_colors,
    save_figure,
)

warnings.filterwarnings("ignore", category=UserWarning)

# ── Output directory ───────────────────────────────────────────────────────────
OUT_DIR = FIGURES_DIR / "readiness_allocation"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# ── Constants ──────────────────────────────────────────────────────────────────
SECTOR_VULN_STEM: dict[str, str] = {
    "food":           "food",
    "water":          "water",
    "health":         "health",
    "ecosystem":      "ecosystems",
    "human_habitat":  "habitat",
    "infrastructure": "infrastructure",
}
USD_M_TO_USD = 1e6


# ── Data loading & preparation ─────────────────────────────────────────────────

def load_data() -> pl.DataFrame:
    """Load 2023 classified CRS dataset (commitment > 0 only)."""
    loader = DataLoader()
    df = loader.load_dataset("2023_all")
    return df.filter(pl.col("USD_Commitment") > 0)


def compute_raw_adapt_share(df: pl.DataFrame) -> pl.DataFrame:
    """
    Add ``raw_adapt_share`` — unweighted adaptation share (no ND-GAIN V weighting).
    Mirrors the same function in vulnerability_finance.py.
    """
    adapt_cols = [f"{s}_adapt" for s in SECTOR_VULN_STEM if f"{s}_adapt" in df.columns]
    tag_cols   = [s for s in SECTOR_VULN_STEM if s in df.columns]

    if not adapt_cols or not tag_cols:
        any_adapt = pl.any_horizontal(*[pl.col(s) == 1 for s in tag_cols])
        return df.with_columns(any_adapt.cast(pl.Float64).alias("raw_adapt_share"))

    n_touched = pl.sum_horizontal(*[pl.col(t).cast(pl.Int32) for t in tag_cols])
    n_adapt   = pl.sum_horizontal(*[pl.col(a).cast(pl.Int32) for a in adapt_cols])
    raw_share = pl.when(n_touched > 0).then(
        n_adapt.cast(pl.Float64) / n_touched.cast(pl.Float64)
    ).otherwise(0.0)

    return df.with_columns(raw_share.alias("raw_adapt_share"))


def build_analysis_table(df: pl.DataFrame) -> pd.DataFrame:
    """
    Build a cross-sectional country-level table for 2023.

    Columns:
        ISO3, raw_adapt_usd_m, total_usd_m,
        vulnerability, readiness, population, gdp_pc,
        adapt_pc (USD), log_adapt_pc (log10 USD)
    """
    # Country-level finance aggregation
    df2 = df.filter(
        pl.col("DERecipientcode").is_not_null()
        & ~pl.col("DERecipientcode").str.contains("_")
    )
    fin = (
        df2
        .group_by("DERecipientcode")
        .agg([
            (pl.col("USD_Commitment") * pl.col("raw_adapt_share")).sum().alias("raw_adapt_usd_m"),
            pl.col("USD_Commitment").sum().alias("total_usd_m"),
        ])
        .rename({"DERecipientcode": "ISO3"})
        .to_pandas()
    )

    # ND-GAIN 2023 cross-sections
    vuln23 = load_vulnerability()
    vuln23 = vuln23[vuln23["year"] == 2023][["ISO3", "vulnerability"]]

    read23 = load_readiness()
    read23 = read23[read23["year"] == 2023][["ISO3", "readiness"]]

    pop23  = load_population()
    pop23  = pop23[pop23["year"] == 2023][["ISO3", "population"]]

    gdp23  = load_gdp()
    gdp23  = gdp23[gdp23["year"] == 2023][["ISO3", "gdp_pc"]]

    merged = (
        fin
        .merge(vuln23, on="ISO3", how="inner")
        .merge(read23, on="ISO3", how="left")
        .merge(pop23,  on="ISO3", how="left")
        .merge(gdp23,  on="ISO3", how="left")
    )

    merged = merged[merged["population"] > 0].copy()
    merged["adapt_pc"] = (merged["raw_adapt_usd_m"] * USD_M_TO_USD) / merged["population"]
    merged = merged[merged["adapt_pc"] > 0].copy()
    merged["log_adapt_pc"] = np.log10(merged["adapt_pc"])
    merged = merged.dropna(subset=["vulnerability", "readiness", "log_adapt_pc"])

    return merged.reset_index(drop=True)


# ── Figure 1: Readiness vs. finance raw scatter ───────────────────────────────

def fig1_readiness_finance_scatter(data: pd.DataFrame) -> plt.Figure:
    """
    Scatter: ND-GAIN readiness vs. adaptation finance per capita (log scale).
    Points sized by total ODA committed.
    """
    x    = data["readiness"].values
    y_pc = data["adapt_pc"].values
    y_log = data["log_adapt_pc"].values
    size  = np.sqrt(data["total_usd_m"].clip(lower=0)) * 0.4 + 8

    primary = get_color("primary")
    accent  = get_color("accent")

    fig, ax = plt.subplots(figsize=(10, 6))

    ax.scatter(x, y_pc, s=size, c=primary, alpha=0.55,
               linewidths=0.3, edgecolors="white", zorder=3)

    # Regression line on log scale
    mask = np.isfinite(x) & np.isfinite(y_log)
    if mask.sum() >= 3:
        slope, intercept, r, p, _ = stats.linregress(x[mask], y_log[mask])
        x_line = np.linspace(x[mask].min(), x[mask].max(), 200)
        ax.plot(x_line, 10 ** (slope * x_line + intercept),
                color="#333333", linewidth=1.5, linestyle="--", alpha=0.8, zorder=3)
        p_str = "p < 0.001" if p < 0.001 else f"p = {p:.3f}"
        ax.text(0.97, 0.05, f"r = {r:.3f}  ({p_str})  n = {mask.sum()}",
                transform=ax.transAxes, ha="right", va="bottom", fontsize=9,
                bbox=dict(boxstyle="round,pad=0.3", fc="white", alpha=0.7, ec="none"))

    ax.set_yscale("log")
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(
        lambda v, _: f"${v:,.0f}" if v >= 1 else f"${v:.2f}"
    ))
    ax.set_xlabel("ND-GAIN Readiness Score (2023)\n(higher = more ready/better governance)", fontsize=11)
    ax.set_ylabel("Adaptation Finance per Capita (USD, log scale)", fontsize=11)
    ax.set_title(
        "Readiness vs. Adaptation Finance per Capita — CRS 2023\n"
        "(unadjusted — does not yet control for vulnerability)",
        fontsize=12, pad=10,
    )

    # Size legend
    for ref_usd, label in [(10, "$10M"), (100, "$100M"), (1000, "$1B")]:
        ax.scatter([], [], s=np.sqrt(ref_usd) * 0.4 + 8,
                   c=primary, alpha=0.55, label=f"Total ODA {label}", edgecolors="white")
    ax.legend(fontsize=8, framealpha=0.9, title="Bubble size", title_fontsize=8)

    ax.spines[["top", "right"]].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(linestyle="--", alpha=0.25, linewidth=0.5)
    fig.tight_layout()
    return fig


# ── Figure 2: Added-variable / partial regression plot ────────────────────────

def fig2_partial_regression_plot(data: pd.DataFrame) -> plt.Figure:
    """
    Added-variable plot: readiness effect after partialling out vulnerability.

    e(readiness | vulnerability) vs. e(log_finance_pc | vulnerability)

    Interpretation:
        The slope of the fitted line in this residual space equals exactly the
        OLS coefficient on readiness in the multiple regression
            log_finance_pc ~ vulnerability + readiness.
        A positive slope means higher readiness predicts more finance after
        controlling for need (vulnerability).
    """
    primary = get_color("primary")
    accent  = get_color("accent")

    vuln = data["vulnerability"].values
    read = data["readiness"].values
    y    = data["log_adapt_pc"].values

    def residuals(outcome, predictor):
        mask = np.isfinite(outcome) & np.isfinite(predictor)
        slope, intercept, *_ = stats.linregress(predictor[mask], outcome[mask])
        resid = np.full_like(outcome, np.nan)
        resid[mask] = outcome[mask] - (slope * predictor[mask] + intercept)
        return resid

    e_read = residuals(read, vuln)
    e_y    = residuals(y,    vuln)

    mask = np.isfinite(e_read) & np.isfinite(e_y)
    n = mask.sum()

    fig, ax = plt.subplots(figsize=(9, 6))

    ax.scatter(e_read[mask], e_y[mask], s=18, c=primary, alpha=0.55,
               linewidths=0.3, edgecolors="white", zorder=3)

    if n >= 3:
        slope, intercept, r, p, se = stats.linregress(e_read[mask], e_y[mask])
        # 95% CI
        t_crit = stats.t.ppf(0.975, df=n - 2)
        ci_lo = slope - t_crit * se
        ci_hi = slope + t_crit * se

        x_line = np.linspace(e_read[mask].min(), e_read[mask].max(), 200)
        ax.plot(x_line, slope * x_line + intercept,
                color="#333333", linewidth=1.8, linestyle="--", alpha=0.85, zorder=3)

        p_str = "p < 0.001" if p < 0.001 else f"p = {p:.3f}"
        ax.text(
            0.97, 0.05,
            f"Partial r = {r:.3f}  ({p_str})  n = {n}\n"
            f"β = {slope:.3f}  95% CI [{ci_lo:.3f}, {ci_hi:.3f}]",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=9,
            bbox=dict(boxstyle="round,pad=0.3", fc="white", alpha=0.8, ec="none"),
        )

    ax.axhline(0, color="#AAAAAA", linewidth=0.8, linestyle="-")
    ax.axvline(0, color="#AAAAAA", linewidth=0.8, linestyle="-")

    ax.set_xlabel(
        "Residual: Readiness | Vulnerability\n"
        "(readiness after removing shared variance with vulnerability)",
        fontsize=11,
    )
    ax.set_ylabel(
        "Residual: log₁₀(Finance per Capita) | Vulnerability\n"
        "(finance after removing shared variance with vulnerability)",
        fontsize=11,
    )
    ax.set_title(
        "Added-Variable Plot — Readiness Effect Controlling for Vulnerability\n"
        "Slope = OLS coefficient on readiness in bivariate model",
        fontsize=12, pad=10,
    )
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(linestyle="--", alpha=0.25, linewidth=0.5)
    fig.tight_layout()
    return fig


# ── Figure 3: OLS coefficient summary plot ────────────────────────────────────

def fig3_ols_coefficient_summary(data: pd.DataFrame) -> plt.Figure:
    """
    Standardised OLS coefficient plot for the full model:
        log10(finance_pc) ~ vulnerability + readiness + log10(gdp_pc)

    Only countries with non-null gdp_pc are used.  Coefficients are
    standardised (z-scored predictors) so their magnitudes are directly
    comparable.  Error bars show 95% CI.
    """
    primary = get_color("primary")
    accent  = get_color("accent")
    blues   = get_colors("blues")

    # Subset to complete cases
    sub = data.dropna(subset=["vulnerability", "readiness", "gdp_pc", "log_adapt_pc"]).copy()
    sub = sub[sub["gdp_pc"] > 0].copy()
    sub["log_gdp_pc"] = np.log10(sub["gdp_pc"])

    predictors = {
        "Vulnerability\n(ND-GAIN 2023)":   "vulnerability",
        "Readiness\n(ND-GAIN 2023)":       "readiness",
        "log₁₀(GDP per capita)\n(control)": "log_gdp_pc",
    }

    y = sub["log_adapt_pc"].values

    # Standardise predictors
    X_raw = np.column_stack([sub[col].values for col in predictors.values()])
    X_means = X_raw.mean(axis=0)
    X_stds  = X_raw.std(axis=0, ddof=1)
    X_std   = (X_raw - X_means) / X_stds

    # Add intercept
    n, k = X_std.shape
    X_full = np.column_stack([np.ones(n), X_std])

    # OLS via normal equations
    beta_hat = np.linalg.lstsq(X_full, y, rcond=None)[0]
    y_hat    = X_full @ beta_hat
    resid    = y - y_hat
    s2       = resid @ resid / (n - k - 1)
    cov_beta = s2 * np.linalg.inv(X_full.T @ X_full)
    se_beta  = np.sqrt(np.diag(cov_beta))

    # Extract slope coefficients (skip intercept at index 0)
    coefs = beta_hat[1:]
    ses   = se_beta[1:]
    t_crit = stats.t.ppf(0.975, df=n - k - 1)
    ci_lo  = coefs - t_crit * ses
    ci_hi  = coefs + t_crit * ses
    t_stats = coefs / ses
    p_vals  = 2 * stats.t.sf(np.abs(t_stats), df=n - k - 1)

    labels = list(predictors.keys())
    y_pos  = np.arange(len(labels))

    # Colour: significant (p < 0.05) → primary blue; not → light grey
    colors = [primary if p < 0.05 else "#AAAAAA" for p in p_vals]

    fig, ax = plt.subplots(figsize=(9, 4.5))

    ax.axvline(0, color="#AAAAAA", linewidth=1.0, linestyle="-", zorder=1)

    for i, (coef, lo, hi, col, p) in enumerate(zip(coefs, ci_lo, ci_hi, colors, p_vals)):
        ax.plot([lo, hi], [i, i], color=col, linewidth=2.5, solid_capstyle="round", zorder=2)
        ax.scatter([coef], [i], s=60, color=col, zorder=3)
        # Annotation: coefficient + p-value
        p_str = "p < 0.001" if p < 0.001 else f"p = {p:.3f}"
        ax.text(hi + 0.01, i, f"  β = {coef:.3f}  ({p_str})",
                va="center", ha="left", fontsize=9, color="#333333")

    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=10)
    ax.set_xlabel("Standardised OLS Coefficient (β)", fontsize=11)
    ax.set_title(
        f"Predictors of log₁₀(Adaptation Finance per Capita)  —  n = {n}\n"
        "Model: log₁₀(finance pc) ~ vulnerability + readiness + log₁₀(GDP pc)",
        fontsize=11, pad=10,
    )
    ax.set_xlim(ax.get_xlim()[0], ax.get_xlim()[1] + 0.55)

    # Legend for significance
    ax.scatter([], [], s=40, color=primary,    label="p < 0.05 (significant)")
    ax.scatter([], [], s=40, color="#AAAAAA",  label="p ≥ 0.05 (not significant)")
    ax.legend(fontsize=8.5, framealpha=0.9, loc="lower right")

    ax.spines[["top", "right"]].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis="x", linestyle="--", alpha=0.25, linewidth=0.5)
    fig.tight_layout()
    return fig


# ── Runner ─────────────────────────────────────────────────────────────────────

def run(output_dir: Path | None = None) -> dict[str, plt.Figure]:
    """
    Generate all readiness-as-allocating-factor figures.

    Args:
        output_dir: Where to save PNGs. Defaults to reports/figures/readiness_allocation/.

    Returns:
        Dict mapping figure names to Figure objects (useful in notebooks).
    """
    if output_dir is None:
        output_dir = OUT_DIR
    output_dir.mkdir(parents=True, exist_ok=True)

    apply_matplotlib_style()

    print("Loading CRS data …")
    df = load_data()
    print(f"  {len(df):,} projects loaded")

    print("Computing unweighted adaptation shares …")
    df = compute_raw_adapt_share(df)

    print("Building country analysis table (vulnerability + readiness + GDP) …")
    data = build_analysis_table(df)
    print(f"  {len(data):,} countries with complete data")

    figures: dict[str, plt.Figure] = {}

    print("Generating fig1: readiness vs. finance raw scatter …")
    fig = fig1_readiness_finance_scatter(data)
    save_figure(fig, output_dir / "fig1_readiness_finance_scatter.png")
    figures["fig1_readiness_finance_scatter"] = fig
    plt.close(fig)

    print("Generating fig2: added-variable (partial regression) plot …")
    fig = fig2_partial_regression_plot(data)
    save_figure(fig, output_dir / "fig2_partial_regression_plot.png")
    figures["fig2_partial_regression_plot"] = fig
    plt.close(fig)

    print("Generating fig3: OLS coefficient summary …")
    fig = fig3_ols_coefficient_summary(data)
    save_figure(fig, output_dir / "fig3_ols_coefficient_summary.png")
    figures["fig3_ols_coefficient_summary"] = fig
    plt.close(fig)

    print(f"\nAll figures saved to {output_dir}")
    return figures


if __name__ == "__main__":
    run()
