import pandas as pd
import os
import hashlib
from loguru import logger
from mt_module.pipeline import pipeline_utils

# --- Configuration ---
# The *original* large file (same as in deduplicate.py)
SOURCE_FILE = "large_project_data.parquet"
# The final *classified* file (output from merge.py)
CLASSIFIED_FILE = "classified_projects_FINAL.parquet"
# The final, rehydrated file with 1M+ rows and classifications
REHYDRATED_FILE = "projects_with_classification_FINAL.parquet"

# Config must match deduplicate.py
TEXT_COL = "text"
HASH_ID_COLUMN = "text_hash"

# --- NEW CONFIG ---
PIPELINE_MODE = "process"  # Default, will be set by main.py

# Dictionary of columns and values to filter and label as "OTHER"
# Must match the FILTER_DICT used in deduplicate.py
# Example: {"SectorCode": [720.0, 730.0], "Status": ["Cancelled"]}
FILTER_DICT = {}

# --- END NEW CONFIG ---

# --- Must use the *exact same* hashing function ---
def create_text_hash(row, cols):
    """Creates a stable SHA256 hash for a row's text columns."""
    text_to_hash = ""
    for col in cols:
        text_to_hash += str(row.get(col, "")) + "||"

    return hashlib.sha256(text_to_hash.encode('utf-8')).hexdigest()



def rehydrate_data():
    logger.info("Starting data rehydration")

    # 1. Check for files
    if not os.path.exists(SOURCE_FILE) or not os.path.exists(CLASSIFIED_FILE):
        logger.error("Missing required files")
        logger.error(f"Ensure {SOURCE_FILE} and {CLASSIFIED_FILE} exist")
        return

    # 2. Load the classified (small) file
    logger.debug(f"Loading classified data from {CLASSIFIED_FILE}")
    try:
        # We only need the hash and the classification
        classified_df = pd.read_parquet(CLASSIFIED_FILE, columns=[HASH_ID_COLUMN, "classification"])
        logger.info(f"Loaded {len(classified_df)} unique classifications")

        # Ensure the merge key is clean (no duplicates)
        classified_df = classified_df.drop_duplicates(subset=[HASH_ID_COLUMN], keep='first')

        # 3. Load the original (large) file
        logger.debug(f"Loading original data from {SOURCE_FILE}")
        # This utility reads all columns by default, which is what we want
        original_df = pipeline_utils.read_data(SOURCE_FILE)
        logger.info(f"Loaded {len(original_df)} original rows")

        # 4. Create the hash on the original file
        logger.debug("Creating text hashes on original data")
        text_columns = [TEXT_COL]
        original_df[HASH_ID_COLUMN] = original_df.apply(
            lambda row: create_text_hash(row, text_columns),
            axis=1
        )

        # 5. Perform the join
        logger.debug("Merging classifications back to original data")
        # Use left join to keep all original rows
        rehydrated_df = original_df.merge(
            classified_df,
            on=HASH_ID_COLUMN,
            how='left'
        )

        # --- NEW: Apply 'OTHER' label to filtered rows ---
        if PIPELINE_MODE == 'process' and FILTER_DICT:
            logger.debug(f"Applying 'OTHER' label to filtered rows based on FILTER_DICT: {FILTER_DICT}")

            # Build a combined condition for all filter criteria
            combined_condition = None

            for col, values_to_filter in FILTER_DICT.items():
                if col not in rehydrated_df.columns:
                    logger.warning(f"'{col}' not found in rehydrated data. Skipping this filter")
                    continue

                # Create condition for this column
                col_condition = rehydrated_df[col].isin(values_to_filter)

                # Combine with previous conditions using OR (any match should be labeled OTHER)
                if combined_condition is None:
                    combined_condition = col_condition
                else:
                    combined_condition = combined_condition | col_condition

            # Apply 'OTHER' label to rows matching filter AND without classification
            if combined_condition is not None:
                condition = combined_condition & rehydrated_df['classification'].isnull()
                count_to_label = condition.sum()

                if count_to_label > 0:
                    rehydrated_df.loc[condition, 'classification'] = 'OTHER'
                    logger.debug(f"Labeled {count_to_label} rows as 'OTHER'")
                else:
                    logger.debug("No rows found matching filter criteria with null classification")
            else:
                logger.debug("No valid filter columns found in rehydrated data")
        # --- END NEW LOGIC ---

        # Drop the temporary hash column if you want
        rehydrated_df = rehydrated_df.drop(columns=[HASH_ID_COLUMN])

        # 6. Save the final, large file
        final_rows = len(rehydrated_df)
        pipeline_utils.write_data(rehydrated_df, REHYDRATED_FILE)

        logger.info(f"--- Rehydration Complete ---")
        logger.info(f"Saved {final_rows} rows to {REHYDRATED_FILE}")

    except Exception as e:
        logger.error(f"Rehydration error: {e}")


if __name__ == "__main__":
    rehydrate_data()