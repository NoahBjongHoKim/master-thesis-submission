"""Choropleth world map plotting functions with consistent styling."""

from pathlib import Path
from typing import Literal, Optional

import geopandas as gpd
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import polars as pl
import yaml

from mt_module.config import PROJ_ROOT
from mt_module.viz.style import apply_style, get_style_config


# ── Paths ─────────────────────────────────────────────────────────────────────

SHAPEFILE = (
    PROJ_ROOT
    / "data/external/mapfiles/ne_110m_admin_0_countries"
    / "ne_110m_admin_0_countries.shp"
)
RECIPIENT_MAPPING_FILE = PROJ_ROOT / "config_analysis" / "recipient_country_mapping.yaml"
DONOR_MAPPING_FILE = PROJ_ROOT / "config_analysis" / "donor_mapping.yaml"

# ISO_A3 column in the Natural Earth shapefile
_ISO_COL = "ISO_A3"

ScaleType = Literal["log", "linear"]

# ── Mapping helpers ────────────────────────────────────────────────────────────

_recipient_cache: Optional[tuple] = None
_donor_cache: Optional[tuple] = None


def _load_recipient_mapping() -> tuple[dict[str, str], dict[str, list[str]], set[str]]:
    """
    Load recipient-to-ISO3 mapping from YAML (cached after first load).

    Returns:
        countries: {RecipientName -> ISO3}
        regions:   {RegionName   -> [ISO3, ...]}
        skip:      set of RecipientName values to ignore
    """
    global _recipient_cache
    if _recipient_cache is not None:
        return _recipient_cache

    with open(RECIPIENT_MAPPING_FILE, "r") as f:
        cfg = yaml.safe_load(f)

    countries: dict[str, str] = cfg.get("countries", {})

    raw_regions: dict = cfg.get("regions", {})
    regions: dict[str, list[str]] = {}
    for name, value in raw_regions.items():
        if isinstance(value, list):
            codes: list[str] = []
            for item in value:
                codes.extend(str(item).replace("-", " ").split())
        else:
            codes = str(value).replace("-", " ").split()
        regions[name] = [c for c in codes if len(c) == 3]

    skip: set[str] = set(cfg.get("skip", []))
    _recipient_cache = (countries, regions, skip)
    return _recipient_cache


def _load_donor_mapping() -> tuple[dict[str, str], set[str]]:
    """
    Load donor-to-ISO3 mapping from YAML (cached after first load).

    Returns:
        countries:    {DonorName -> ISO3}  (bilateral donors)
        multilateral: set of multilateral institution names (skip in maps)
    """
    global _donor_cache
    if _donor_cache is not None:
        return _donor_cache

    with open(DONOR_MAPPING_FILE, "r") as f:
        cfg = yaml.safe_load(f)

    countries: dict[str, str] = cfg.get("countries", {})
    multilateral: set[str] = set(cfg.get("multilateral", []))
    _donor_cache = (countries, multilateral)
    return _donor_cache


def _name_to_iso3s(
    name: str,
    countries: dict[str, str],
    regions: dict[str, list[str]] | None = None,
) -> list[str]:
    """Map a name to one or more ISO-3 codes. Returns [] if not found."""
    if name in countries:
        return [countries[name]]
    if regions and name in regions:
        return regions[name]
    return []


# ── Aggregation functions ─────────────────────────────────────────────────────

def build_recipient_counts(
    df: pl.DataFrame,
    sector: str,
    recipient_col: str = "RecipientName",
) -> dict[str, float]:
    """
    Count project occurrences per ISO3 code for rows where `sector` == 1.

    Regional recipients distribute weight equally across their member countries
    (fractional counting avoids inflation of regional entries).

    Args:
        df:            DataFrame containing sector flag and recipient columns.
        sector:        Binary column name (1 = project belongs to this sector).
        recipient_col: Column holding recipient country/region names.

    Returns:
        {ISO3: project_count (float)} — only countries with count > 0.
    """
    countries, regions, skip = _load_recipient_mapping()

    subset = df.filter(pl.col(sector) == 1).select(recipient_col)
    counts: dict[str, float] = {}

    for (recipient,) in subset.iter_rows():
        name = str(recipient).strip() if recipient is not None else ""
        if not name or name in skip:
            continue
        iso3s = _name_to_iso3s(name, countries, regions)
        if not iso3s:
            continue
        weight = 1.0 / len(iso3s)
        for code in iso3s:
            counts[code] = counts.get(code, 0.0) + weight

    return counts


