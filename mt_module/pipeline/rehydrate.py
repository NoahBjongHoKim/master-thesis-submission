import pandas as pd
import os
import hashlib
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
SECTOR_COL = "SectorCode"
SECTORS_TO_LABEL = [720.0, 730.0]


# --- END NEW CONFIG ---

# --- Must use the *exact same* hashing function ---
def create_text_hash(row, cols):
    """Creates a stable SHA256 hash for a row's text columns."""
    text_to_hash = ""
    for col in cols:
        text_to_hash += str(row.get(col, "")) + "||"

    return hashlib.sha256(text_to_hash.encode('utf-8')).hexdigest()



def rehydrate_data():
    print("Starting data rehydration...")

    # 1. Check for files
    if not os.path.exists(SOURCE_FILE) or not os.path.exists(CLASSIFIED_FILE):
        print("Error: Missing required files.")
        print(f"Ensure {SOURCE_FILE} and {CLASSIFIED_FILE} exist.")
        return

    # 2. Load the classified (small) file
    print(f"Loading classified data from {CLASSIFIED_FILE}...")
    try:
        # We only need the hash and the classification
        classified_df = pd.read_parquet(CLASSIFIED_FILE, columns=[HASH_ID_COLUMN, "classification"])
        print(f"Loaded {len(classified_df)} unique classifications.")

        # Ensure the merge key is clean (no duplicates)
        classified_df = classified_df.drop_duplicates(subset=[HASH_ID_COLUMN], keep='first')

        # 3. Load the original (large) file
        print(f"Loading original data from {SOURCE_FILE}...")
        # This utility reads all columns by default, which is what we want
        original_df = pipeline_utils.read_data(SOURCE_FILE)
        print(f"Loaded {len(original_df)} original rows.")

        # 4. Create the hash on the original file
        print("Creating text hashes on original data (this may take a moment)...")
        text_columns = [TEXT_COL]
        original_df[HASH_ID_COLUMN] = original_df.apply(
            lambda row: create_text_hash(row, text_columns),
            axis=1
        )

        # 5. Perform the join
        print("Merging classifications back to original data...")
        # Use left join to keep all original rows
        rehydrated_df = original_df.merge(
            classified_df,
            on=HASH_ID_COLUMN,
            how='left'
        )

        # --- NEW: Apply 'OTHER' label to filtered sectors ---
        if PIPELINE_MODE == 'process':
            print(f"Applying 'OTHER' label to filtered sectors {SECTORS_TO_LABEL}...")

            if SECTOR_COL not in rehydrated_df.columns:
                print(f"Warning: '{SECTOR_COL}' not found in rehydrated data. Cannot apply 'OTHER' label.")
            else:
                # Find rows that match the sectors AND *don't* have a classification yet
                condition = (
                        rehydrated_df[SECTOR_COL].isin(SECTORS_TO_LABEL) &
                        rehydrated_df['classification'].isnull()
                )

                count_to_label = condition.sum()
                if count_to_label > 0:
                    rehydrated_df.loc[condition, 'classification'] = 'OTHER'
                    print(f"Successfully labeled {count_to_label} rows as 'OTHER'.")
                else:
                    print("No rows found matching sectors with null classification.")
        # --- END NEW LOGIC ---

        # Drop the temporary hash column if you want
        rehydrated_df = rehydrated_df.drop(columns=[HASH_ID_COLUMN])

        # 6. Save the final, large file
        final_rows = len(rehydrated_df)
        print(f"Saving {final_rows} rehydrated rows to {REHYDRATED_FILE}...")
        pipeline_utils.write_data(rehydrated_df, REHYDRATED_FILE)

        print(f"\n--- Rehydration Complete ---")
        print(f"Final file saved to {REHYDRATED_FILE}.")

    except Exception as e:
        print(f"\n--- ERROR ---")
        print(f"An error occurred: {e}")


if __name__ == "__main__":
    rehydrate_data()