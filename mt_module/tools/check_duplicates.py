"""
Utility to analyze duplicate text hashes across datasets.

This script counts unique text hashes in:
1. The main classified file (CRS-all-classified.parquet)
2. All files in adaptation_timeseries directory
3. All files in other_timeseries directory

This helps identify if projects appear multiple times across years.
"""

import pandas as pd
import polars as pl
from pathlib import Path
from loguru import logger
import argparse
from typing import Dict, List, Set

from mt_module.config import PROCESSED_DATA_DIR


def count_unique_hashes_single_file(file_path: Path, hash_column: str = "text_hash") -> Set[str]:
    """
    Count unique text hashes in a single file.

    Args:
        file_path: Path to parquet file
        hash_column: Name of the hash column

    Returns:
        Set of unique hash values
    """
    logger.info(f"Reading {file_path.name}...")

    if file_path.suffix == '.parquet':
        df = pl.read_parquet(file_path)
    else:
        df = pl.read_csv(file_path)

    if hash_column not in df.columns:
        logger.warning(f"Column '{hash_column}' not found in {file_path.name}")
        logger.warning(f"Available columns: {df.columns}")
        return set()

    unique_hashes = set(df[hash_column].unique().to_list())
    logger.info(f"  Total rows: {len(df):,}")
    logger.info(f"  Unique hashes: {len(unique_hashes):,}")

    return unique_hashes


def count_unique_hashes_directory(dir_path: Path, hash_column: str = "text_hash") -> Dict[str, any]:
    """
    Count unique text hashes across all parquet files in a directory.

    Args:
        dir_path: Path to directory containing parquet files
        hash_column: Name of the hash column

    Returns:
        Dictionary with total rows, unique hashes overall, and per-file stats
    """
    if not dir_path.exists():
        logger.warning(f"Directory does not exist: {dir_path}")
        return {"total_rows": 0, "unique_hashes": set(), "files": {}}

    parquet_files = sorted(dir_path.glob("*.parquet"))

    if not parquet_files:
        logger.warning(f"No parquet files found in {dir_path}")
        return {"total_rows": 0, "unique_hashes": set(), "files": {}}

    logger.info(f"Found {len(parquet_files)} files in {dir_path.name}")

    all_hashes = set()
    total_rows = 0
    file_stats = {}

    for file_path in parquet_files:
        df = pl.read_parquet(file_path)

        if hash_column not in df.columns:
            logger.warning(f"Column '{hash_column}' not found in {file_path.name}")
            continue

        file_hashes = set(df[hash_column].unique().to_list())
        file_rows = len(df)

        file_stats[file_path.name] = {
            "rows": file_rows,
            "unique_hashes": len(file_hashes),
        }

        all_hashes.update(file_hashes)
        total_rows += file_rows

        logger.info(f"  {file_path.name}: {file_rows:,} rows, {len(file_hashes):,} unique hashes")

    return {
        "total_rows": total_rows,
        "unique_hashes": all_hashes,
        "files": file_stats,
    }


