"""Reusable aggregation functions for data analysis."""

from typing import Optional, Union, List

import pandas as pd
import polars as pl

from mt_module.config import SECTORS


class Aggregator:
    """
    Reusable aggregations for common analysis patterns.

    Examples:
        >>> agg = Aggregator(df)
        >>>
        >>> # Category distribution
        >>> dist = agg.category_distribution('sector')
        >>>
        >>> # Cross-tabulation
        >>> matrix = agg.cross_tabulation('donor', 'recipient', 'amount')
        >>>
        >>> # Temporal aggregation
        >>> timeseries = agg.temporal_aggregate('date', 'amount', freq='Y')
    """

    def __init__(self, df: pl.DataFrame):
        """
        Initialize aggregator with a DataFrame.

        Args:
            df: Input Polars DataFrame
        """
        self.df = df

    def category_distribution(
        self,
        column: str,
        normalize: bool = False,
        top_n: Optional[int] = None
    ) -> pl.DataFrame:
        """
        Get distribution of values in a categorical column.

        Args:
            column: Column name to analyze
            normalize: If True, return proportions instead of counts
            top_n: If specified, return only top N categories by count

        Returns:
            DataFrame with category counts/proportions
        """
        result = (
            self.df
            .group_by(column)
            .agg(pl.count().alias('count'))
            .sort('count', descending=True)
        )

        if top_n is not None:
            result = result.head(top_n)

        if normalize:
            total = result['count'].sum()
            result = result.with_columns(
                (pl.col('count') / total).alias('proportion')
            )

        return result

    def cross_tabulation(
        self,
        row_col: str,
        col_col: str,
        value_col: Optional[str] = None,
        agg_func: str = 'sum'
    ) -> pl.DataFrame:
        """
        Create cross-tabulation (pivot table) of two categorical variables.

        Args:
            row_col: Column for rows
            col_col: Column for columns
            value_col: Column to aggregate. If None, counts occurrences.
            agg_func: Aggregation function ('sum', 'mean', 'count', 'max', 'min')

        Returns:
            Pivoted DataFrame
        """
        if value_col is None:
            # Count occurrences
            result = (
                self.df
                .group_by([row_col, col_col])
                .agg(pl.count().alias('count'))
            )
            value_col = 'count'
        else:
            # Aggregate specified column
            agg_map = {
                'sum': pl.sum(value_col),
                'mean': pl.mean(value_col),
                'count': pl.count(),
                'max': pl.max(value_col),
                'min': pl.min(value_col)
            }

            if agg_func not in agg_map:
                raise ValueError(f"Unknown aggregation function: {agg_func}")

            result = (
                self.df
                .group_by([row_col, col_col])
                .agg(agg_map[agg_func].alias(value_col))
            )

        # Pivot to wide format
        return result.pivot(
            values=value_col,
            index=row_col,
            columns=col_col
        )

    def temporal_aggregate(
        self,
        time_col: str,
        value_col: str,
        freq: str = 'Y',
        agg_func: str = 'sum'
    ) -> pl.DataFrame:
        """
        Aggregate data over time periods.

        Args:
            time_col: Name of datetime column
            value_col: Column to aggregate
            freq: Frequency ('Y'=year, 'Q'=quarter, 'M'=month, 'W'=week, 'D'=day)
            agg_func: Aggregation function ('sum', 'mean', 'count', 'max', 'min')

        Returns:
            DataFrame with temporal aggregations
        """
        # Map frequency to truncation string
        freq_map = {
            'Y': '1y',
            'Q': '1q',
            'M': '1mo',
            'W': '1w',
            'D': '1d'
        }

        if freq not in freq_map:
            raise ValueError(f"Unknown frequency: {freq}. Use: {list(freq_map.keys())}")

        # Ensure column is datetime
        df_with_time = self.df.with_columns(pl.col(time_col).cast(pl.Date))

        # Truncate time to specified frequency
        df_truncated = df_with_time.with_columns(
            pl.col(time_col).dt.truncate(freq_map[freq]).alias('period')
        )

        # Aggregate
        agg_map = {
            'sum': pl.sum(value_col),
            'mean': pl.mean(value_col),
            'count': pl.count(),
            'max': pl.max(value_col),
            'min': pl.min(value_col)
        }

        if agg_func not in agg_map:
            raise ValueError(f"Unknown aggregation function: {agg_func}")

        result = (
            df_truncated
            .group_by('period')
            .agg(agg_map[agg_func].alias(value_col))
            .sort('period')
        )

        return result

    def group_aggregate(
        self,
        group_cols: Union[str, List[str]],
        agg_dict: dict
    ) -> pl.DataFrame:
        """
        Flexible group-by aggregation with multiple operations.

        Args:
            group_cols: Column(s) to group by
            agg_dict: Dict mapping column names to aggregation functions
                     Example: {'amount': 'sum', 'count': 'count', 'avg_amount': ('amount', 'mean')}

        Returns:
            Aggregated DataFrame
        """
        if isinstance(group_cols, str):
            group_cols = [group_cols]

        agg_expressions = []

        for result_name, spec in agg_dict.items():
            if isinstance(spec, str):
                # Simple case: column name same as result
                col_name = result_name
                func = spec
            else:
                # Tuple: (column_name, function)
                col_name, func = spec

            # Build aggregation expression
            if func == 'sum':
                expr = pl.sum(col_name).alias(result_name)
            elif func == 'mean':
                expr = pl.mean(col_name).alias(result_name)
            elif func == 'count':
                expr = pl.count().alias(result_name)
            elif func == 'max':
                expr = pl.max(col_name).alias(result_name)
            elif func == 'min':
                expr = pl.min(col_name).alias(result_name)
            elif func == 'std':
                expr = pl.std(col_name).alias(result_name)
            elif func == 'median':
                expr = pl.median(col_name).alias(result_name)
            else:
                raise ValueError(f"Unknown aggregation function: {func}")

            agg_expressions.append(expr)

        return self.df.group_by(group_cols).agg(agg_expressions)

    def donor_recipient_matrix(
        self,
        donor_col: str,
        recipient_col: str,
        value_col: str,
        agg_func: str = 'sum',
        top_n_donors: Optional[int] = None,
        top_n_recipients: Optional[int] = None
    ) -> pl.DataFrame:
        """
        Create donor-recipient flow matrix.

        Args:
            donor_col: Column containing donor names
            recipient_col: Column containing recipient names
            value_col: Column to aggregate (e.g., 'amount')
            agg_func: Aggregation function
            top_n_donors: Limit to top N donors by total
            top_n_recipients: Limit to top N recipients by total

        Returns:
            Pivoted donor-recipient matrix
        """
        df_filtered = self.df

        # Filter to top donors if requested
        if top_n_donors is not None:
            top_donors = (
                self.df
                .group_by(donor_col)
                .agg(pl.sum(value_col).alias('total'))
                .sort('total', descending=True)
                .head(top_n_donors)
                .select(donor_col)
            )
            df_filtered = df_filtered.join(top_donors, on=donor_col)

        # Filter to top recipients if requested
        if top_n_recipients is not None:
            top_recipients = (
                self.df
                .group_by(recipient_col)
                .agg(pl.sum(value_col).alias('total'))
                .sort('total', descending=True)
                .head(top_n_recipients)
                .select(recipient_col)
            )
            df_filtered = df_filtered.join(top_recipients, on=recipient_col)

        # Create cross-tabulation
        return self.cross_tabulation(
            row_col=donor_col,
            col_col=recipient_col,
            value_col=value_col,
            agg_func=agg_func
        )

    def flag_classified_adaptation(
        self,
        sector_cols: Optional[List[str]] = None,
    ) -> pl.DataFrame:
        """
        Add a binary ``classified_adaptation`` column (1 / 0).

        A row is flagged 1 when at least one of the sector columns equals 1,
        i.e. the project was classified as climate-adaptation-relevant by the
        sector classifier.

        Args:
            sector_cols: Binary sector columns to check. Defaults to the eight
                         standard adaptation sectors.

        Returns:
            Copy of the DataFrame with an additional ``classified_adaptation``
            column (Int8, values 0 or 1).
        """
        if sector_cols is None:
            sector_cols = [
                "health", "water", "food", "infrastructure",
                "human_habitat", "ecosystem", "other", "general",
            ]

        existing = [c for c in sector_cols if c in self.df.columns]
        if not existing:
            raise ValueError(
                f"None of the sector columns {sector_cols} found in the DataFrame."
            )

        any_flagged = pl.any_horizontal(*[pl.col(c) == 1 for c in existing])

        return self.df.with_columns(
            any_flagged.cast(pl.Int8).alias("classified_adaptation")
        )

    def sector_distribution(
        self,
        sector_col: str,
        group_by: Optional[str] = None,
        value_col: Optional[str] = None,
        normalize: bool = False
    ) -> pl.DataFrame:
        """
        Analyze sector distribution, optionally grouped by another variable.

        Args:
            sector_col: Column containing sector information
            group_by: Optional column to group by (e.g., 'donor', 'year')
            value_col: Column to aggregate. If None, counts occurrences.
            normalize: If True and group_by is specified, normalize within groups

        Returns:
            Sector distribution DataFrame
        """
        if group_by is None:
            return self.category_distribution(sector_col, normalize=normalize)

        # Grouped sector distribution
        if value_col is None:
            result = (
                self.df
                .group_by([group_by, sector_col])
                .agg(pl.count().alias('count'))
            )
            value_col = 'count'
        else:
            result = (
                self.df
                .group_by([group_by, sector_col])
                .agg(pl.sum(value_col).alias(value_col))
            )

        if normalize:
            # Normalize within each group
            result = result.with_columns(
                (pl.col(value_col) / pl.col(value_col).sum().over(group_by)).alias('proportion')
            )

        return result.sort([group_by, value_col], descending=[False, True])


