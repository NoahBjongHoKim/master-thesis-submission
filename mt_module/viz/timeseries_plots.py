"""Time series plotting functions with consistent styling."""

from typing import Optional, List, Union

import matplotlib.pyplot as plt
import polars as pl
import numpy as np

from mt_module.viz.style import apply_style, get_colors, get_style_config


@apply_style
def plot_timeseries(
    data: pl.DataFrame,
    time_col: str,
    value_col: Union[str, List[str]],
    ax: Optional[plt.Axes] = None,
    title: Optional[str] = None,
    xlabel: Optional[str] = None,
    ylabel: Optional[str] = None,
    legend: bool = True,
    **kwargs
) -> plt.Axes:
    """
    Plot time series data.

    Args:
        data: DataFrame with time series data
        time_col: Column name for time/date
        value_col: Column name(s) for values (string or list of strings)
        ax: Matplotlib axes
        title: Plot title
        xlabel: X-axis label
        ylabel: Y-axis label
        legend: Whether to show legend (only relevant if multiple value columns)
        **kwargs: Additional arguments for plt.plot()

    Returns:
        Matplotlib axes object

    Example:
        >>> from mt_module.analysis import Aggregator
        >>> agg = Aggregator(df)
        >>> ts = agg.temporal_aggregate('date', 'amount', freq='Y')
        >>> plot_timeseries(ts, time_col='period', value_col='amount',
        ...                 title='Annual Aid Flows')
        >>> plt.show()
    """
    if ax is None:
        fig, ax = plt.subplots(figsize=get_style_config()['figure']['figsize'])

    # Handle single or multiple value columns
    if isinstance(value_col, str):
        value_cols = [value_col]
    else:
        value_cols = value_col

    # Get colors and line style defaults
    colors = get_colors('categorical')
    line_defaults = get_style_config().get('plot_defaults', {}).get('line', {})

    plot_kwargs = {
        'linewidth': line_defaults.get('linewidth', 2),
        'marker': line_defaults.get('marker', 'o'),
        'markersize': line_defaults.get('markersize', 4),
        **kwargs
    }

    # Plot each value column
    for i, col in enumerate(value_cols):
        color = colors[i % len(colors)]
        ax.plot(
            data[time_col].to_numpy(),
            data[col].to_numpy(),
            color=color,
            label=col,
            **plot_kwargs
        )

    # Labels
    if xlabel is None:
        xlabel = time_col
    if ylabel is None and len(value_cols) == 1:
        ylabel = value_cols[0]

    ax.set_xlabel(xlabel)
    if ylabel:
        ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title)

    if legend and len(value_cols) > 1:
        ax.legend()

    # Rotate dates if needed
    plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')

    return ax


