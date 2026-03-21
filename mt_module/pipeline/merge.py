import pyarrow.parquet as pq
import os
import glob
import pandas as pd
from loguru import logger

# --- Configuration ---
SOURCE_DIR = ""
FINAL_FILE = ""
# This MUST match the ID column in classifier.py
ID_COLUMN = ""
# Optional: path to a parquet file of pre-classified results written by deduplicate.py
PRE_CLASSIFIED_CACHE_FILE = ""

def merge_batches():
    logger.info(f"Starting merge from {SOURCE_DIR}")

    # 1. Find all the batch files
    batch_files = glob.glob(os.path.join(SOURCE_DIR, "*.parquet"))

    # Include pre-classified cache if present
    if PRE_CLASSIFIED_CACHE_FILE and os.path.exists(PRE_CLASSIFIED_CACHE_FILE):
        batch_files.append(PRE_CLASSIFIED_CACHE_FILE)
        logger.info(f"Including pre-classified cache: {PRE_CLASSIFIED_CACHE_FILE}")

    if not batch_files:
        logger.warning(f"No batch files found in '{SOURCE_DIR}'")
        return

    logger.info(f"Found {len(batch_files)} batch files")

    try:
        # 2. Read all files into a single PyArrow Table (memory-efficient)
        full_table = pq.read_table(batch_files)
        logger.debug(f"Total rows read: {len(full_table)}")

        # 3. (Optional but recommended) Drop any duplicates
        # This handles the rare case where the script crashed after
        # processing a batch but before saving, causing a re-run.
        logger.debug("Converting to Pandas to drop duplicates")
        final_df = full_table.to_pandas()

        initial_rows = len(final_df)
        final_df = final_df.drop_duplicates(subset=[ID_COLUMN], keep='first')
        final_rows = len(final_df)

        if initial_rows > final_rows:
            logger.debug(f"Dropped {initial_rows - final_rows} duplicate rows")
        logger.info(f"Total unique rows: {final_rows}")

        # 4. Write the final, clean file
        logger.debug(f"Writing final file to {FINAL_FILE}")
        final_df.to_parquet(FINAL_FILE, index=False, compression='snappy')
        final_df.to_csv(FINAL_FILE.replace('.parquet', '.csv'), index=False)

        logger.info(f"--- Merge Complete ---")
        logger.info(f"Final data: {FINAL_FILE}")

    except Exception as e:
        logger.error(f"Merge error: {e}")
        logger.error("Check the files in 'classified_batches'")

if __name__ == "__main__":
    merge_batches()
