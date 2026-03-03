"""
Utility to split a large parquet file containing multi-year data into separate files per year.
This allows processing each year independently to avoid memory issues and enable parallel processing.
"""

import pandas as pd
from pathlib import Path
from loguru import logger
import argparse


def split_parquet_by_year(
    input_file: str | Path,
    output_dir: str | Path,
    year_column: str = "Year",
    prefix: str = None
) -> list[Path]:
    """
    Split a parquet file into multiple files, one per year.

    Args:
        input_file: Path to the input parquet file
        output_dir: Directory where split files will be saved
        year_column: Name of the column containing year values
        prefix: Optional prefix for output files. If None, uses input filename stem.
                Output format: {prefix}_year_{year}.parquet

    Returns:
        List of paths to the created files

    Example:
        >>> split_parquet_by_year(
        ...     "data/raw/CRS-all-translated.parquet",
        ...     "data/raw",
        ...     prefix="CRS-all-translated"
        ... )
        [Path('data/raw/CRS-all-translated_year_2020.parquet'),
         Path('data/raw/CRS-all-translated_year_2021.parquet'), ...]
    """
    input_path = Path(input_file)
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    if prefix is None:
        prefix = input_path.stem

    logger.info(f"Loading parquet file: {input_file}")
    df = pd.read_parquet(input_file)

    if year_column not in df.columns:
        raise ValueError(f"Column '{year_column}' not found in parquet file. Available columns: {df.columns.tolist()}")

    years = sorted(df[year_column].dropna().unique())
    logger.info(f"Found {len(years)} unique years: {min(years)} - {max(years)}")

    created_files = []

    for year in years:
        year_df = df[df[year_column] == year]
        output_file = output_path / f"{prefix}_year_{int(year)}.parquet"

        logger.info(f"Writing year {int(year)}: {len(year_df):,} rows -> {output_file.name}")
        year_df.to_parquet(output_file, index=False)
        created_files.append(output_file)

    logger.success(f"Successfully split into {len(created_files)} files")
    return created_files


def main():
    """Command-line interface for splitting parquet files by year."""
    parser = argparse.ArgumentParser(
        description="Split a parquet file into multiple files, one per year"
    )
    parser.add_argument(
        "input_file",
        help="Path to the input parquet file"
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Output directory (default: same as input file)"
    )
    parser.add_argument(
        "--year-column",
        default="Year",
        help="Name of the column containing year values (default: Year)"
    )
    parser.add_argument(
        "--prefix",
        default=None,
        help="Prefix for output files (default: input filename without extension)"
    )

    args = parser.parse_args()

    output_dir = args.output_dir if args.output_dir else Path(args.input_file).parent

    split_parquet_by_year(
        input_file=args.input_file,
        output_dir=output_dir,
        year_column=args.year_column,
        prefix=args.prefix
    )


if __name__ == "__main__":
    main()