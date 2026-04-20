#!/usr/bin/env python3
"""
Results Section 3 — Mismatch Table.

Produces one combined table (CSV + LaTeX) saved to
    reports/figures/rio_comparison/

Panel A — Classifier-flagged but Rio=0 (false negatives for Rio marker):
  Donors:    US, France, Saudi Arabia, Japan
  Recipient: India
  Filter:    bilateral, any_climate_link=1, ClimateAdaptation=0 or null

Panel B — Rio-flagged but not classifier-flagged (false negatives for classifier):
  Donors:    Netherlands, Australia
  Recipients: South Sudan, Afghanistan, Iraq
  Filter:    bilateral, ClimateAdaptation in {1,2}, any_climate_link=0

Both panels share the same columns. A section header row separates them.
Top-3 sector labels from relevant_sectors (list column), share of projects.

Usage:
    python scripts/results/mismatch_tables.py
"""

from __future__ import annotations

from pathlib import Path
from collections import Counter

import polars as pl

from mt_module.analysis import DataLoader
from mt_module.config import FIGURES_DIR
from mt_module.viz.maps import BI_MULTI_BILATERAL

OUT_DIR = FIGURES_DIR / "rio_comparison"
OUT_DIR.mkdir(parents=True, exist_ok=True)

USD_TO_BILLION = 1e3


# ── Data loading ───────────────────────────────────────────────────────────────

def load_data() -> pl.DataFrame:
    loader = DataLoader()
    df = loader.load_dataset("2023_all")
    return df.filter(
        (pl.col("USD_Commitment") > 0) &
        pl.col("Bi_Multi").is_in(list(BI_MULTI_BILATERAL))
    )


# ── Sector frequency helper ────────────────────────────────────────────────────

def _top_sectors(df: pl.DataFrame, top_n: int = 3) -> list[tuple[str, float]]:
    """
    Count label frequencies in the `relevant_sectors` list column.
    share = (projects containing label) / (total projects in df).
    """
    n_total = len(df)
    if n_total == 0:
        return []

    counter: Counter = Counter()
    for row_labels in df["relevant_sectors"].to_list():
        if row_labels is None:
            continue
        for label in row_labels:
            if label:
                counter[label] += 1

    return [
        (label, count / n_total)
        for label, count in counter.most_common(top_n)
    ]


# ── Row builder ────────────────────────────────────────────────────────────────

def _build_row(label: str, subset: pl.DataFrame, top_n: int = 3) -> dict:
    n   = len(subset)
    usd = subset["USD_Commitment"].sum() / USD_TO_BILLION
    top = _top_sectors(subset, top_n)

    row: dict = {"Group": label, "n_projects": n, "usd_committed_bn": round(usd, 2)}
    for rank, (lbl, share) in enumerate(top, start=1):
        row[f"sector_{rank}"] = f"{lbl} {share:.0%}"
    for rank in range(len(top) + 1, top_n + 1):
        row[f"sector_{rank}"] = "—"
    return row


# ── Combined table ─────────────────────────────────────────────────────────────

def build_combined_table(df: pl.DataFrame) -> pl.DataFrame:
    """
    Returns one DataFrame with rows from both panels, separated by a
    sentinel header row (n_projects = -1) that LaTeX export renders as
    a panel heading + midrule.
    """
    # ── Panel A: classifier=1, Rio=0/null ─────────────────────────────────────
    base_a = df.filter(
        (pl.col("any_climate_link") == 1) &
        (pl.col("ClimateAdaptation").is_null() | (pl.col("ClimateAdaptation") == 0))
    )

    donor_a = {
        "United States": "United States",
        "France":        "France",
        "Saudi Arabia":  "Saudi Arabia",
        "Japan":         "Japan",
    }

    rows: list[dict] = []

    # Panel A header sentinel
    rows.append({"Group": "__PANEL_A__", "n_projects": -1, "usd_committed_bn": 0.0,
                 "sector_1": "", "sector_2": "", "sector_3": ""})

    for display, match in donor_a.items():
        sub = base_a.filter(pl.col("DonorName").str.contains(match))
        rows.append(_build_row(f"Donor: {display}", sub))

    sub = base_a.filter(pl.col("RecipientName").str.contains("India"))
    rows.append(_build_row("Recipient: India", sub))

    # ── Panel B: Rio in {1,2}, classifier=0 ──────────────────────────────────
    base_b = df.filter(
        pl.col("ClimateAdaptation").is_in([1, 2]) &
        (pl.col("any_climate_link") == 0)
    )

    donor_b = {
        "Netherlands": "Netherlands",
        "Australia":   "Australia",
    }
    recipient_b = {
        "South Sudan": "South Sudan",
        "Afghanistan": "Afghanistan",
        "Iraq":        "Iraq",
    }

    # Panel B header sentinel
    rows.append({"Group": "__PANEL_B__", "n_projects": -1, "usd_committed_bn": 0.0,
                 "sector_1": "", "sector_2": "", "sector_3": ""})

    for display, match in donor_b.items():
        sub = base_b.filter(pl.col("DonorName").str.contains(match))
        rows.append(_build_row(f"Donor: {display}", sub))

    for display, match in recipient_b.items():
        sub = base_b.filter(pl.col("RecipientName").str.contains(match))
        rows.append(_build_row(f"Recipient: {display}", sub))

    return pl.DataFrame(rows)