# ── Standalone adaptation-project aggregation helpers ────────────────────────


def count_adaptation_projects(
    df: pl.DataFrame,
    sector_cols: Optional[List[str]] = None,
) -> pd.DataFrame:
    """
    Count classified adaptation projects per (ISO3, year).

    A project is counted when at least one sector column equals 1.
    Regional recipient codes (containing ``_``) are excluded.

    Returns:
        pandas DataFrame with columns ``ISO3``, ``year``, ``projects``.
    """
    if sector_cols is None:
        sector_cols = SECTORS
    present = [c for c in sector_cols if c in df.columns]
    any_sector = pl.any_horizontal(*[pl.col(c) == 1 for c in present])
    return (
        df
        .filter(any_sector)
        .filter(~pl.col("DERecipientcode").str.contains("_"))
        .group_by(["DERecipientcode", "Year"])
        .agg(pl.len().alias("projects"))
        .rename({"DERecipientcode": "ISO3", "Year": "year"})
        .to_pandas()
    )


def build_crosssectional_base(
    cy: pd.DataFrame,
    score_long: pd.DataFrame,
    score_col: str,
    pop_long: pd.DataFrame,
) -> pd.DataFrame:
    """
    Build a cross-sectional country-level base table.

    For each country: sums projects across all years in *cy*, then merges with
    the mean score and mean population over those same years.

    Args:
        cy:         Long DataFrame ``[ISO3, year, projects]`` from
                    :func:`count_adaptation_projects`.
        score_long: Long DataFrame ``[ISO3, year, <score_col>]``.
        score_col:  Name of the score column (e.g. ``"vulnerability"``).
        pop_long:   Long DataFrame ``[ISO3, year, population]``.

    Returns:
        pandas DataFrame with columns
        ``ISO3``, ``projects``, ``<score_col>``, ``population``.
    """
    total = cy.groupby("ISO3", as_index=False)["projects"].sum()
    data_years = cy["year"].unique()

    score_mean = (
        score_long[score_long["year"].isin(data_years)]
        .groupby("ISO3", as_index=False)[score_col]
        .mean()
    )
    pop_mean = (
        pop_long[pop_long["year"].isin(data_years)]
        .groupby("ISO3", as_index=False)["population"]
        .mean()
    )
    return (
        score_mean
        .merge(total, on="ISO3", how="inner")
        .merge(pop_mean, on="ISO3", how="left")
    )


