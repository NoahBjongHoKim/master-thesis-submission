import pyarrow.parquet as pq
import os
import glob
import pandas as pd

# --- Configuration ---
SOURCE_DIR = "../Data/CRS/classified_batches"
FINAL_FILE = "../Data/CRS/classified_projects.parquet"
# This MUST match the ID column in classifier.py
ID_COLUMN = "text_hash"

def merge_batches():
    print(f"Starting merge of files in {SOURCE_DIR}...")

    # 1. Find all the batch files
    batch_files = glob.glob(os.path.join(SOURCE_DIR, "*.parquet"))

    if not batch_files:
        print(f"No batch files found in '{SOURCE_DIR}'. Exiting.")
        return

    print(f"Found {len(batch_files)} batch files. Reading...")
    
    try:
        # 2. Read all files into a single PyArrow Table (memory-efficient)
        full_table = pq.read_table(batch_files)
        print(f"Total rows read: {len(full_table)}")

        # 3. (Optional but recommended) Drop any duplicates
        # This handles the rare case where the script crashed after
        # processing a batch but before saving, causing a re-run.
        print("Converting to Pandas to drop duplicates...")
        final_df = full_table.to_pandas()
        
        initial_rows = len(final_df)
        final_df = final_df.drop_duplicates(subset=[ID_COLUMN], keep='first')
        final_rows = len(final_df)
        
        if initial_rows > final_rows:
            print(f"Dropped {initial_rows - final_rows} duplicate rows.")
        print(f"Total unique rows: {final_rows}")

        # 4. Write the final, clean file
        print(f"Writing final file to {FINAL_FILE}...")
        final_df.to_parquet(FINAL_FILE, index=False, compression='snappy')
        final_df.to_csv(FINAL_FILE.replace('.parquet', '.csv'), index=False)

        print(f"\n--- Merge Complete! ---")
        print(f"Final data saved to: {FINAL_FILE}")
        
    except Exception as e:
        print(f"\n--- ERROR during merge ---")
        print(f"An error occurred: {e}")
        print("Please check the files in 'classified_batches'.")

if __name__ == "__main__":
    merge_batches()