# Keep the old name as an alias for backwards compatibility
build_country_counts = build_recipient_counts


def build_donor_counts(
    df: pl.DataFrame,
    donor_col: str = "DonorName",
    value_col: str = "USD_Disbursement",
    sector_cols: Optional[list[str]] = None,
) -> dict[str, float]:
    """
    Count projects per donor ISO3 code (bilateral donors only).

    A project is counted when at least one sector column is flagged (== 1).
    Multilateral institutions are excluded from the map counts.

    Args:
        df:          DataFrame with donor and sector columns.
        donor_col:   Column holding donor names.
        value_col:   Not used here — see build_donor_disbursements for amounts.
        sector_cols: Binary sector columns; defaults to all eight sectors.

    Returns:
        {ISO3: project_count (int)} — bilateral donors only.
    """
    if sector_cols is None:
        sector_cols = ["health", "water", "food", "infrastructure",
                       "human_habitat", "ecosystem", "other", "general"]

    countries, _ = _load_donor_mapping()

    # A row counts if at least one sector is flagged
    existing = [c for c in sector_cols if c in df.columns]
    any_sector = pl.any_horizontal(*[pl.col(c) == 1 for c in existing])
    subset = df.filter(any_sector).select(donor_col)

    counts: dict[str, float] = {}
    for (donor,) in subset.iter_rows():
        name = str(donor).strip() if donor is not None else ""
        iso3s = _name_to_iso3s(name, countries)
        if not iso3s:
            continue
        for code in iso3s:
            counts[code] = counts.get(code, 0.0) + 1.0

    return counts


def build_donor_disbursements(
    df: pl.DataFrame,
    donor_col: str = "DonorName",
    value_col: str = "USD_Disbursement",
    sector_cols: Optional[list[str]] = None,
) -> dict[str, float]:
    """
    Sum total disbursements per donor ISO3 code (bilateral donors only).

    Args:
        df:          DataFrame with donor, disbursement, and sector columns.
        donor_col:   Column holding donor names.
        value_col:   Column with disbursement amounts.
        sector_cols: Binary sector columns; defaults to all eight sectors.

    Returns:
        {ISO3: total_disbursement (float)} — bilateral donors only.
    """
    if sector_cols is None:
        sector_cols = ["health", "water", "food", "infrastructure",
                       "human_habitat", "ecosystem", "other", "general"]

    countries, _ = _load_donor_mapping()

    existing = [c for c in sector_cols if c in df.columns]
    any_sector = pl.any_horizontal(*[pl.col(c) == 1 for c in existing])
    subset = df.filter(any_sector).select([donor_col, value_col])

    disbursements: dict[str, float] = {}
    for donor, amount in subset.iter_rows():
        name = str(donor).strip() if donor is not None else ""
        iso3s = _name_to_iso3s(name, countries)
        if not iso3s:
            continue
        value = float(amount) if amount is not None else 0.0
        for code in iso3s:
            disbursements[code] = disbursements.get(code, 0.0) + value

    return disbursements


