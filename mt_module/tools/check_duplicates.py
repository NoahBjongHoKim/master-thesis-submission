"""
Utility to analyze duplicate text content across datasets.

This script counts unique text strings in:
1. The main classified file (CRS-all-classified.parquet)
2. All files in adaptation_timeseries directory (interim data)
3. All files in other_timeseries directory (interim data)

This helps identify if the same project text appears multiple times across different
years in timeseries files, which would inflate counts if not properly deduplicated.
"""

import pandas as pd
import polars as pl
from pathlib import Path
from loguru import logger
import argparse
from typing import Dict, List, Set

from mt_module.config import PROCESSED_DATA_DIR, INTERIM_DATA_DIR


def count_unique_texts_single_file(file_path: Path, text_column: str = "text") -> tuple[Set[str], int]:
    """
    Count unique text values in a single file.

    Args:
        file_path: Path to parquet file
        text_column: Name of the text column (default: "text")

    Returns:
        Tuple of (set of unique text values, total row count)
    """
    logger.info(f"Reading {file_path.name}...")

    if file_path.suffix == '.parquet':
        df = pl.read_parquet(file_path)
    else:
        df = pl.read_csv(file_path, infer_schema_length=100000)

    if text_column not in df.columns:
        logger.warning(f"Column '{text_column}' not found in {file_path.name}")
        logger.warning(f"Available columns: {df.columns[:10]}...")
        return set(), 0

    # Get unique text values (filter out nulls)
    unique_texts = set(
        df.filter(pl.col(text_column).is_not_null())
        .select(pl.col(text_column))
        .unique()
        .to_series()
        .to_list()
    )

    total_rows = len(df)
    logger.info(f"  Total rows: {total_rows:,}")
    logger.info(f"  Unique texts: {len(unique_texts):,}")
    logger.info(f"  Duplicates: {total_rows - len(unique_texts):,} ({(total_rows - len(unique_texts))/total_rows*100:.2f}%)")

    return unique_texts, total_rows


def count_unique_texts_directory(dir_path: Path, text_column: str = "text") -> Dict[str, any]:
    """
    Count unique text values across all parquet files in a directory.

    Calculates duplicates WITHIN each file, not across files.
    For example, if text X appears in file1.parquet and file2.parquet, that's NOT a duplicate.
    But if text X appears twice in file1.parquet, that IS a duplicate.

    Args:
        dir_path: Path to directory containing parquet files
        text_column: Name of the text column

    Returns:
        Dictionary with:
            - total_rows: sum of rows across all files
            - total_unique_texts: sum of unique texts in each file (not counting cross-file duplicates)
            - unique_texts_global: set of all unique texts across all files
            - files: per-file statistics
    """
    if not dir_path.exists():
        logger.warning(f"Directory does not exist: {dir_path}")
        return {
            "total_rows": 0,
            "total_unique_texts": 0,
            "unique_texts_global": set(),
            "files": {}
        }

    parquet_files = sorted(dir_path.glob("*.parquet"))

    if not parquet_files:
        logger.warning(f"No parquet files found in {dir_path}")
        return {
            "total_rows": 0,
            "total_unique_texts": 0,
            "unique_texts_global": set(),
            "files": {}
        }

    logger.info(f"Found {len(parquet_files)} files in {dir_path.name}")

    all_texts_global = set()  # For tracking unique texts across all files
    total_rows = 0
    total_unique_texts = 0  # Sum of unique texts per file
    total_within_file_duplicates = 0
    file_stats = {}

    for file_path in parquet_files:
        df = pl.read_parquet(file_path)

        if text_column not in df.columns:
            logger.warning(f"Column '{text_column}' not found in {file_path.name}")
            continue

        # Get unique text values (filter out nulls)
        file_texts = set(
            df.filter(pl.col(text_column).is_not_null())
            .select(pl.col(text_column))
            .unique()
            .to_series()
            .to_list()
        )
        file_rows = len(df)
        file_unique_count = len(file_texts)
        file_duplicates = file_rows - file_unique_count

        file_stats[file_path.name] = {
            "rows": file_rows,
            "unique_texts": file_unique_count,
            "duplicates_within_file": file_duplicates,
        }

        all_texts_global.update(file_texts)
        total_rows += file_rows
        total_unique_texts += file_unique_count
        total_within_file_duplicates += file_duplicates

        logger.info(f"  {file_path.name}: {file_rows:,} rows, {file_unique_count:,} unique, {file_duplicates:,} duplicates within file")

    return {
        "total_rows": total_rows,
        "total_unique_texts": total_unique_texts,
        "total_within_file_duplicates": total_within_file_duplicates,
        "unique_texts_global": all_texts_global,
        "files": file_stats,
    }


