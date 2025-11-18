import os
import sys
import time
import shutil
from pathlib import Path
import typer

# Import the scripts that define the pipeline steps
# We will "monkey-patch" their configurations
from mt_module.pipeline import deduplicate
from mt_module.pipeline import classifier
from mt_module.pipeline import merge
from mt_module.pipeline import rehydrate
from mt_module.pipeline import evaluation

# Import config validation
from mt_module.pipeline.config_schema import load_config, PipelineConfig

app = typer.Typer()

def run_pipeline(config: PipelineConfig):
    """
    Coordinates the full data processing or evaluation pipeline.

    Args:
        config: Validated PipelineConfig object containing all settings
    """
    print(f"--- Starting pipeline in '{config.mode}' mode ---")
    print(f"Input file: {config.input_file}")
    print(f"Batch size set to: {config.batch_size}")

    # --- 1. Define File Names ---
    # Create filenames based on the input file's name
    base_name = os.path.splitext(os.path.basename(config.input_file))[0]
    file_extension = os.path.splitext(config.input_file)[1].lower()

    # Files for the classification pipeline
    pipeline_data_dir = f"{config.output_base_dir}/{base_name}_pipeline_data"
    unique_texts_file = f"{pipeline_data_dir}/{base_name}_unique.parquet"
    classified_batches_dir = f"{pipeline_data_dir}/{base_name}_classified_batches"
    merged_classified_file = f"{pipeline_data_dir}/{base_name}_classified_FINAL.parquet"

    # Final output files
    rehydrated_file = f"{pipeline_data_dir}/{base_name}_rehydrated{file_extension}"

    os.makedirs(pipeline_data_dir, exist_ok=True)


    # --- 2. Set Configurations for all imported scripts ---

    # deduplicate.py config
    deduplicate.SOURCE_FILE = config.input_file
    deduplicate.UNIQUE_TEXTS_FILE = unique_texts_file
    deduplicate.HASH_ID_COLUMN = config.text_hash_id
    deduplicate.FILTER_DICT = config.filter_dict
    deduplicate.CLASSIFY_COLS = config.classify_cols
    deduplicate.TEXT_COL = config.text_column

    # merge.py config
    merge.SOURCE_DIR = classified_batches_dir
    merge.FINAL_FILE = merged_classified_file
    merge.ID_COLUMN = config.text_hash_id

    # rehydrate.py config
    rehydrate.SOURCE_FILE = config.input_file
    rehydrate.CLASSIFIED_FILE = merged_classified_file
    rehydrate.REHYDRATED_FILE = rehydrated_file
    rehydrate.HASH_ID_COLUMN = config.text_hash_id
    rehydrate.TEXT_COL = config.text_column

    # evaluation.py config (only used in 'evaluate' mode)
    evaluation.REHYDRATED_EVAL_FILE = rehydrated_file
    evaluation.LABELS = config.labels
    
    # --- 3. Run Pipeline Steps ---
    start_time = time.time()
    
    try:
        print("\n--- STEP 1: Deduplicating ---")
        number_of_projects = deduplicate.deduplicate_texts()
        
        print("\n--- STEP 2: Classifying ---")
        batch_size = config.batch_size
        if number_of_projects < 2 * batch_size:
            batch_size = number_of_projects / (2 * config.num_workers)

        # classifier.py config
        classifier.INPUT_FILE = unique_texts_file
        classifier.OUTPUT_DIR = classified_batches_dir
        classifier.PROJECT_ID_COLUMN = config.text_hash_id
        classifier.PROJECT_TEXT = config.text_column
        classifier.BATCH_SIZE = batch_size
        classifier.TOTAL_CONCURRENT_REQUESTS = config.max_requests
        classifier.NUM_WORKERS = config.num_workers
        classifier.SYSTEM_MESSAGE_FILE = config.prompt_file
        classifier.BASE_NAME = base_name
        classifier.LABELS = config.labels

        classifier.main() # This is the long-running step
        
        print("\n--- STEP 3: Merging Batches ---")
        merge.merge_batches()
        
        print("\n--- STEP 4: Rehydrating Data ---")
        rehydrate.rehydrate_data()
        
        # --- 4. Run Evaluation (if in that mode) ---
        if config.mode == 'evaluate':
            print("\n--- STEP 5: Evaluating Results ---")
            evaluation.evaluate_performance()

        # --- 5. Cleanup ---
        if config.cleanup_intermediate_files:
            print("\n--- STEP 6: Cleaning up intermediate files ---")

            # 1. Delete the batches directory
            if os.path.exists(classified_batches_dir):
                try:
                    shutil.rmtree(classified_batches_dir)
                    print(f"Successfully deleted directory: {classified_batches_dir}")
                except Exception as e:
                    print(f"Warning: Could not delete {classified_batches_dir}. Error: {e}")

            # 2. Delete the unique texts file
            if os.path.exists(unique_texts_file):
                try:
                    os.remove(unique_texts_file)
                    print(f"Successfully deleted file: {unique_texts_file}")
                except Exception as e:
                    print(f"Warning: Could not delete {unique_texts_file}. Error: {e}")

            # 3. Delete the merged classified file
            if os.path.exists(merged_classified_file):
                try:
                    os.remove(merged_classified_file)
                    print(f"Successfully deleted file: {merged_classified_file}")
                except Exception as e:
                    print(f"Warning: Could not delete {merged_classified_file}. Error: {e}")
        else:
            print("\n--- STEP 6: Skipping cleanup (cleanup_intermediate_files=False) ---")

        end_time = time.time()
        print(f"\n--- Pipeline '{config.mode}' complete! ---")
        print(f"Total time: {(end_time - start_time):.2f} seconds")
        print(f"Final output file: {rehydrated_file}")

    except Exception as e:
        print(f"\n--- PIPELINE FAILED ---")
        print(f"An error occurred: {e}")
        sys.exit(1)

@app.command()
def main(
    config_file: Path = typer.Argument(
        ...,
        help="Path to the YAML configuration file."
    )
):
    # Load and validate configuration
    try:
        config = load_config(config_file)
    except Exception as e:
        print(f"Error loading configuration: {e}")
        sys.exit(1)

    # Run the pipeline with validated config
    run_pipeline(config)

if __name__ == "__main__":
    app()
