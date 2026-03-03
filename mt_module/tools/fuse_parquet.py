"""
Utility to fuse multiple processed parquet files into a single file.
Useful for combining yearly processed results into a comprehensive dataset.
"""

import pandas as pd
from pathlib import Path
from loguru import logger
import argparse
from typing import Optional


def fuse_parquet_files(
    input_dir: str | Path,
    output_file: str | Path,
    pattern: str = "*_rehydrated.parquet",
    year_range: Optional[tuple[int, int]] = None,
    year_column: str = "Year"
) -> Path:
    """
    Fuse multiple parquet files from a directory into a single file.

    Args:
        input_dir: Directory containing the parquet files to fuse
        output_file: Path where the fused parquet file will be saved
        pattern: Glob pattern to match files (default: *_rehydrated.parquet)
        year_range: Optional tuple (start_year, end_year) to filter by year (inclusive)
        year_column: Name of the column containing year values for filtering

    Returns:
        Path to the created fused file

    Example:
        >>> fuse_parquet_files(
        ...     input_dir="data/processed",
        ...     output_file="data/processed/CRS_2020-2023_fused.parquet",
        ...     pattern="*_year_*_rehydrated.parquet",
        ...     year_range=(2020, 2023)
        ... )
        Path('data/processed/CRS_2020-2023_fused.parquet')
    """
    input_path = Path(input_dir)
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Find all matching files
    parquet_files = sorted(input_path.glob(pattern))

    if not parquet_files:
        raise ValueError(f"No files found matching pattern '{pattern}' in {input_dir}")

    logger.info(f"Found {len(parquet_files)} files to fuse")
    for pf in parquet_files:
        logger.info(f"  - {pf.name}")

    # Load and concatenate all files
    dfs = []
    total_rows = 0

    for file in parquet_files:
        logger.info(f"Loading {file.name}...")
        df = pd.read_parquet(file)
        logger.info(f"  Loaded {len(df):,} rows")
        dfs.append(df)
        total_rows += len(df)

    logger.info(f"Concatenating {len(dfs)} dataframes with {total_rows:,} total rows...")
    fused_df = pd.concat(dfs, ignore_index=True)

    # Apply year filtering if specified
    if year_range is not None:
        start_year, end_year = year_range
        logger.info(f"Filtering for years {start_year} to {end_year}...")

        if year_column not in fused_df.columns:
            logger.warning(
                f"Year column '{year_column}' not found. Available columns: {fused_df.columns.tolist()}"
            )
            logger.warning("Skipping year filtering.")
        else:
            initial_count = len(fused_df)
            fused_df = fused_df[
                (fused_df[year_column] >= start_year) &
                (fused_df[year_column] <= end_year)
            ]
            filtered_count = len(fused_df)
            logger.info(f"  Filtered from {initial_count:,} to {filtered_count:,} rows")

    # Save the fused file
    logger.info(f"Writing fused file to {output_file}...")
    fused_df.to_parquet(output_path, index=False)

    file_size_mb = output_path.stat().st_size / (1024 * 1024)
    logger.success(
        f"Successfully fused {len(parquet_files)} files into {output_file} "
        f"({len(fused_df):,} rows, {file_size_mb:.2f} MB)"
    )

    return output_path


def main():
    """Command-line interface for fusing parquet files."""
    parser = argparse.ArgumentParser(
        description="Fuse multiple parquet files into a single file"
    )
    parser.add_argument(
        "input_dir",
        help="Directory containing parquet files to fuse"
    )
    parser.add_argument(
        "output_file",
        help="Path where the fused parquet file will be saved"
    )
    parser.add_argument(
        "--pattern",
        default="*_rehydrated.parquet",
        help="Glob pattern to match files (default: *_rehydrated.parquet)"
    )
    parser.add_argument(
        "--year-range",
        nargs=2,
        type=int,
        metavar=("START", "END"),
        help="Optional year range to filter (e.g., --year-range 2020 2023)"
    )
    parser.add_argument(
        "--year-column",
        default="Year",
        help="Name of the column containing year values (default: Year)"
    )

    args = parser.parse_args()

    year_range = tuple(args.year_range) if args.year_range else None

    fuse_parquet_files(
        input_dir=args.input_dir,
        output_file=args.output_file,
        pattern=args.pattern,
        year_range=year_range,
        year_column=args.year_column
    )


if __name__ == "__main__":
    main()