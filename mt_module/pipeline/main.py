import os
import sys
import time
import shutil
from pathlib import Path
from typing import Optional
import typer
from loguru import logger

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
    logger.info(f"--- Starting pipeline in '{config.mode}' mode ---")
    logger.info(f"Input file: {config.input_file}")
    logger.info(f"Batch size: {config.batch_size}")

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
    rehydrate.CLASSIFICATION_DIMENSIONS = config.classification_dimensions

    # evaluation.py config (only used in 'evaluate' mode)
    evaluation.REHYDRATED_EVAL_FILE = rehydrated_file
    evaluation.CLASSIFICATION_DIMENSIONS = config.classification_dimensions
    
    # --- 3. Run Pipeline Steps ---
    start_time = time.time()
    
    try:
        logger.info("--- STEP 1: Deduplicating ---")
        number_of_projects = deduplicate.deduplicate_texts()

        logger.info("--- STEP 2: Classifying ---")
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
        classifier.CLASSIFICATION_DIMENSIONS = config.classification_dimensions
        classifier.EXAMPLES_FILE = config.examples_file

        classifier.main() # This is the long-running step

        logger.info("--- STEP 3: Merging Batches ---")
        merge.merge_batches()

        logger.info("--- STEP 4: Rehydrating Data ---")
        rehydrate.rehydrate_data()

        # --- 4. Run Evaluation (if in that mode) ---
        if config.mode == 'evaluate':
            logger.info("--- STEP 5: Evaluating Results ---")
            evaluation.evaluate_performance()

        # --- 5. Cleanup ---
        if config.cleanup_intermediate_files:
            logger.info("--- STEP 6: Cleaning up intermediate files ---")

            # 1. Delete the batches directory
            if os.path.exists(classified_batches_dir):
                try:
                    shutil.rmtree(classified_batches_dir)
                    logger.debug(f"Deleted directory: {classified_batches_dir}")
                except Exception as e:
                    logger.warning(f"Could not delete {classified_batches_dir}: {e}")

            # 2. Delete the unique texts file
            if os.path.exists(unique_texts_file):
                try:
                    os.remove(unique_texts_file)
                    logger.debug(f"Deleted file: {unique_texts_file}")
                except Exception as e:
                    logger.warning(f"Could not delete {unique_texts_file}: {e}")

            # 3. Delete the merged classified file
            if os.path.exists(merged_classified_file):
                try:
                    os.remove(merged_classified_file)
                    logger.debug(f"Deleted file: {merged_classified_file}")
                except Exception as e:
                    logger.warning(f"Could not delete {merged_classified_file}: {e}")
        else:
            logger.debug("Skipping cleanup (cleanup_intermediate_files=False)")

        end_time = time.time()
        logger.info(f"--- Pipeline '{config.mode}' complete! ---")
        logger.info(f"Total time: {(end_time - start_time):.2f} seconds")
        logger.info(f"Final output file: {rehydrated_file}")

    except Exception as e:
        logger.error(f"--- PIPELINE FAILED ---")
        logger.error(f"Error: {e}")
        sys.exit(1)


@app.command()
def main(
        config_file: Optional[Path] = typer.Argument(
            None,
            help="Path to the YAML configuration file."
        )
):
    # Check for debug mode via environment variable
    if os.getenv("DEBUG_MODE") == "1" or config_file is None:
        config_file = Path(
            "/Users/noahkim/Library/Mobile Documents/com~apple~CloudDocs/Documents/Studium/Master_Thesis/mt-repository/config_data/config_adaptation_types_classification.yaml")
        logger.info(f"Running in debug mode with config: {config_file}")

    # Load and validate configuration
    try:
        config = load_config(config_file)
    except Exception as e:
        logger.error(f"Error loading configuration: {e}")
        sys.exit(1)

    # Run the pipeline with validated config
    run_pipeline(config)


if __name__ == "__main__":
    app()
