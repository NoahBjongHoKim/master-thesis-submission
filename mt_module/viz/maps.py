"""Choropleth world map plotting functions with consistent styling."""

from pathlib import Path
from typing import Literal, Optional

import geopandas as gpd
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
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
DONOR_MAPPING_FILE     = PROJ_ROOT / "config_analysis" / "donor_mapping.yaml"

# ISO_A3 column in the Natural Earth shapefile
_ISO_COL = "ISO_A3"

ScaleType = Literal["log", "linear"]

# OECD Bi_Multi codes → broad category
# 1  = bilateral
# 3  = bilateral / public-private
# 4  = multilateral (intergovernmental)
# 6  = private (foundations, NGOs, lotteries)
# 7  = bilateral earmarked to multilateral
# 8  = bilateral – private funds mobilised
BI_MULTI_BILATERAL    = {1, 3, 7, 8}
BI_MULTI_MULTILATERAL = {4}
BI_MULTI_PRIVATE      = {6}

# EU Institutions report as Bi_Multi=1 (bilateral) but have no country polygon.
# They are kept in the bilateral aggregates but shown in a sidebar on the map.
EU_DONOR_NAME = "EU Institutions"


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


def _load_donor_mapping() -> dict[str, str]:
    """
    Load donor-name-to-ISO3 mapping from YAML (cached after first load).

    Only sovereign-country donors are in this file; it is used solely to
    convert a DonorName to its ISO3 code for choropleth colouring.
    Classification (bilateral / multilateral / private) now comes from the
    OECD Bi_Multi column, not from this mapping.

    Returns:
        {DonorName -> ISO3}
    """
    global _donor_cache
    if _donor_cache is not None:
        return _donor_cache

    with open(DONOR_MAPPING_FILE, "r") as f:
        cfg = yaml.safe_load(f)

    countries: dict[str, str] = cfg.get("countries", {})
    _donor_cache = countries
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


def _bi_multi_category(code) -> str:
    """Return 'bilateral', 'multilateral', 'private', or 'unknown'."""
    try:
        c = int(code)
    except (TypeError, ValueError):
        return "unknown"
    if c in BI_MULTI_BILATERAL:
        return "bilateral"
    if c in BI_MULTI_MULTILATERAL:
        return "multilateral"
    if c in BI_MULTI_PRIVATE:
        return "private"
    return "unknown"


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
    bi_multi_col: str = "Bi_Multi",
    sector_cols: Optional[list[str]] = None,
) -> tuple[dict[str, float], dict[str, float]]:
    """
    Count projects per donor ISO3 code for bilateral donors (OECD Bi_Multi ∈ {1,3,7,8}).

    EU Institutions are included in the bilateral total but cannot be placed on
    the choropleth (no country polygon); they are returned separately so the
    caller can render a sidebar annotation.

    Args:
        df:           DataFrame with donor, Bi_Multi, and sector columns.
        donor_col:    Column holding donor names.
        bi_multi_col: OECD flow-type column (integer codes).
        sector_cols:  Binary sector columns; defaults to all eight sectors.

    Returns:
        country_counts: {ISO3: project_count}  — mappable sovereign donors
        eu_counts:      {"EU Institutions": project_count}  — sidebar entry
    """
    if sector_cols is None:
        sector_cols = ["health", "water", "food", "infrastructure",
                       "human_habitat", "ecosystem", "other", "general"]

    iso3_map = _load_donor_mapping()

    existing = [c for c in sector_cols if c in df.columns]
    any_sector = pl.any_horizontal(*[pl.col(c) == 1 for c in existing])
    subset = df.filter(any_sector).select([donor_col, bi_multi_col])

    country_counts: dict[str, float] = {}
    eu_counts: dict[str, float] = {}

    for donor, bm in subset.iter_rows():
        name = str(donor).strip() if donor is not None else ""
        if _bi_multi_category(bm) != "bilateral":
            continue
        if name == EU_DONOR_NAME:
            eu_counts[name] = eu_counts.get(name, 0.0) + 1.0
            continue
        iso3 = iso3_map.get(name)
        if iso3:
            country_counts[iso3] = country_counts.get(iso3, 0.0) + 1.0

    return country_counts, eu_counts


