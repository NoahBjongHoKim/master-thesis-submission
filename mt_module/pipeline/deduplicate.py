import os
import hashlib

from sqlalchemy.orm.base import INCLUDE_PENDING_MUTATIONS

from mt_module.pipeline import pipeline_utils
import pandas as pd

# --- Configuration ---
# These are now DEFAULTS and will be overridden by main.py
SOURCE_FILE = "large_project_data.parquet"
UNIQUE_TEXTS_FILE = "unique_texts_to_classify.parquet"

TEXT_COL = "text"
HASH_ID_COLUMN = "text_hash"
EVALUATION_COL = "HandClassified"

# Dictionary of columns and values to filter OUT (exclude from classification)
# Example: {"SectorCode": [720.0, 730.0], "Status": ["Cancelled"]}
FILTER_DICT = {}

# List of columns to concatenate into the text for classification
# These will be concatenated IN ORDER, with TEXT_COL added last automatically
# Example: ["RecipientName", "ProjectTitle"]
CLASSIFY_COLS = []


# --- END NEW CONFIG ---


def create_text_hash(row, cols):
    """Creates a stable SHA256 hash for a row's text columns."""
    text_to_hash = ""
    for col in cols:
        text_to_hash += str(row.get(col, "")) + "||"

    return hashlib.sha256(text_to_hash.encode('utf-8')).hexdigest()


def deduplicate_texts():
    print(f"Starting deduplication of {SOURCE_FILE}...")
    print(f"Filter configuration: {FILTER_DICT if FILTER_DICT else 'None (no filtering)'}")
    print(f"Additional columns to include: {CLASSIFY_COLS if CLASSIFY_COLS else 'None (text only)'}")

    if not os.path.exists(SOURCE_FILE):
        print(f"Error: Source file not found: {SOURCE_FILE}")
        return

    # 1. Check which columns are actually in the file
    try:
        available_columns = pipeline_utils.get_column_names(SOURCE_FILE)
    except Exception as e:
        print(f"Error reading schema from {SOURCE_FILE}: {e}")
        return

    # 2. Build the list of columns to read
    cols_to_read = [TEXT_COL]  # Always need the text column

    # Add columns from CLASSIFY_COLS if they exist
    valid_classify_cols = []
    for col in CLASSIFY_COLS:
        if col in available_columns:
            if col not in cols_to_read:
                cols_to_read.append(col)
                valid_classify_cols.append(col)
        else:
            print(f"Warning: Column '{col}' in CLASSIFY_COLS not found in {SOURCE_FILE}. Skipping.")

    # Add columns from FILTER_DICT if they exist
    valid_filter_cols = {}
    for col, values in FILTER_DICT.items():
        if col in available_columns:
            if col not in cols_to_read:
                cols_to_read.append(col)
            valid_filter_cols[col] = values
        else:
            print(f"Warning: Column '{col}' in FILTER_DICT not found in {SOURCE_FILE}. Skipping filter.")

    # Add evaluation column if it exists
    has_evaluation = EVALUATION_COL in available_columns
    if has_evaluation:
        print(f"Found '{EVALUATION_COL}' column, will preserve it for evaluation.")
        if EVALUATION_COL not in cols_to_read:
            cols_to_read.append(EVALUATION_COL)
    else:
        print(f"No '{EVALUATION_COL}' column found (this is normal for production data).")

    # 3. Read the data
    print(f"\nReading {SOURCE_FILE}...")
    print(f"Columns to read: {', '.join(cols_to_read)}")

    try:
        df = pipeline_utils.read_data(SOURCE_FILE, columns=cols_to_read)
        initial_rows = len(df)
        print(f"Read {initial_rows} total rows.")

        if initial_rows == 0:
            print("Source file is empty.")
            return

        # 4. Create hash based on ORIGINAL text column (before concatenation)
        print("\nCreating unique hash for each row (based on original text)...")
        df[HASH_ID_COLUMN] = df.apply(
            lambda row: create_text_hash(row, [TEXT_COL]),
            axis=1
        )

        # 5. Deduplicate based on hash
        print("Dropping duplicates based on hash...")
        unique_df = df.drop_duplicates(subset=[HASH_ID_COLUMN], keep='first')
        total_unique_rows = len(unique_df)
        print(f"Unique text rows: {total_unique_rows} (removed {initial_rows - total_unique_rows} duplicates)")

        # 6. Apply filters to exclude rows
        df_to_classify = unique_df.copy()
        if valid_filter_cols:
            print(f"\nApplying filters to exclude rows...")
            for col, values_to_exclude in valid_filter_cols.items():
                before_filter = len(df_to_classify)
                df_to_classify = df_to_classify[~df_to_classify[col].isin(values_to_exclude)]
                after_filter = len(df_to_classify)
                excluded_count = before_filter - after_filter
                print(f"  - Excluded {excluded_count} rows where '{col}' in {values_to_exclude}")

        # 7. Concatenate additional columns into text
        if valid_classify_cols:
            print(f"\nConcatenating columns into text for classification...")
            print(f"Order: {' + '.join(valid_classify_cols + [TEXT_COL])}")

            # Build concatenated text: additional cols first, then original text last
            def concatenate_row(row):
                parts = []
                # Add each classify column
                for col in valid_classify_cols:
                    val = str(row.get(col, '')).strip()
                    if val:
                        parts.append(val)
                # Add original text last
                text_val = str(row.get(TEXT_COL, '')).strip()
                if text_val:
                    parts.append(text_val)
                return ' '.join(parts)

            df_to_classify[TEXT_COL] = df_to_classify.apply(concatenate_row, axis=1)
            print("Concatenation complete.")

        final_rows = len(df_to_classify)

        # 8. Prepare output
        print(f"\n--- Deduplication Complete ---")
        print(f"Original rows: {initial_rows}")
        print(f"Unique text rows: {total_unique_rows}")
        print(f"Rows after filtering: {final_rows}")

        # Output columns: hash, text (possibly concatenated), and evaluation if present
        output_columns = [HASH_ID_COLUMN, TEXT_COL]
        if has_evaluation and EVALUATION_COL in df_to_classify.columns:
            output_columns.append(EVALUATION_COL)

        print(f"\nSaving {final_rows} texts to {UNIQUE_TEXTS_FILE}...")
        print(f"Output columns: {', '.join(output_columns)}")
        df_to_classify[output_columns].to_parquet(UNIQUE_TEXTS_FILE, index=False)

        print("Done.")
        return final_rows

    except Exception as e:
        print(f"\n--- ERROR ---")
        print(f"An error occurred: {e}")
        import traceback
        traceback.print_exc()
        return 0


if __name__ == "__main__":
    # This still allows the script to be run standalone
    # but it will use the default configuration
    deduplicate_texts()