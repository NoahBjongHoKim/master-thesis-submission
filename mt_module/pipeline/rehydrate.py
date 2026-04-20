import pandas as pd
import os
import hashlib
from loguru import logger
from mt_module.pipeline import pipeline_utils

# --- Configuration ---
SOURCE_FILE = ""
CLASSIFIED_FILE = ""
REHYDRATED_FILE = ""

TEXT_COL = ""
HASH_ID_COLUMN = ""

PIPELINE_MODE = ""

FILTER_DICT = {}

CLASSIFICATION_DIMENSIONS = {}

PROMPT_DEBUG = False  # When True, cot/reasoning columns are included in rehydration


# --- Must use the *exact same* hashing function ---
def create_text_hash(row, cols):
    """Creates a stable SHA256 hash for a row's text columns."""
    text_to_hash = ""
    for col in cols:
        text_to_hash += str(row.get(col, "")) + "||"

    return hashlib.sha256(text_to_hash.encode('utf-8')).hexdigest()


def get_output_columns():
    """
    Get all output column names based on classification dimensions.

    In prompt_debug mode, also includes the cot column for each prompt_chain
    and the reasoning column for each child.

    Returns:
        List of column names to read from the classified file.
    """
    output_columns = []

    for dim_name, dim_config in CLASSIFICATION_DIMENSIONS.items():
        if dim_config.type == 'label':
            output_columns.append(dim_name)
        elif dim_config.type == 'prompt_chain':
            # Only sector columns (no primary column)
            output_columns.extend(dim_config.children.keys())
            if PROMPT_DEBUG:
                output_columns.append("_cot")
                output_columns.append("_labels")
                for child_name in dim_config.children:
                    output_columns.append(f"{child_name}_reasoning")
        elif dim_config.type == 'label_list':
            output_columns.append(dim_config.output_column)

    return output_columns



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
        # Get all output columns based on classification dimensions
        output_columns = get_output_columns()
        columns_to_read = [HASH_ID_COLUMN] + output_columns

        classified_df = pd.read_parquet(CLASSIFIED_FILE, columns=columns_to_read)
        logger.info(f"Loaded {len(classified_df)} unique classifications with {len(output_columns)} output column(s)")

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

        # --- Apply default label to filtered rows for label-type dimensions ---
        if PIPELINE_MODE == 'process' and FILTER_DICT:
            logger.debug(f"Applying default labels to filtered rows based on FILTER_DICT: {FILTER_DICT}")

            # Build a combined condition for all filter criteria
            combined_condition = None

            for col, values_to_filter in FILTER_DICT.items():
                if col not in rehydrated_df.columns:
                    logger.warning(f"'{col}' not found in rehydrated data. Skipping this filter")
                    continue

                # Create condition for this column
                col_condition = rehydrated_df[col].isin(values_to_filter)

                # Combine with previous conditions using OR (any match should be labeled with default)
                if combined_condition is None:
                    combined_condition = col_condition
                else:
                    combined_condition = combined_condition | col_condition

            # Apply defaults to filtered rows for each dimension type
            if combined_condition is not None:
                total_labeled = 0
                for dim_name, dim_config in CLASSIFICATION_DIMENSIONS.items():
                    if dim_config.type == 'label':
                        if dim_name in rehydrated_df.columns:
                            condition = combined_condition & rehydrated_df[dim_name].isnull()
                            count_to_label = condition.sum()
                            if count_to_label > 0:
                                default_label = dim_config.categories[0]
                                rehydrated_df.loc[condition, dim_name] = default_label
                                logger.debug(f"Labeled {count_to_label} rows as '{default_label}' for dimension '{dim_name}'")
                                total_labeled += count_to_label
                        else:
                            logger.warning(f"Label dimension '{dim_name}' not found in rehydrated data")

                    elif dim_config.type == 'prompt_chain':
                        # all sector binary columns default to 0
                        for child_name in dim_config.children:
                            if child_name in rehydrated_df.columns:
                                condition = combined_condition & rehydrated_df[child_name].isnull()
                                count_to_label = condition.sum()
                                if count_to_label > 0:
                                    rehydrated_df.loc[condition, child_name] = 0
                                    total_labeled += count_to_label

                    elif dim_config.type == 'label_list':
                        # default to empty list
                        col = dim_config.output_column
                        if col in rehydrated_df.columns:
                            condition = combined_condition & rehydrated_df[col].isnull()
                            count_to_label = condition.sum()
                            if count_to_label > 0:
                                rehydrated_df.loc[condition, col] = rehydrated_df.loc[condition, col].apply(
                                    lambda x: [] if not isinstance(x, list) else x
                                )
                                total_labeled += count_to_label

                if total_labeled == 0:
                    logger.debug("No rows found matching filter criteria with null label dimensions")
            else:
                logger.debug("No valid filter columns found in rehydrated data")
        # --- END FILTER LOGIC ---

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