def build_donor_disbursements(
    df: pl.DataFrame,
    donor_col: str = "DonorName",
    value_col: str = "USD_Disbursement",
    bi_multi_col: str = "Bi_Multi",
    sector_cols: Optional[list[str]] = None,
) -> tuple[dict[str, float], dict[str, float]]:
    """
    Sum total disbursements per donor ISO3 code for bilateral donors.

    Args:
        df:           DataFrame with donor, disbursement, Bi_Multi, and sector columns.
        donor_col:    Column holding donor names.
        value_col:    Column with disbursement amounts.
        bi_multi_col: OECD flow-type column.
        sector_cols:  Binary sector columns; defaults to all eight sectors.

    Returns:
        country_disb: {ISO3: total_disbursement}  — mappable sovereign donors
        eu_disb:      {"EU Institutions": total_disbursement}  — sidebar entry
    """
    if sector_cols is None:
        sector_cols = ["health", "water", "food", "infrastructure",
                       "human_habitat", "ecosystem", "other", "general"]

    iso3_map = _load_donor_mapping()

    existing = [c for c in sector_cols if c in df.columns]
    any_sector = pl.any_horizontal(*[pl.col(c) == 1 for c in existing])
    subset = df.filter(any_sector).select([donor_col, value_col, bi_multi_col])

    country_disb: dict[str, float] = {}
    eu_disb: dict[str, float] = {}

    for donor, amount, bm in subset.iter_rows():
        name = str(donor).strip() if donor is not None else ""
        val  = float(amount) if amount is not None else 0.0
        if _bi_multi_category(bm) != "bilateral":
            continue
        if name == EU_DONOR_NAME:
            eu_disb[name] = eu_disb.get(name, 0.0) + val
            continue
        iso3 = iso3_map.get(name)
        if iso3:
            country_disb[iso3] = country_disb.get(iso3, 0.0) + val

    return country_disb, eu_disb


def build_multilateral_counts(
    df: pl.DataFrame,
    donor_col: str = "DonorName",
    value_col: str = "USD_Disbursement",
    bi_multi_col: str = "Bi_Multi",
    sector_cols: Optional[list[str]] = None,
) -> tuple[dict[str, int], dict[str, float]]:
    """
    Count projects and sum disbursements per multilateral institution
    (OECD Bi_Multi == 4).

    Private donors (Bi_Multi == 6) are excluded; use build_private_counts()
    for those.

    Args:
        df:           DataFrame with donor, disbursement, Bi_Multi, and sector columns.
        donor_col:    Column holding donor names.
        value_col:    Column with disbursement amounts.
        bi_multi_col: OECD flow-type column.
        sector_cols:  Binary sector columns; defaults to all eight sectors.

    Returns:
        projects:      {institution_name: project_count}
        disbursements: {institution_name: total_usd}
    """
    if sector_cols is None:
        sector_cols = ["health", "water", "food", "infrastructure",
                       "human_habitat", "ecosystem", "other", "general"]

    existing = [c for c in sector_cols if c in df.columns]
    any_sector = pl.any_horizontal(*[pl.col(c) == 1 for c in existing])
    subset = df.filter(any_sector).select([donor_col, value_col, bi_multi_col])

    projects: dict[str, int] = {}
    disbursements: dict[str, float] = {}

    for donor, amount, bm in subset.iter_rows():
        if _bi_multi_category(bm) != "multilateral":
            continue
        name = str(donor).strip() if donor is not None else ""
        val  = float(amount) if amount is not None else 0.0
        projects[name]      = projects.get(name, 0) + 1
        disbursements[name] = disbursements.get(name, 0.0) + val

    return projects, disbursements


