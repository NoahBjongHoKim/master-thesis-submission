"""Analysis module for data exploration and statistical operations."""

from mt_module.analysis.loader import DataLoader
from mt_module.analysis.aggregators import (
    Aggregator,
    apply_normalisation,
    build_crosssectional_base,
    build_period_panel,
    count_adaptation_projects,
)
from mt_module.analysis.ndgain import (
    load_gdp,
    load_population,
    load_readiness,
    load_sector_vulnerability,
    load_vulnerability,
)

__all__ = [
    "DataLoader",
    "Aggregator",
    # Aggregation helpers
    "count_adaptation_projects",
    "build_crosssectional_base",
    "apply_normalisation",
    "build_period_panel",
    # ND-GAIN loaders
    "load_vulnerability",
    "load_readiness",
    "load_population",
    "load_gdp",
    "load_sector_vulnerability",
]