def apply_normalisation(
    merged: pd.DataFrame,
    norm: str,
) -> tuple[pd.DataFrame, str]:
    """
    Add a ``y`` column to *merged* based on the chosen normalisation.

    Args:
        merged: DataFrame with at least ``projects`` and ``population`` columns.
        norm:   ``"raw"``     – absolute project count.
                ``"per_pop"`` – projects per 1 000 000 population.

    Returns:
        ``(df_with_y, ylabel)`` tuple.
    """
    if norm == "raw":
        out = merged.copy()
        out["y"] = out["projects"]
        ylabel = "Climate-adaptation projects"
    elif norm == "per_pop":
        out = merged[merged["population"] > 0].copy()
        out["y"] = out["projects"] / (out["population"] / 1_000_000)
        ylabel = "Projects per 1 000 000 population"
    else:
        raise ValueError(f"Unknown norm: {norm!r}. Use 'raw' or 'per_pop'.")
    return out.dropna(subset=["y"]), ylabel


def build_period_panel(
    panel: pd.DataFrame,
    size: int = 5,
) -> pd.DataFrame:
    """
    Collapse an annual country-level panel into non-overlapping *size*-year windows.

    For each (ISO3, period):
        - ``vulnerability`` / any score column: mean over the window
        - ``projects``: sum
        - ``population``: mean

    Args:
        panel: Annual DataFrame with at least
               ``ISO3``, ``year``, ``projects``, ``population`` columns.
               May also include ``vulnerability``, ``readiness``, ``gdp_pc``.
        size:  Window length in years (default 5).

    Returns:
        DataFrame with the same columns plus ``period`` (label) and
        ``period_start`` (int, for ordering).
    """
    df = panel.copy()
    df["period_start"] = (df["year"] // size) * size
    df["period"] = df["period_start"].apply(lambda s: f"{s}–{s + size - 1}")

    score_cols = [c for c in ("vulnerability", "readiness", "gdp_pc") if c in df.columns]
    agg_spec: dict = {"projects": ("projects", "sum"), "population": ("population", "mean")}
    for col in score_cols:
        agg_spec[col] = (col, "mean")

    result = (
        df.groupby(["ISO3", "period", "period_start"], as_index=False)
        .agg(**{k: pd.NamedAgg(column=v[0], aggfunc=v[1]) for k, v in agg_spec.items()})
    )
    return result.sort_values(["ISO3", "period_start"]).reset_index(drop=True)
