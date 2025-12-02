import pandas as pd
import pyarrow.parquet as pq
from loguru import logger

def get_column_names(filepath):
    """
    Gets the list of column names from a Parquet or CSV file.
    """
    if filepath.endswith('.parquet'):
        try:
            return pq.read_schema(filepath).names
        except Exception as e:
            logger.error(f"Error reading Parquet schema: {e}")
            raise
    elif filepath.endswith('.csv'):
        try:
            # Read only the header row to get columns
            return pd.read_csv(filepath, nrows=0).columns.tolist()
        except Exception as e:
            logger.error(f"Error reading CSV header: {e}")
            raise
    else:
        raise ValueError(f"Unsupported file type (must be .csv or .parquet): {filepath}")

def read_data(filepath, columns=None):
    """
    Reads a Parquet or CSV file into a Pandas DataFrame.
    """
    logger.debug(f"Reading data from {filepath}")
    if filepath.endswith('.parquet'):
        try:
            return pd.read_parquet(filepath, columns=columns)
        except Exception as e:
            logger.error(f"Error reading Parquet file: {e}")
            raise
    elif filepath.endswith('.csv'):
        try:
            # pd.read_csv uses 'usecols' instead of 'columns'
            return pd.read_csv(filepath, usecols=columns, low_memory=False)
        except Exception as e:
            logger.error(f"Error reading CSV file: {e}")
    else:
        raise ValueError(f"Unsupported file type (must be .csv or .parquet): {filepath}")

def write_data(df, filepath):
    """
    Writes a Pandas DataFrame to a Parquet or CSV file.
    """
    logger.debug(f"Writing {len(df)} rows to {filepath}")
    if filepath.endswith('.parquet'):
        try:
            df.to_parquet(filepath, index=False, compression='snappy')
        except Exception as e:
            logger.error(f"Error writing Parquet file: {e}")
            raise
    elif filepath.endswith('.csv'):
        try:
            df.to_csv(filepath, index=False)
        except Exception as e:
            logger.error(f"Error writing CSV file: {e}")
            raise
    else:
        raise ValueError(f"Unsupported file type (must be .csv or .parquet): {filepath}")