def build_multilateral_counts(
    df: pl.DataFrame,
    donor_col: str = "DonorName",
    value_col: str = "USD_Disbursement",
    sector_cols: Optional[list[str]] = None,
) -> tuple[dict[str, int], dict[str, float]]:
    """
    Count projects and sum disbursements per multilateral institution.

    A project is counted when at least one sector column is flagged (== 1).
    Bilateral (country) donors are excluded.

    Args:
        df:          DataFrame with donor, disbursement, and sector columns.
        donor_col:   Column holding donor names.
        value_col:   Column with disbursement amounts.
        sector_cols: Binary sector columns; defaults to all eight sectors.

    Returns:
        projects:     {institution_name: project_count}
        disbursements:{institution_name: total_usd}
    """
    if sector_cols is None:
        sector_cols = ["health", "water", "food", "infrastructure",
                       "human_habitat", "ecosystem", "other", "general"]

    countries, multilateral = _load_donor_mapping()

    existing = [c for c in sector_cols if c in df.columns]
    any_sector = pl.any_horizontal(*[pl.col(c) == 1 for c in existing])
    subset = df.filter(any_sector).select([donor_col, value_col])

    projects: dict[str, int] = {}
    disbursements: dict[str, float] = {}

    for donor, amount in subset.iter_rows():
        name = str(donor).strip() if donor is not None else ""
        if name not in multilateral:
            continue
        val = float(amount) if amount is not None else 0.0
        projects[name] = projects.get(name, 0) + 1
        disbursements[name] = disbursements.get(name, 0.0) + val

    return projects, disbursements


def compute_bilateral_multilateral_share(
    df: pl.DataFrame,
    donor_col: str = "DonorName",
    value_col: str = "USD_Disbursement",
    sector_cols: Optional[list[str]] = None,
) -> dict:
    """
    Compute the share of bilateral vs. multilateral aid in the dataset.

    A project is counted when at least one sector column is flagged (== 1).

    Args:
        df:          DataFrame with donor, disbursement, and sector columns.
        donor_col:   Column holding donor names.
        value_col:   Column with disbursement amounts.
        sector_cols: Binary sector columns; defaults to all eight sectors.

    Returns:
        dict with keys:
          bilateral_projects, multilateral_projects, unknown_projects,
          bilateral_disbursement, multilateral_disbursement, unknown_disbursement,
          bilateral_project_share, multilateral_project_share,
          bilateral_disbursement_share, multilateral_disbursement_share
    """
    if sector_cols is None:
        sector_cols = ["health", "water", "food", "infrastructure",
                       "human_habitat", "ecosystem", "other", "general"]

    countries, multilateral = _load_donor_mapping()

    existing = [c for c in sector_cols if c in df.columns]
    any_sector = pl.any_horizontal(*[pl.col(c) == 1 for c in existing])
    subset = df.filter(any_sector).select([donor_col, value_col])

    bil_proj = mul_proj = unk_proj = 0
    bil_disb = mul_disb = unk_disb = 0.0

    for donor, amount in subset.iter_rows():
        name = str(donor).strip() if donor is not None else ""
        val = float(amount) if amount is not None else 0.0
        if name in countries:
            bil_proj += 1
            bil_disb += val
        elif name in multilateral:
            mul_proj += 1
            mul_disb += val
        else:
            unk_proj += 1
            unk_disb += val

    total_proj = bil_proj + mul_proj + unk_proj
    total_disb = bil_disb + mul_disb + unk_disb

    return {
        "bilateral_projects": bil_proj,
        "multilateral_projects": mul_proj,
        "unknown_projects": unk_proj,
        "total_projects": total_proj,
        "bilateral_disbursement": bil_disb,
        "multilateral_disbursement": mul_disb,
        "unknown_disbursement": unk_disb,
        "total_disbursement": total_disb,
        "bilateral_project_share": bil_proj / total_proj if total_proj else 0.0,
        "multilateral_project_share": mul_proj / total_proj if total_proj else 0.0,
        "bilateral_disbursement_share": bil_disb / total_disb if total_disb else 0.0,
        "multilateral_disbursement_share": mul_disb / total_disb if total_disb else 0.0,
    }


# ── Internal choropleth helper ────────────────────────────────────────────────

