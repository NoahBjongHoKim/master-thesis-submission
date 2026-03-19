"""Reusable aggregation functions for data analysis."""

from typing import Optional, Union, List

import polars as pl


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