def build_private_counts(
    df: pl.DataFrame,
    donor_col: str = "DonorName",
    value_col: str = "USD_Disbursement",
    bi_multi_col: str = "Bi_Multi",
    sector_cols: Optional[list[str]] = None,
) -> tuple[dict[str, int], dict[str, float]]:
    """
    Count projects and sum disbursements per private donor (Bi_Multi == 6).

    Args:
        df:           DataFrame with donor, disbursement, Bi_Multi, and sector columns.
        donor_col:    Column holding donor names.
        value_col:    Column with disbursement amounts.
        bi_multi_col: OECD flow-type column.
        sector_cols:  Binary sector columns; defaults to all eight sectors.

    Returns:
        projects:      {institution_name: project_count}
        disbursements: {institution_name: total_usd}
    """
    if sector_cols is None:
        sector_cols = ["health", "water", "food", "infrastructure",
                       "human_habitat", "ecosystem", "other", "general"]

    existing = [c for c in sector_cols if c in df.columns]
    any_sector = pl.any_horizontal(*[pl.col(c) == 1 for c in existing])
    subset = df.filter(any_sector).select([donor_col, value_col, bi_multi_col])

    projects: dict[str, int] = {}
    disbursements: dict[str, float] = {}

    for donor, amount, bm in subset.iter_rows():
        if _bi_multi_category(bm) != "private":
            continue
        name = str(donor).strip() if donor is not None else ""
        val  = float(amount) if amount is not None else 0.0
        projects[name]      = projects.get(name, 0) + 1
        disbursements[name] = disbursements.get(name, 0.0) + val

    return projects, disbursements


def compute_bilateral_multilateral_share(
    df: pl.DataFrame,
    donor_col: str = "DonorName",
    value_col: str = "USD_Disbursement",
    bi_multi_col: str = "Bi_Multi",
    sector_cols: Optional[list[str]] = None,
) -> dict:
    """
    Compute the share of bilateral / multilateral / private aid.

    Uses the OECD Bi_Multi column directly:
      bilateral    — codes 1, 3, 7, 8  (includes EU Institutions)
      multilateral — code 4
      private      — code 6
      unknown      — null or unrecognised

    A row is included when at least one sector column is flagged (== 1).

    Args:
        df:           DataFrame with donor, disbursement, Bi_Multi, and sector columns.
        donor_col:    Column holding donor names.
        value_col:    Column with disbursement amounts.
        bi_multi_col: OECD flow-type column.
        sector_cols:  Binary sector columns; defaults to all eight sectors.

    Returns:
        dict with keys for each category:
          {category}_projects, {category}_disbursement, {category}_{metric}_share
          plus total_projects, total_disbursement.
    """
    if sector_cols is None:
        sector_cols = ["health", "water", "food", "infrastructure",
                       "human_habitat", "ecosystem", "other", "general"]

    existing = [c for c in sector_cols if c in df.columns]
    any_sector = pl.any_horizontal(*[pl.col(c) == 1 for c in existing])
    subset = df.filter(any_sector).select([donor_col, value_col, bi_multi_col])

    counts = {"bilateral": 0, "multilateral": 0, "private": 0, "unknown": 0}
    disbs  = {"bilateral": 0.0, "multilateral": 0.0, "private": 0.0, "unknown": 0.0}

    for _donor, amount, bm in subset.iter_rows():
        cat = _bi_multi_category(bm)
        val = float(amount) if amount is not None else 0.0
        counts[cat] += 1
        disbs[cat]  += val

    total_proj = sum(counts.values())
    total_disb = sum(disbs.values())

    result = {"total_projects": total_proj, "total_disbursement": total_disb}
    for cat in ("bilateral", "multilateral", "private", "unknown"):
        result[f"{cat}_projects"]            = counts[cat]
        result[f"{cat}_disbursement"]        = disbs[cat]
        result[f"{cat}_project_share"]       = counts[cat] / total_proj if total_proj else 0.0
        result[f"{cat}_disbursement_share"]  = disbs[cat]  / total_disb if total_disb else 0.0

    return result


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
    # Natural Earth uses -99 for ISO_A3 on some countries with overseas territories
    # (e.g. France, Norway). Fall back to ISO_A3_EH which is always populated.
    world["_iso"] = world.apply(
        lambda r: r["ISO_A3_EH"] if r[_ISO_COL] == "-99" and "ISO_A3_EH" in r.index else r[_ISO_COL],
        axis=1,
    )
    world["_count"] = world["_iso"].map(counts).fillna(0.0)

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