def _choropleth(
    counts: dict[str, float],
    title: str,
    legend_label: str,
    scale: ScaleType,
    ax: plt.Axes,
    cmap: str,
    no_data_color: str,
    edge_color: str,
) -> plt.Axes:
    world = gpd.read_file(SHAPEFILE)
    world["_count"] = world[_ISO_COL].map(counts).fillna(0.0)

    # Countries with no data
    world[world["_count"] == 0].plot(
        ax=ax, color=no_data_color, edgecolor=edge_color, linewidth=0.3,
    )

    aid_world = world[world["_count"] > 0]
    if not aid_world.empty:
        vmin = aid_world["_count"].min()
        vmax = aid_world["_count"].max()

        if scale == "log":
            norm = mcolors.LogNorm(vmin=max(vmin, 1), vmax=max(vmax, 2))
            label = f"{legend_label} (log scale)"
        else:
            norm = mcolors.Normalize(vmin=0, vmax=vmax)
            label = legend_label

        aid_world.plot(
            column="_count",
            ax=ax,
            cmap=cmap,
            norm=norm,
            edgecolor=edge_color,
            linewidth=0.3,
            legend=True,
            legend_kwds={
                "label": label,
                "orientation": "horizontal",
                "shrink": 0.5,
                "pad": 0.02,
            },
        )

    ax.set_title(title, pad=14)
    ax.axis("off")
    return ax


# ── Public plot functions ──────────────────────────────────────────────────────

@apply_style
def plot_recipient_world_map(
    counts: dict[str, float],
    title: str,
    ax: Optional[plt.Axes] = None,
    scale: ScaleType = "log",
    cmap: str = "YlOrRd",
    no_data_color: str = "#e8e8e8",
    edge_color: str = "#aaaaaa",
) -> plt.Axes:
    """
    Render a choropleth world map of aid recipient countries.

    Args:
        counts:        {ISO3: project_count} from build_recipient_counts().
        title:         Map title.
        ax:            Matplotlib axes to draw on (creates new figure if None).
        scale:         ``"log"`` (default) or ``"linear"`` colour scale.
        cmap:          Matplotlib colormap name.
        no_data_color: Fill colour for countries with zero aid projects.
        edge_color:    Country border colour.

    Returns:
        Matplotlib axes object.

    Example:
        >>> counts = build_recipient_counts(df, sector='health')
        >>> fig, ax = plt.subplots(figsize=(16, 9))
        >>> plot_recipient_world_map(counts, title='Health recipients', ax=ax)
        >>> plt.show()
    """
    config = get_style_config()
    figsize = config.get("figure", {}).get("figsize", [16, 9])
    if ax is None:
        _, ax = plt.subplots(figsize=figsize)

    return _choropleth(
        counts, title, "Number of projects",
        scale, ax, cmap, no_data_color, edge_color,
    )


@apply_style
def plot_donor_world_map(
    counts: dict[str, float],
    title: str,
    ax: Optional[plt.Axes] = None,
    scale: ScaleType = "log",
    legend_label: str = "Value",
    cmap: str = "Blues",
    no_data_color: str = "#e8e8e8",
    edge_color: str = "#aaaaaa",
) -> plt.Axes:
    """
    Render a choropleth world map of bilateral aid donor countries.

    Args:
        counts:        {ISO3: value} from build_donor_counts() or
                       build_donor_disbursements().
        title:         Map title.
        ax:            Matplotlib axes to draw on (creates new figure if None).
        scale:         ``"log"`` (default) or ``"linear"`` colour scale.
        legend_label:  Label for the colour bar (e.g. "Projects" or "USD").
        cmap:          Matplotlib colormap name.
        no_data_color: Fill colour for non-donor countries.
        edge_color:    Country border colour.

    Returns:
        Matplotlib axes object.

    Example:
        >>> counts = build_donor_counts(df)
        >>> fig, ax = plt.subplots(figsize=(16, 9))
        >>> plot_donor_world_map(counts, title='Donor countries', ax=ax)
        >>> plt.show()
    """
    config = get_style_config()
    figsize = config.get("figure", {}).get("figsize", [16, 9])
    if ax is None:
        _, ax = plt.subplots(figsize=figsize)

    return _choropleth(
        counts, title, legend_label,
        scale, ax, cmap, no_data_color, edge_color,
    )
