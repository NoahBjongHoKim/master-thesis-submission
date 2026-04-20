"""ND-GAIN data loading utilities."""

from pathlib import Path

import pandas as pd

from mt_module.config import NDGAIN_ROOT


def _wide_to_long(path: Path, value_name: str) -> pd.DataFrame:
    """
    Read a wide ND-GAIN CSV (ISO3 | Name | 1995 | … | 2023) and return
    a long DataFrame [ISO3, year, <value_name>] with NaN rows dropped.
    """
    wide = pd.read_csv(path)
    year_cols = [c for c in wide.columns if c.isdigit()]
    id_vars = [c for c in ("ISO3", "Name") if c in wide.columns]
    long = wide.melt(
        id_vars=id_vars,
        value_vars=year_cols,
        var_name="year",
        value_name=value_name,
    )
    long["year"] = long["year"].astype(int)
    return long.dropna(subset=[value_name])


def load_vulnerability() -> pd.DataFrame:
    """Return long DataFrame [ISO3, year, vulnerability]."""
    return _wide_to_long(
        NDGAIN_ROOT / "resources/vulnerability/vulnerability.csv",
        "vulnerability",
    )


def load_readiness() -> pd.DataFrame:
    """Return long DataFrame [ISO3, year, readiness]."""
    return _wide_to_long(
        NDGAIN_ROOT / "resources/readiness/readiness.csv",
        "readiness",
    )


def load_population() -> pd.DataFrame:
    """Return long DataFrame [ISO3, year, population]."""
    return _wide_to_long(
        NDGAIN_ROOT / "resources/indicators/pop/raw.csv",
        "population",
    )


def load_gdp() -> pd.DataFrame:
    """Return long DataFrame [ISO3, year, gdp_pc] (USD per capita)."""
    return _wide_to_long(
        NDGAIN_ROOT / "resources/indicators/gdp/raw.csv",
        "gdp_pc",
    )


def load_sector_vulnerability(sector_stem: str) -> pd.DataFrame:
    """
    Load a sector-level vulnerability sub-indicator CSV.

    Args:
        sector_stem: File stem without extension, e.g. ``"food"``, ``"health"``,
                     ``"water"``, ``"infrastructure"``, ``"ecosystems"``, ``"habitat"``.

    Returns:
        Long DataFrame [ISO3, year, <sector_stem>].
    """
    return _wide_to_long(
        NDGAIN_ROOT / f"resources/vulnerability/{sector_stem}.csv",
        sector_stem,
    )
