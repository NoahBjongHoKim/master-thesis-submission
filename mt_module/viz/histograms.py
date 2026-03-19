"""Histogram plotting functions with consistent styling."""

from typing import Optional, Union, List

import matplotlib.pyplot as plt
import polars as pl
import numpy as np

from mt_module.viz.style import apply_style, get_colors, get_style_config


@apply_style
def plot_histogram(
    data: Union[pl.DataFrame, pl.Series, List, np.ndarray],
    column: Optional[str] = None,
    bins: Optional[int] = None,
    ax: Optional[plt.Axes] = None,
    title: Optional[str] = None,
    xlabel: Optional[str] = None,
    ylabel: str = 'Frequency',
    color: Optional[str] = None,
    **kwargs
) -> plt.Axes:
    """
    Plot histogram with consistent styling.

    Args:
        data: Input data (DataFrame, Series, list, or numpy array)
        column: Column name if data is DataFrame
        bins: Number of bins (uses style config default if None)
        ax: Matplotlib axes to plot on (creates new if None)
        title: Plot title
        xlabel: X-axis label (uses column name if None and data is DataFrame)
        ylabel: Y-axis label
        color: Bar color (uses style config primary color if None)
        **kwargs: Additional arguments passed to plt.hist()

    Returns:
        Matplotlib axes object

    Example:
        >>> from mt_module.viz.histograms import plot_histogram
        >>> plot_histogram(df, column='amount', title='Distribution of Aid Amounts')
        >>> plt.show()
    """
    if ax is None:
        fig, ax = plt.subplots(figsize=get_style_config()['figure']['figsize'])

    # Extract data
    if isinstance(data, pl.DataFrame):
        if column is None:
            raise ValueError("column parameter required when data is DataFrame")
        values = data[column].to_numpy()
        if xlabel is None:
            xlabel = column
    elif isinstance(data, pl.Series):
        values = data.to_numpy()
        if xlabel is None:
            xlabel = data.name
    else:
        values = np.asarray(data)

    # Get style defaults
    config = get_style_config()
    plot_defaults = config.get('plot_defaults', {}).get('histogram', {})

    if bins is None:
        bins = plot_defaults.get('bins', 30)
    if color is None:
        color = config.get('colors', {}).get('primary', '#2E86AB')

    # Merge defaults with user kwargs
    hist_kwargs = {
        'alpha': plot_defaults.get('alpha', 0.7),
        'edgecolor': plot_defaults.get('edgecolor', 'black'),
        'linewidth': plot_defaults.get('linewidth', 0.5),
        **kwargs
    }

    # Plot
    ax.hist(values, bins=bins, color=color, **hist_kwargs)

    # Labels and title
    if xlabel:
        ax.set_xlabel(xlabel)
    if ylabel:
        ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title)

    return ax


@apply_style
def plot_grouped_histogram(
    data: pl.DataFrame,
    column: str,
    group_by: str,
    bins: Optional[int] = None,
    ax: Optional[plt.Axes] = None,
    title: Optional[str] = None,
    xlabel: Optional[str] = None,
    ylabel: str = 'Frequency',
    alpha: float = 0.6,
    **kwargs
) -> plt.Axes:
    """
    Plot overlapping histograms for different groups.

    Args:
        data: Input DataFrame
        column: Column to plot distribution of
        group_by: Column to group by
        bins: Number of bins
        ax: Matplotlib axes
        title: Plot title
        xlabel: X-axis label
        ylabel: Y-axis label
        alpha: Transparency for overlapping histograms
        **kwargs: Additional arguments for plt.hist()

    Returns:
        Matplotlib axes object

    Example:
        >>> plot_grouped_histogram(df, column='amount', group_by='sector')
        >>> plt.legend()
        >>> plt.show()
    """
    if ax is None:
        fig, ax = plt.subplots(figsize=get_style_config()['figure']['figsize'])

    # Get groups
    groups = data[group_by].unique().to_list()
    colors = get_colors('categorical')

    # Get bins default
    if bins is None:
        bins = get_style_config().get('plot_defaults', {}).get('histogram', {}).get('bins', 30)

    # Plot each group
    for i, group in enumerate(groups):
        group_data = data.filter(pl.col(group_by) == group)[column].to_numpy()
        color = colors[i % len(colors)]

        ax.hist(
            group_data,
            bins=bins,
            alpha=alpha,
            label=str(group),
            color=color,
            edgecolor='black',
            linewidth=0.5,
            **kwargs
        )

    # Labels
    if xlabel is None:
        xlabel = column
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title)

    ax.legend()

    return ax


@apply_style
def plot_categorical_bars(
    data: Union[pl.DataFrame, dict],
    category_col: Optional[str] = None,
    value_col: Optional[str] = None,
    ax: Optional[plt.Axes] = None,
    title: Optional[str] = None,
    xlabel: Optional[str] = None,
    ylabel: Optional[str] = None,
    horizontal: bool = False,
    top_n: Optional[int] = None,
    color: Optional[str] = None,
    **kwargs
) -> plt.Axes:
    """
    Plot bar chart for categorical data.

    Args:
        data: DataFrame with categories and values, or dict mapping categories to values
        category_col: Column name for categories (if DataFrame)
        value_col: Column name for values (if DataFrame)
        ax: Matplotlib axes
        title: Plot title
        xlabel: X-axis label
        ylabel: Y-axis label
        horizontal: If True, plot horizontal bars
        top_n: Show only top N categories
        color: Bar color
        **kwargs: Additional arguments for plt.bar/barh

    Returns:
        Matplotlib axes object

    Example:
        >>> from mt_module.analysis import Aggregator
        >>> agg = Aggregator(df)
        >>> dist = agg.category_distribution('sector')
        >>> plot_categorical_bars(dist, category_col='sector', value_col='count')
        >>> plt.show()
    """
    if ax is None:
        fig, ax = plt.subplots(figsize=get_style_config()['figure']['figsize'])

    # Handle different input types
    if isinstance(data, dict):
        categories = list(data.keys())
        values = list(data.values())
    elif isinstance(data, pl.DataFrame):
        if category_col is None or value_col is None:
            raise ValueError("category_col and value_col required for DataFrame input")

        # Sort by value descending
        data_sorted = data.sort(value_col, descending=True)

        if top_n is not None:
            data_sorted = data_sorted.head(top_n)

        categories = data_sorted[category_col].to_list()
        values = data_sorted[value_col].to_list()
    else:
        raise TypeError("data must be DataFrame or dict")

    # Get color
    if color is None:
        color = get_style_config().get('colors', {}).get('primary', '#2E86AB')

    # Plot defaults
    bar_defaults = get_style_config().get('plot_defaults', {}).get('bar', {})
    bar_kwargs = {
        'alpha': bar_defaults.get('alpha', 0.8),
        'edgecolor': bar_defaults.get('edgecolor', 'black'),
        'linewidth': bar_defaults.get('linewidth', 0.5),
        **kwargs
    }

    # Plot
    if horizontal:
        ax.barh(categories, values, color=color, **bar_kwargs)
        if ylabel is None:
            ylabel = category_col
        if xlabel is None:
            xlabel = value_col
    else:
        ax.bar(categories, values, color=color, **bar_kwargs)
        if xlabel is None:
            xlabel = category_col
        if ylabel is None:
            ylabel = value_col

    # Rotate x labels if many categories and not horizontal
    if not horizontal and len(categories) > 5:
        ax.tick_params(axis='x', rotation=45)

    # Labels
    if xlabel:
        ax.set_xlabel(xlabel)
    if ylabel:
        ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title)

    return ax