def analyze_duplicates(
    main_file: Path = None,
    adaptation_dir: Path = None,
    other_dir: Path = None,
    full_dir: Path = None,
    hash_column: str = "text_hash"
) -> Dict:
    """
    Analyze duplicates across different dataset files/directories.

    Args:
        main_file: Path to main classified file
        adaptation_dir: Path to adaptation_timeseries directory
        other_dir: Path to other_timeseries directory
        full_dir: Path to full_timeseries directory
        hash_column: Name of the hash column

    Returns:
        Dictionary with analysis results
    """
    results = {}

    # Set defaults if not provided
    if main_file is None:
        main_file = PROCESSED_DATA_DIR / "CRS-all-classified.parquet"
    if adaptation_dir is None:
        adaptation_dir = PROCESSED_DATA_DIR / "adaptation_timeseries"
    if other_dir is None:
        other_dir = PROCESSED_DATA_DIR / "other_timeseries"
    if full_dir is None:
        full_dir = PROCESSED_DATA_DIR / "full_timeseries"

    logger.info("="*80)
    logger.info("DUPLICATE ANALYSIS")
    logger.info("="*80)

    # 1. Analyze main classified file
    if main_file.exists():
        logger.info(f"\n1. Main Classified File: {main_file.name}")
        logger.info("-" * 80)
        main_hashes = count_unique_hashes_single_file(main_file, hash_column)
        results["main"] = {
            "file": str(main_file),
            "unique_count": len(main_hashes),
            "hashes": main_hashes,
        }
    else:
        logger.warning(f"Main file not found: {main_file}")
        results["main"] = {"unique_count": 0, "hashes": set()}

    # 2. Analyze adaptation_timeseries
    logger.info(f"\n2. Adaptation Timeseries: {adaptation_dir.name}")
    logger.info("-" * 80)
    adaptation_stats = count_unique_hashes_directory(adaptation_dir, hash_column)
    results["adaptation_timeseries"] = {
        "directory": str(adaptation_dir),
        "total_rows": adaptation_stats["total_rows"],
        "unique_count": len(adaptation_stats["unique_hashes"]),
        "hashes": adaptation_stats["unique_hashes"],
        "files": adaptation_stats["files"],
    }

    # 3. Analyze other_timeseries
    logger.info(f"\n3. Other Timeseries: {other_dir.name}")
    logger.info("-" * 80)
    other_stats = count_unique_hashes_directory(other_dir, hash_column)
    results["other_timeseries"] = {
        "directory": str(other_dir),
        "total_rows": other_stats["total_rows"],
        "unique_count": len(other_stats["unique_hashes"]),
        "hashes": other_stats["unique_hashes"],
        "files": other_stats["files"],
    }

    # 4. Analyze full_timeseries if exists
    logger.info(f"\n4. Full Timeseries: {full_dir.name}")
    logger.info("-" * 80)
    full_stats = count_unique_hashes_directory(full_dir, hash_column)
    results["full_timeseries"] = {
        "directory": str(full_dir),
        "total_rows": full_stats["total_rows"],
        "unique_count": len(full_stats["unique_hashes"]),
        "hashes": full_stats["unique_hashes"],
        "files": full_stats["files"],
    }

    # 5. Calculate overlap and duplication
    logger.info("\n" + "="*80)
    logger.info("SUMMARY & DUPLICATION ANALYSIS")
    logger.info("="*80)

    # Adaptation timeseries analysis
    if adaptation_stats["total_rows"] > 0:
        adaptation_duplication_rate = (
            (adaptation_stats["total_rows"] - len(adaptation_stats["unique_hashes"])) /
            adaptation_stats["total_rows"] * 100
        )
        logger.info(f"\nAdaptation Timeseries:")
        logger.info(f"  Total rows across all files: {adaptation_stats['total_rows']:,}")
        logger.info(f"  Unique text hashes: {len(adaptation_stats['unique_hashes']):,}")
        logger.info(f"  Duplicate entries: {adaptation_stats['total_rows'] - len(adaptation_stats['unique_hashes']):,}")
        logger.info(f"  Duplication rate: {adaptation_duplication_rate:.2f}%")

        results["adaptation_duplication_rate"] = adaptation_duplication_rate

    # Other timeseries analysis
    if other_stats["total_rows"] > 0:
        other_duplication_rate = (
            (other_stats["total_rows"] - len(other_stats["unique_hashes"])) /
            other_stats["total_rows"] * 100
        )
        logger.info(f"\nOther Timeseries:")
        logger.info(f"  Total rows across all files: {other_stats['total_rows']:,}")
        logger.info(f"  Unique text hashes: {len(other_stats['unique_hashes']):,}")
        logger.info(f"  Duplicate entries: {other_stats['total_rows'] - len(other_stats['unique_hashes']):,}")
        logger.info(f"  Duplication rate: {other_duplication_rate:.2f}%")

        results["other_duplication_rate"] = other_duplication_rate

    # Full timeseries analysis
    if full_stats["total_rows"] > 0:
        full_duplication_rate = (
            (full_stats["total_rows"] - len(full_stats["unique_hashes"])) /
            full_stats["total_rows"] * 100
        )
        logger.info(f"\nFull Timeseries:")
        logger.info(f"  Total rows across all files: {full_stats['total_rows']:,}")
        logger.info(f"  Unique text hashes: {len(full_stats['unique_hashes']):,}")
        logger.info(f"  Duplicate entries: {full_stats['total_rows'] - len(full_stats['unique_hashes']):,}")
        logger.info(f"  Duplication rate: {full_duplication_rate:.2f}%")

        results["full_duplication_rate"] = full_duplication_rate

    # Compare main file vs combined timeseries
    if results["main"]["unique_count"] > 0:
        combined_timeseries_hashes = (
            adaptation_stats["unique_hashes"] | other_stats["unique_hashes"]
        )

        logger.info(f"\nComparison:")
        logger.info(f"  Main file unique hashes: {results['main']['unique_count']:,}")
        logger.info(f"  Adaptation timeseries unique: {len(adaptation_stats['unique_hashes']):,}")
        logger.info(f"  Other timeseries unique: {len(other_stats['unique_hashes']):,}")
        logger.info(f"  Combined timeseries unique: {len(combined_timeseries_hashes):,}")
        logger.info(f"  Full timeseries unique: {len(full_stats['unique_hashes']):,}")

        # Check if adaptation + other = main
        missing_in_timeseries = results["main"]["hashes"] - combined_timeseries_hashes
        extra_in_timeseries = combined_timeseries_hashes - results["main"]["hashes"]

        if missing_in_timeseries:
            logger.warning(f"  Missing in timeseries (in main but not in adaptation+other): {len(missing_in_timeseries):,}")
        if extra_in_timeseries:
            logger.warning(f"  Extra in timeseries (in adaptation+other but not in main): {len(extra_in_timeseries):,}")

        results["missing_in_timeseries"] = len(missing_in_timeseries)
        results["extra_in_timeseries"] = len(extra_in_timeseries)

    logger.success("\nAnalysis complete!")

    return results


def main():
    """Command-line interface for duplicate analysis."""
    parser = argparse.ArgumentParser(
        description="Analyze duplicate text hashes across datasets"
    )
    parser.add_argument(
        "--main-file",
        default=None,
        help="Path to main classified file (default: data/processed/CRS-all-classified.parquet)"
    )
    parser.add_argument(
        "--adaptation-dir",
        default=None,
        help="Path to adaptation_timeseries directory (default: data/processed/adaptation_timeseries)"
    )
    parser.add_argument(
        "--other-dir",
        default=None,
        help="Path to other_timeseries directory (default: data/processed/other_timeseries)"
    )
    parser.add_argument(
        "--full-dir",
        default=None,
        help="Path to full_timeseries directory (default: data/processed/full_timeseries)"
    )
    parser.add_argument(
        "--hash-column",
        default="text_hash",
        help="Name of the hash column (default: text_hash)"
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
        hash_column=args.hash_column
    )


if __name__ == "__main__":
    main()