@apply_style
def plot_grouped_timeseries(
    data: pl.DataFrame,
    time_col: str,
    value_col: str,
    group_col: str,
    ax: Optional[plt.Axes] = None,
    title: Optional[str] = None,
    xlabel: Optional[str] = None,
    ylabel: Optional[str] = None,
    max_groups: Optional[int] = None,
    **kwargs
) -> plt.Axes:
    """
    Plot multiple time series grouped by a categorical variable.

    Args:
        data: DataFrame with time series data
        time_col: Column name for time/date
        value_col: Column name for values
        group_col: Column to group by
        ax: Matplotlib axes
        title: Plot title
        xlabel: X-axis label
        ylabel: Y-axis label
        max_groups: Maximum number of groups to plot (plots top N by total)
        **kwargs: Additional arguments for plt.plot()

    Returns:
        Matplotlib axes object

    Example:
        >>> # Plot aid flows by sector over time
        >>> plot_grouped_timeseries(df, time_col='year', value_col='amount',
        ...                         group_col='sector', max_groups=5)
        >>> plt.show()
    """
    if ax is None:
        fig, ax = plt.subplots(figsize=get_style_config()['figure']['figsize'])

    # Get groups
    groups = data[group_col].unique().to_list()

    # Limit to top N groups if requested
    if max_groups is not None and len(groups) > max_groups:
        # Calculate total per group
        group_totals = (
            data
            .group_by(group_col)
            .agg(pl.sum(value_col).alias('total'))
            .sort('total', descending=True)
            .head(max_groups)
        )
        groups = group_totals[group_col].to_list()

    # Get colors and line style defaults
    colors = get_colors('categorical')
    line_defaults = get_style_config().get('plot_defaults', {}).get('line', {})

    plot_kwargs = {
        'linewidth': line_defaults.get('linewidth', 2),
        'marker': line_defaults.get('marker', 'o'),
        'markersize': line_defaults.get('markersize', 4),
        **kwargs
    }

    # Plot each group
    for i, group in enumerate(groups):
        group_data = data.filter(pl.col(group_col) == group).sort(time_col)
        color = colors[i % len(colors)]

        ax.plot(
            group_data[time_col].to_numpy(),
            group_data[value_col].to_numpy(),
            color=color,
            label=str(group),
            **plot_kwargs
        )

    # Labels
    if xlabel is None:
        xlabel = time_col
    if ylabel is None:
        ylabel = value_col

    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title)

    ax.legend()

    # Rotate dates if needed
    plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')

    return ax


@apply_style
def plot_stacked_area(
    data: pl.DataFrame,
    time_col: str,
    value_col: str,
    group_col: str,
    ax: Optional[plt.Axes] = None,
    title: Optional[str] = None,
    xlabel: Optional[str] = None,
    ylabel: Optional[str] = None,
    max_groups: Optional[int] = None,
    **kwargs
) -> plt.Axes:
    """
    Plot stacked area chart for time series data.

    Args:
        data: DataFrame with time series data
        time_col: Column name for time/date
        value_col: Column name for values
        group_col: Column to group by
        ax: Matplotlib axes
        title: Plot title
        xlabel: X-axis label
        ylabel: Y-axis label
        max_groups: Maximum number of groups to plot
        **kwargs: Additional arguments for plt.stackplot()

    Returns:
        Matplotlib axes object

    Example:
        >>> # Stacked area of sector contributions over time
        >>> plot_stacked_area(df, time_col='year', value_col='amount',
        ...                   group_col='sector')
        >>> plt.show()
    """
    if ax is None:
        fig, ax = plt.subplots(figsize=get_style_config()['figure']['figsize'])

    # Pivot data to wide format
    pivoted = (
        data
        .group_by([time_col, group_col])
        .agg(pl.sum(value_col).alias(value_col))
        .pivot(values=value_col, index=time_col, columns=group_col)
        .sort(time_col)
    )

    # Get time values
    time_values = pivoted[time_col].to_numpy()

    # Get group columns (all columns except time_col)
    group_columns = [col for col in pivoted.columns if col != time_col]

    # Limit groups if requested
    if max_groups is not None and len(group_columns) > max_groups:
        # Sort by total and take top N
        totals = {col: pivoted[col].sum() for col in group_columns}
        sorted_cols = sorted(totals.items(), key=lambda x: x[1], reverse=True)
        group_columns = [col for col, _ in sorted_cols[:max_groups]]

    # Prepare data for stackplot (fill nulls with 0)
    stack_data = [pivoted[col].fill_null(0).to_numpy() for col in group_columns]

    # Get colors
    colors = get_colors('categorical')

    # Plot
    ax.stackplot(
        time_values,
        *stack_data,
        labels=group_columns,
        colors=colors[:len(group_columns)],
        alpha=0.8,
        **kwargs
    )

    # Labels
    if xlabel is None:
        xlabel = time_col
    if ylabel is None:
        ylabel = value_col

    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title)

    ax.legend(loc='upper left')

    # Rotate dates if needed
    plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')

    return ax
