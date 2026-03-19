"""Data loading utilities for analysis."""

import re
from pathlib import Path
from typing import Optional, Tuple, Dict, Any

import polars as pl
import yaml

from mt_module.config import PROJ_ROOT


class DataLoader:
    """
    Centralized data loading for analysis.

    Automatically discovers and loads datasets from configured folders.

    Examples:
        >>> loader = DataLoader()
        >>>
        >>> # Load all files from a dataset folder
        >>> df = loader.load_dataset('adaptation_timeseries')
        >>>
        >>> # Load specific year range
        >>> df = loader.load_dataset('adaptation_timeseries', year_range=(2020, 2023))
        >>>
        >>> # Load with filters
        >>> df = loader.load_dataset('adaptation_timeseries',
        ...                          filters={'donor': 'Germany'})
        >>>
        >>> # Check available years
        >>> years = loader.list_available_years('adaptation_timeseries')
    """

    def __init__(self, config_path: Optional[Path] = None):
        """
        Initialize DataLoader.

        Args:
            config_path: Path to data_paths.yaml config file.
                        Defaults to config_analysis/data_paths.yaml
        """
        if config_path is None:
            config_path = PROJ_ROOT / 'config_analysis' / 'data_paths.yaml'

        self.config_path = config_path
        self._datasets_config = self._load_config()

    def _load_config(self) -> Dict:
        """Load dataset configuration from YAML."""
        if not self.config_path.exists():
            return {}

        with open(self.config_path, 'r') as f:
            return yaml.safe_load(f) or {}

    def load_dataset(
        self,
        name: str,
        year_range: Optional[Tuple[int, int]] = None,
        filters: Optional[Dict[str, Any]] = None
    ) -> pl.DataFrame:
        """
        Load a dataset by name.

        Args:
            name: Dataset name from config
            year_range: Optional (start_year, end_year) tuple to filter files
            filters: Optional dict of column filters to apply

        Returns:
            Polars DataFrame with combined data
        """
        if name not in self._datasets_config.get('datasets', {}):
            raise ValueError(
                f"Dataset '{name}' not found in config. "
                f"Available: {list(self._datasets_config.get('datasets', {}).keys())}"
            )

        config = self._datasets_config['datasets'][name]
        folder_path = PROJ_ROOT / config['path']

        if not folder_path.exists():
            raise FileNotFoundError(f"Dataset folder not found: {folder_path}")

        # Single file dataset
        if config.get('single_file', False):
            return self._load_single_file(folder_path)

        # Multi-file dataset
        files = self._discover_files(folder_path, year_range)

        if not files:
            raise FileNotFoundError(
                f"No files found in {folder_path}" +
                (f" for year range {year_range}" if year_range else "")
            )

        # Load and concatenate all files
        dfs = [pl.read_parquet(f) for f in files]
        combined = pl.concat(dfs)

        # Apply filters if provided
        if filters:
            combined = self._apply_filters(combined, filters)

        return combined

    def _load_single_file(self, folder_path: Path) -> pl.DataFrame:
        """Load a single-file dataset (supports both CSV and Parquet)."""
        # For single file, the path should point directly to the file
        # or we take the first .parquet/.csv file in the folder
        if folder_path.is_file():
            ext = folder_path.suffix.lower()
            if ext == '.parquet':
                return pl.read_parquet(folder_path)
            elif ext == '.csv':
                return pl.read_csv(
                    folder_path,
                    infer_schema_length=100000,  # Increased for better schema inference
                    ignore_errors=False  # Explicit error handling
                )
            else:
                raise ValueError(f"Unsupported file format: {ext}. Expected .parquet or .csv")

        # Look for parquet or csv files in the folder
        parquet_files = list(folder_path.glob('*.parquet'))
        csv_files = list(folder_path.glob('*.csv'))
        all_files = parquet_files + csv_files

        if not all_files:
            raise FileNotFoundError(f"No .parquet or .csv files found in {folder_path}")

        if len(all_files) > 1:
            raise ValueError(
                f"Multiple data files found in {folder_path}, "
                "but configured as single_file"
            )

        file_to_load = all_files[0]
        if file_to_load.suffix.lower() == '.parquet':
            return pl.read_parquet(file_to_load)
        else:
            return pl.read_csv(
                file_to_load,
                infer_schema_length=100000,  # Increased for better schema inference
                ignore_errors=False  # Explicit error handling
            )

    def _discover_files(
        self,
        folder_path: Path,
        year_range: Optional[Tuple[int, int]] = None
    ) -> list[Path]:
        """
        Discover all .parquet files in folder, optionally filtered by year.

        Args:
            folder_path: Folder to search
            year_range: Optional (start_year, end_year) tuple

        Returns:
            Sorted list of file paths
        """
        files = sorted(folder_path.glob('*.parquet'))

        if year_range:
            start, end = year_range
            files = [
                f for f in files
                if self._extract_year(f) in range(start, end + 1)
            ]

        return files

    def _extract_year(self, filepath: Path) -> Optional[int]:
        """
        Extract year from filename.

        Looks for 4-digit year patterns like 'year_2023' or '2023'.

        Args:
            filepath: Path to file

        Returns:
            Extracted year or None if not found
        """
        match = re.search(r'(\d{4})', filepath.name)
        return int(match.group(1)) if match else None

    def _apply_filters(self, df: pl.DataFrame, filters: Dict[str, Any]) -> pl.DataFrame:
        """
        Apply column filters to DataFrame.

        Args:
            df: Input DataFrame
            filters: Dict mapping column names to filter values

        Returns:
            Filtered DataFrame
        """
        for col, value in filters.items():
            if col not in df.columns:
                raise ValueError(f"Filter column '{col}' not found in DataFrame")

            if isinstance(value, (list, tuple)):
                df = df.filter(pl.col(col).is_in(value))
            else:
                df = df.filter(pl.col(col) == value)

        return df

    def list_available_years(self, dataset_name: str) -> list[int]:
        """
        List all available years for a dataset.

        Args:
            dataset_name: Name of dataset from config

        Returns:
            Sorted list of years
        """
        if dataset_name not in self._datasets_config.get('datasets', {}):
            raise ValueError(f"Dataset '{dataset_name}' not found in config")

        config = self._datasets_config['datasets'][dataset_name]
        folder_path = PROJ_ROOT / config['path']

        if not folder_path.exists():
            return []

        files = folder_path.glob('*.parquet')
        years = [self._extract_year(f) for f in files]
        return sorted([y for y in years if y is not None])

    def list_datasets(self) -> list[str]:
        """List all configured datasets."""
        return list(self._datasets_config.get('datasets', {}).keys())