def _draw_extra_bodies_box(
    extra_bodies: dict[str, float],
    legend_label: str,
    ax_inset: plt.Axes,
    cmap: str,
    norm,
    edge_color: str,
) -> None:
    """
    Draw a labelled inset box listing extra bodies (e.g. EU Institutions)
    that cannot be shown on the choropleth, colour-coded by the same scale.
    """
    ax_inset.set_xlim(0, 1)
    ax_inset.set_ylim(0, len(extra_bodies) + 0.5)
    ax_inset.axis("off")
    ax_inset.set_title("Supranational\nbodies", fontsize=8, pad=4)

    colormap = plt.get_cmap(cmap)

    for i, (name, value) in enumerate(
        sorted(extra_bodies.items(), key=lambda x: x[1], reverse=True)
    ):
        color = colormap(norm(max(value, 1)))
        rect = mpatches.FancyBboxPatch(
            (0.05, i + 0.1), 0.9, 0.75,
            boxstyle="round,pad=0.02",
            facecolor=color, edgecolor=edge_color, linewidth=0.5,
        )
        ax_inset.add_patch(rect)
        ax_inset.text(
            0.5, i + 0.47,
            f"{name}\n{value:,.0f} {legend_label}",
            ha="center", va="center", fontsize=7, wrap=True,
        )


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
    extra_bodies: Optional[dict[str, float]] = None,
) -> plt.Axes:
    """
    Render a choropleth world map of bilateral aid donor countries.

    Donors that have no country polygon (e.g. EU Institutions) can be passed
    via ``extra_bodies`` and are displayed in a small annotated sidebar box
    colour-coded on the same scale as the main map.

    Args:
        counts:        {ISO3: value} from build_donor_counts() or
                       build_donor_disbursements().
        title:         Map title.
        ax:            Matplotlib axes to draw on (creates new figure if None).
        scale:         ``"log"`` (default) or ``"linear"`` colour scale.
        legend_label:  Label for the colour bar.
        cmap:          Matplotlib colormap name.
        no_data_color: Fill colour for non-donor countries.
        edge_color:    Country border colour.
        extra_bodies:  {name: value} for unmappable donors shown in sidebar.

    Returns:
        Matplotlib axes object (the main map axes).
    """
    config = get_style_config()
    figsize = config.get("figure", {}).get("figsize", [16, 9])

    if extra_bodies:
        # Build figure manually so we can add an inset axes for the sidebar
        fig = plt.figure(figsize=figsize)
        ax = fig.add_axes([0.0, 0.0, 0.88, 1.0])   # main map
        ax_inset = fig.add_axes([0.88, 0.35, 0.11, 0.30])  # sidebar
    else:
        if ax is None:
            _, ax = plt.subplots(figsize=figsize)
        ax_inset = None

    _choropleth(counts, title, legend_label, scale, ax, cmap, no_data_color, edge_color)

    if extra_bodies and ax_inset is not None:
        all_vals = list(counts.values()) + list(extra_bodies.values())
        vmin = max(min(all_vals, default=1), 1)
        vmax = max(max(all_vals, default=2), 2)
        if scale == "log":
            norm = mcolors.LogNorm(vmin=vmin, vmax=vmax)
        else:
            norm = mcolors.Normalize(vmin=0, vmax=vmax)

        _draw_extra_bodies_box(extra_bodies, legend_label, ax_inset, cmap, norm, edge_color)

    return ax