def analyze_duplicates(
    main_file: Path = None,
    adaptation_dir: Path = None,
    other_dir: Path = None,
    full_dir: Path = None,
    text_column: str = "text"
) -> Dict:
    """
    Analyze duplicate text content across different dataset files/directories.

    Args:
        main_file: Path to main classified file
        adaptation_dir: Path to adaptation_timeseries directory
        other_dir: Path to other_timeseries directory
        full_dir: Path to full_timeseries directory (optional)
        text_column: Name of the text column (default: "text")

    Returns:
        Dictionary with analysis results
    """
    results = {}

    # Set defaults if not provided
    if main_file is None:
        main_file = PROCESSED_DATA_DIR / "CRS-all-classified.parquet"
    if adaptation_dir is None:
        adaptation_dir = INTERIM_DATA_DIR / "adaptation_timeseries"
    if other_dir is None:
        other_dir = INTERIM_DATA_DIR / "other_timeseries"
    if full_dir is None:
        full_dir = INTERIM_DATA_DIR / "full_timeseries"

    logger.info("="*80)
    logger.info("DUPLICATE TEXT ANALYSIS")
    logger.info("="*80)

    # 1. Analyze main classified file
    if main_file.exists():
        logger.info(f"\n1. Main Classified File: {main_file.name}")
        logger.info("-" * 80)
        main_texts, main_total = count_unique_texts_single_file(main_file, text_column)
        results["main"] = {
            "file": str(main_file),
            "total_rows": main_total,
            "unique_count": len(main_texts),
            "texts": main_texts,
        }
    else:
        logger.warning(f"Main file not found: {main_file}")
        results["main"] = {"total_rows": 0, "unique_count": 0, "texts": set()}

    # 2. Analyze adaptation_timeseries
    logger.info(f"\n2. Adaptation Timeseries: {adaptation_dir.name}")
    logger.info("-" * 80)
    adaptation_stats = count_unique_texts_directory(adaptation_dir, text_column)
    results["adaptation_timeseries"] = {
        "directory": str(adaptation_dir),
        "total_rows": adaptation_stats["total_rows"],
        "total_unique_texts": adaptation_stats["total_unique_texts"],
        "total_within_file_duplicates": adaptation_stats["total_within_file_duplicates"],
        "unique_texts_global": adaptation_stats["unique_texts_global"],
        "files": adaptation_stats["files"],
    }

    # 3. Analyze other_timeseries
    logger.info(f"\n3. Other Timeseries: {other_dir.name}")
    logger.info("-" * 80)
    other_stats = count_unique_texts_directory(other_dir, text_column)
    results["other_timeseries"] = {
        "directory": str(other_dir),
        "total_rows": other_stats["total_rows"],
        "total_unique_texts": other_stats["total_unique_texts"],
        "total_within_file_duplicates": other_stats["total_within_file_duplicates"],
        "unique_texts_global": other_stats["unique_texts_global"],
        "files": other_stats["files"],
    }

    # 4. Analyze full_timeseries if exists
    if full_dir and full_dir.exists():
        logger.info(f"\n4. Full Timeseries: {full_dir.name}")
        logger.info("-" * 80)
        full_stats = count_unique_texts_directory(full_dir, text_column)
        results["full_timeseries"] = {
            "directory": str(full_dir),
            "total_rows": full_stats["total_rows"],
            "total_unique_texts": full_stats["total_unique_texts"],
            "total_within_file_duplicates": full_stats["total_within_file_duplicates"],
            "unique_texts_global": full_stats["unique_texts_global"],
            "files": full_stats["files"],
        }
    else:
        results["full_timeseries"] = {
            "total_rows": 0,
            "total_unique_texts": 0,
            "total_within_file_duplicates": 0,
            "unique_texts_global": set(),
            "files": {},
        }

    # 5. Calculate overlap and duplication
    logger.info("\n" + "="*80)
    logger.info("SUMMARY & DUPLICATION ANALYSIS")
    logger.info("="*80)

    # Main file analysis
    if results["main"]["total_rows"] > 0:
        main_duplication_rate = (
            (results["main"]["total_rows"] - results["main"]["unique_count"]) /
            results["main"]["total_rows"] * 100
        )
        logger.info(f"\nMain File:")
        logger.info(f"  Total rows: {results['main']['total_rows']:,}")
        logger.info(f"  Unique texts: {results['main']['unique_count']:,}")
        logger.info(f"  Duplicate entries: {results['main']['total_rows'] - results['main']['unique_count']:,}")
        logger.info(f"  Duplication rate: {main_duplication_rate:.2f}%")

        results["main_duplication_rate"] = main_duplication_rate

    # Adaptation timeseries analysis
    if adaptation_stats["total_rows"] > 0:
        adaptation_duplication_rate = (
            adaptation_stats["total_within_file_duplicates"] /
            adaptation_stats["total_rows"] * 100
        )
        logger.info(f"\nAdaptation Timeseries:")
        logger.info(f"  Total rows across all files: {adaptation_stats['total_rows']:,}")
        logger.info(f"  Sum of unique texts per file: {adaptation_stats['total_unique_texts']:,}")
        logger.info(f"  Within-file duplicates: {adaptation_stats['total_within_file_duplicates']:,}")
        logger.info(f"  Within-file duplication rate: {adaptation_duplication_rate:.2f}%")
        logger.info(f"  Unique texts globally (across all files): {len(adaptation_stats['unique_texts_global']):,}")

        # Calculate cross-file duplication
        cross_file_duplication = adaptation_stats['total_unique_texts'] - len(adaptation_stats['unique_texts_global'])
        logger.info(f"  Cross-file duplication: {cross_file_duplication:,} (same text appears in multiple years)")

        results["adaptation_within_file_duplication_rate"] = adaptation_duplication_rate

    # Other timeseries analysis
    if other_stats["total_rows"] > 0:
        other_duplication_rate = (
            other_stats["total_within_file_duplicates"] /
            other_stats["total_rows"] * 100
        )
        logger.info(f"\nOther Timeseries:")
        logger.info(f"  Total rows across all files: {other_stats['total_rows']:,}")
        logger.info(f"  Sum of unique texts per file: {other_stats['total_unique_texts']:,}")
        logger.info(f"  Within-file duplicates: {other_stats['total_within_file_duplicates']:,}")
        logger.info(f"  Within-file duplication rate: {other_duplication_rate:.2f}%")
        logger.info(f"  Unique texts globally (across all files): {len(other_stats['unique_texts_global']):,}")

        # Calculate cross-file duplication
        cross_file_duplication = other_stats['total_unique_texts'] - len(other_stats['unique_texts_global'])
        logger.info(f"  Cross-file duplication: {cross_file_duplication:,} (same text appears in multiple years)")

        results["other_within_file_duplication_rate"] = other_duplication_rate

    # Compare main file vs combined timeseries
    if results["main"]["unique_count"] > 0 and (adaptation_stats["total_rows"] > 0 or other_stats["total_rows"] > 0):
        combined_timeseries_texts = (
            adaptation_stats["unique_texts_global"] | other_stats["unique_texts_global"]
        )

        logger.info(f"\nComparison:")
        logger.info(f"  Main file unique texts: {results['main']['unique_count']:,}")
        logger.info(f"  Adaptation timeseries unique (global): {len(adaptation_stats['unique_texts_global']):,}")
        logger.info(f"  Other timeseries unique (global): {len(other_stats['unique_texts_global']):,}")
        logger.info(f"  Combined timeseries unique: {len(combined_timeseries_texts):,}")

        # Check if adaptation + other = main
        missing_in_timeseries = results["main"]["texts"] - combined_timeseries_texts
        extra_in_timeseries = combined_timeseries_texts - results["main"]["texts"]

        if missing_in_timeseries:
            logger.warning(f"  Missing in timeseries (in main but not in adaptation+other): {len(missing_in_timeseries):,}")
        else:
            logger.info(f"  ✓ All main file texts found in timeseries")

        if extra_in_timeseries:
            logger.warning(f"  Extra in timeseries (in adaptation+other but not in main): {len(extra_in_timeseries):,}")
        else:
            logger.info(f"  ✓ No extra texts in timeseries")

        results["missing_in_timeseries"] = len(missing_in_timeseries)
        results["extra_in_timeseries"] = len(extra_in_timeseries)

    logger.success("\nAnalysis complete!")

    return results


