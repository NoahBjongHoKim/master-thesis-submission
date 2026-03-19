#!/usr/bin/env python3
"""
Example analysis script demonstrating the new architecture.

This script shows how to:
1. Load datasets using DataLoader
2. Perform aggregations using Aggregator
3. Create visualizations with consistent styling
4. Save outputs

Usage:
    python scripts/example_analysis.py
"""

import matplotlib.pyplot as plt
from pathlib import Path

from mt_module.analysis import DataLoader, Aggregator
from mt_module.viz.histograms import plot_categorical_bars
from mt_module.viz.timeseries_plots import plot_timeseries, plot_grouped_timeseries
from mt_module.viz.style import save_figure
from mt_module.config import FIGURES_DIR


def main():
    """Run example analysis."""

    # ========================================
    # 1. Load Data
    # ========================================
    print("Loading data...")
    loader = DataLoader()

    # List available datasets
    print(f"Available datasets: {loader.list_datasets()}")

    # Load test validation dataset
    df = loader.load_dataset('test_processed')
    print(f"Loaded {len(df)} rows")
    print(f"Columns: {df.columns}\n")

    # Optionally load specific year range from timeseries datasets
    # df_recent = loader.load_dataset('adaptation_timeseries', year_range=(2020, 2023))

    # ========================================
    # 2. Aggregations
    # ========================================
    print("\nPerforming aggregations...")

    # For the test_processed dataset, we have sector columns
    # Let's compute sector distribution from the binary sector columns
    import polars as pl

    # Define sector columns based on your schema
    sector_cols = ['food', 'water', 'health', 'ecosystem', 'human_habitat',
                   'infrastructure', 'other']

    # Check if 'general' column exists and add it
    if 'general' in df.columns:
        sector_cols.append('general')

    # Count how many projects have each sector labeled as 1
    sector_counts = []
    for col in sector_cols:
        if col in df.columns:
            count = df.filter(pl.col(col) == 1).shape[0]
            sector_counts.append({'sector': col, 'count': count})

    sector_dist = pl.DataFrame(sector_counts).sort('count', descending=True)
    print("\nSector distribution:")
    print(sector_dist)

    # ========================================
    # 3. Visualizations
    # ========================================
    print("\nCreating visualizations...")

    # Ensure figures directory exists
    FIGURES_DIR.mkdir(exist_ok=True, parents=True)

    # Example: Bar chart of sector distribution
    fig, ax = plt.subplots(figsize=(10, 6))
    plot_categorical_bars(
        sector_dist,
        category_col='sector',
        value_col='count',
        title='Sector Distribution in Test Dataset',
        ax=ax
    )
    save_figure(fig, FIGURES_DIR / 'test_sector_distribution.png')
    plt.close()

    print(f"\nAnalysis complete! Figures saved to {FIGURES_DIR}")

    # ========================================
    # 4. Additional Example Usage Patterns
    # ========================================

    # NOTE: The examples below are for other dataset types (adaptation_timeseries, etc.)
    # Uncomment and adjust based on which dataset you're working with:

    # For timeseries datasets with actual transaction data:
    # agg = Aggregator(df)
    #
    # # Temporal aggregation
    # timeseries = agg.temporal_aggregate('date', 'amount', freq='Y')
    #
    # # Donor-recipient matrix
    # matrix = agg.donor_recipient_matrix(
    #     donor_col='donor',
    #     recipient_col='recipient',
    #     value_col='amount',
    #     top_n_donors=10,
    #     top_n_recipients=10
    # )
    #
    # # Cross-tabulation
    # cross_tab = agg.cross_tabulation(
    #     row_col='donor',
    #     col_col='sector',
    #     value_col='amount',
    #     agg_func='sum'
    # )
    #
    # # Flexible group aggregation
    # result = agg.group_aggregate(
    #     group_cols=['donor', 'year'],
    #     agg_dict={
    #         'total_amount': ('amount', 'sum'),
    #         'project_count': 'count',
    #         'avg_amount': ('amount', 'mean')
    #     }
    # )


if __name__ == '__main__':
    main()