# ── LaTeX export ───────────────────────────────────────────────────────────────

_PANEL_LABELS = {
    "__PANEL_A__": r"\multicolumn{5}{l}{\textit{Panel A: Classifier-flagged (any\_climate\_link=1), Rio marker absent (ClimateAdaptation=0 or missing)}} \\",
    "__PANEL_B__": r"\multicolumn{5}{l}{\textit{Panel B: Rio marker present (ClimateAdaptation$\in\{1,2\}$), not classifier-flagged (any\_climate\_link=0)}} \\",
}

_LATEX_HEADER = r"""\begin{table}[ht]
\centering
\small
\caption{%(caption)s}
\label{%(label)s}
\begin{tabular}{l r r l l l}
\toprule
Group & $n$ & USD (billion) & Sector 1 & Sector 2 & Sector 3 \\
\midrule
"""

_LATEX_FOOTER = r"""\bottomrule
\end{tabular}
\end{table}
"""


def _escape(s: str) -> str:
    for ch in ["_", "&", "%"]:
        s = s.replace(ch, f"\\{ch}")
    return s


def _to_latex(tbl: pl.DataFrame, caption: str, label: str) -> str:
    lines = [_LATEX_HEADER % {"caption": caption, "label": label}]
    first_panel = True
    for row in tbl.iter_rows(named=True):
        group = row["Group"]
        if group in _PANEL_LABELS:
            if not first_panel:
                lines.append(r"\midrule" + "\n")
            lines.append(_PANEL_LABELS[group] + "\n")
            lines.append(r"\midrule" + "\n")
            first_panel = False
            continue

        n  = f"{row['n_projects']:,}"
        usd = f"{row['usd_committed_bn']:.2f}"
        s1  = _escape(row.get("sector_1", "—"))
        s2  = _escape(row.get("sector_2", "—"))
        s3  = _escape(row.get("sector_3", "—"))
        lines.append(f"{group} & {n} & {usd} & {s1} & {s2} & {s3} \\\\\n")

    lines.append(_LATEX_FOOTER)
    return "".join(lines)


# ── Runner ─────────────────────────────────────────────────────────────────────

def run(output_dir: Path | None = None) -> None:
    if output_dir is None:
        output_dir = OUT_DIR
    output_dir.mkdir(parents=True, exist_ok=True)

    print("Loading data …")
    df = load_data()
    print(f"  {len(df):,} bilateral rows loaded")

    print("\nBuilding combined mismatch table …")
    tbl = build_combined_table(df)

    # Drop sentinel rows for CSV export
    csv_tbl = tbl.filter(pl.col("n_projects") >= 0)
    print(csv_tbl)

    csv_tbl.write_csv(output_dir / "table_mismatch.csv")

    latex = _to_latex(
        tbl,
        caption=(
            "Top-3 sector labels for bilateral ODA projects with diverging "
            "classifier and Rio marker signals (2023). "
            r"Panel A: classifier-flagged (any\_climate\_link=1) but Rio marker absent. "
            r"Panel B: Rio marker present (ClimateAdaptation$\in\{1,2\}$) but not classifier-flagged. "
            "Share = fraction of projects in the group carrying that sector label."
        ),
        label="tab:mismatch",
    )
    (output_dir / "table_mismatch.tex").write_text(latex)
    print(f"\n  → saved table_mismatch.{{csv,tex}} to {output_dir}")


if __name__ == "__main__":
    run()