def main():
    """Command-line interface for duplicate text analysis."""
    parser = argparse.ArgumentParser(
        description="Analyze duplicate text content across datasets"
    )
    parser.add_argument(
        "--main-file",
        default=None,
        help="Path to main classified file (default: data/processed/CRS-all-classified.parquet)"
    )
    parser.add_argument(
        "--adaptation-dir",
        default=None,
        help="Path to adaptation_timeseries directory (default: data/interim/adaptation_timeseries)"
    )
    parser.add_argument(
        "--other-dir",
        default=None,
        help="Path to other_timeseries directory (default: data/interim/other_timeseries)"
    )
    parser.add_argument(
        "--full-dir",
        default=None,
        help="Path to full_timeseries directory (default: data/interim/full_timeseries)"
    )
    parser.add_argument(
        "--text-column",
        default="text",
        help="Name of the text column (default: text)"
    )

    args = parser.parse_args()

    main_file = Path(args.main_file) if args.main_file else None
    adaptation_dir = Path(args.adaptation_dir) if args.adaptation_dir else None
    other_dir = Path(args.other_dir) if args.other_dir else None
    full_dir = Path(args.full_dir) if args.full_dir else None

    analyze_duplicates(
        main_file=main_file,
        adaptation_dir=adaptation_dir,
        other_dir=other_dir,
        full_dir=full_dir,
        text_column=args.text_column
    )


if __name__ == "__main__":
    main()
