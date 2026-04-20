import os
import sys
import time
import shutil
from pathlib import Path
from loguru import logger

# Import the scripts that define the pipeline steps
from mt_module.pipeline import deduplicate, classifier, merge, rehydrate, evaluation
from mt_module.pipeline.config_schema import PipelineConfig

def run_pipeline(config: PipelineConfig):
    """
    Coordinates the full data processing or evaluation pipeline.

    Args:
        config: Validated PipelineConfig object containing all settings
    """
    if config.time_series:
        run_time_series_pipeline(config)
    else:
        run_single_file_pipeline(config)


def run_time_series_pipeline(config: PipelineConfig):
    """
    Run pipeline in time series mode: process all files with matching prefix sequentially.

    Args:
        config: Validated PipelineConfig object with time_series=True
    """
    logger.info(f"--- Starting TIME SERIES pipeline in '{config.mode}' mode ---")
    logger.info(f"Input directory: {config.input_file}")
    logger.info(f"File prefix: {config.input_prefix}")

    # Find all files matching the prefix (both CSV and Parquet)
    input_dir = Path(config.input_file)

    # Try both extensions
    parquet_files = list(input_dir.glob(f"{config.input_prefix}*.parquet"))
    csv_files = list(input_dir.glob(f"{config.input_prefix}*.csv"))
    files_to_process = sorted(parquet_files + csv_files, reverse=True)

    if not files_to_process:
        logger.error(f"No files found matching pattern '{config.input_prefix}*.[csv|parquet]' in {input_dir}")
        sys.exit(1)

    logger.info(f"Found {len(files_to_process)} files to process:")
    for f in files_to_process:
        logger.info(f"  - {f.name}")

    # Create processed directory
    processed_dir = Path(config.processed_dir)
    processed_dir.mkdir(parents=True, exist_ok=True)

    # Process each file sequentially
    overall_start_time = time.time()
    successful_files = []
    failed_files = []

    for idx, file_path in enumerate(files_to_process, 1):
        logger.info(f"\n{'='*80}")
        logger.info(f"Processing file {idx}/{len(files_to_process)}: {file_path.name}")
        logger.info(f"{'='*80}\n")

        try:
            # Create a modified config for this specific file
            file_config = config.model_copy(deep=True)
            file_config.time_series = False  # Disable time_series first (before setting input_file to avoid validation error)
            file_config.input_file = str(file_path)

            # Run the single file pipeline
            rehydrated_file = run_single_file_pipeline(file_config, return_output_path=True)

            # Move the rehydrated file to processed directory
            if rehydrated_file and Path(rehydrated_file).exists():
                final_name = Path(rehydrated_file).name
                final_path = processed_dir / final_name
                shutil.move(rehydrated_file, final_path)
                logger.info(f"Moved output to: {final_path}")
                successful_files.append(file_path.name)
            else:
                logger.warning(f"Output file not found: {rehydrated_file}")
                failed_files.append(file_path.name)

        except Exception as e:
            logger.error(f"Failed to process {file_path.name}: {e}")
            failed_files.append(file_path.name)
            continue

    overall_end_time = time.time()
    total_time = overall_end_time - overall_start_time

    # Summary
    logger.info(f"\n{'='*80}")
    logger.info("TIME SERIES PIPELINE SUMMARY")
    logger.info(f"{'='*80}")
    logger.info(f"Total files: {len(files_to_process)}")
    logger.info(f"Successful: {len(successful_files)}")
    logger.info(f"Failed: {len(failed_files)}")
    logger.info(f"Total time: {total_time:.2f} seconds ({total_time/3600:.2f} hours)")
    logger.info(f"Processed files stored in: {processed_dir}")

    if failed_files:
        logger.warning(f"Failed files: {', '.join(failed_files)}")

    logger.success("Time series pipeline complete!")


def run_single_file_pipeline(config: PipelineConfig, return_output_path: bool = False):
    """
    Run pipeline for a single file (original pipeline logic).

    Args:
        config: Validated PipelineConfig object with time_series=False
        return_output_path: If True, return the path to the rehydrated file

    Returns:
        Path to rehydrated file if return_output_path=True, otherwise None
    """
    logger.info(f"--- Starting pipeline in '{config.mode}' mode ---")
    logger.info(f"Input file: {config.input_file}")
    logger.info(f"Batch size: {config.batch_size}")

    # --- 1. Define File Names ---
    base_name = os.path.splitext(os.path.basename(config.input_file))[0]
    file_extension = os.path.splitext(config.input_file)[1].lower()
    pipeline_data_dir = f"{config.output_base_dir}/{base_name}_pipeline_data"
    unique_texts_file = f"{pipeline_data_dir}/{base_name}_unique.parquet"
    classified_batches_dir = f"{pipeline_data_dir}/{base_name}_classified_batches"
    merged_classified_file = f"{pipeline_data_dir}/{base_name}_classified_FINAL.parquet"
    rehydrated_file = f"{pipeline_data_dir}/{base_name}_rehydrated{file_extension}"
    pre_classified_cache_file = f"{pipeline_data_dir}/{base_name}_pre_classified_cache.parquet"

    os.makedirs(pipeline_data_dir, exist_ok=True)

    # --- 2. Set Configurations for all imported scripts ---
    deduplicate.SOURCE_FILE = config.input_file
    deduplicate.UNIQUE_TEXTS_FILE = unique_texts_file
    deduplicate.HASH_ID_COLUMN = config.text_hash_id
    deduplicate.FILTER_DICT = config.filter_dict
    deduplicate.CLASSIFY_COLS = config.classify_cols
    deduplicate.TEXT_COL = config.text_column
    deduplicate.PRE_CLASSIFIED_DIR = config.pre_classified_dir
    deduplicate.PRE_CLASSIFIED_CACHE_FILE = pre_classified_cache_file
    deduplicate.PRE_CLASSIFIED_COLS = list(config.classification_dimensions.keys())

    merge.SOURCE_DIR = classified_batches_dir
    merge.FINAL_FILE = merged_classified_file
    merge.ID_COLUMN = config.text_hash_id
    merge.PRE_CLASSIFIED_CACHE_FILE = pre_classified_cache_file

    rehydrate.SOURCE_FILE = config.input_file
    rehydrate.CLASSIFIED_FILE = merged_classified_file
    rehydrate.REHYDRATED_FILE = rehydrated_file
    rehydrate.HASH_ID_COLUMN = config.text_hash_id
    rehydrate.TEXT_COL = config.text_column
    rehydrate.CLASSIFICATION_DIMENSIONS = config.classification_dimensions
    rehydrate.PIPELINE_MODE = config.mode
    rehydrate.FILTER_DICT = config.filter_dict
    rehydrate.PROMPT_DEBUG = config.mode == 'prompt_debug'

    evaluation.REHYDRATED_EVAL_FILE = rehydrated_file
    evaluation.CLASSIFICATION_DIMENSIONS = config.classification_dimensions
    evaluation.PROMPT_DEBUG = config.mode == 'prompt_debug'
    evaluation.PROMPT_DEBUG_SAMPLE_SIZE = config.prompt_debug_sample_size

    # --- 3. Run Pipeline Steps ---
    start_time = time.time()

    try:
        logger.info("--- STEP 1: Deduplicating ---")
        number_of_projects = deduplicate.deduplicate_texts()

        logger.info("--- STEP 2: Classifying ---")
        batch_size = config.batch_size
        if number_of_projects < 14 * batch_size:
            batch_size = max(3, int(number_of_projects / (4 * config.num_workers)))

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
        classifier.LLM_NAME = config.llm_name
        classifier.PROMPT_REPETITION = config.prompt_repetition
        classifier.TEMPERATURE = config.temperature
        classifier.PROMPT_DEBUG = config.mode == 'prompt_debug'
        # Note: TEMPERATURE and PROMPT_DEBUG are also forwarded to workers via init_worker's initargs in classifier.main()

        classifier.main()

        logger.info("--- STEP 3: Merging Batches ---")
        merge.merge_batches()

        logger.info("--- STEP 4: Rehydrating Data ---")
        rehydrate.rehydrate_data()

        if config.mode in ('evaluate', 'prompt_debug'):
            logger.info("--- STEP 5: Evaluating Results ---")
            evaluation.evaluate_performance()

        if config.cleanup_intermediate_files:
            logger.info("--- STEP 6: Cleaning up intermediate files ---")
            if os.path.exists(classified_batches_dir):
                shutil.rmtree(classified_batches_dir)
            if os.path.exists(unique_texts_file):
                os.remove(unique_texts_file)
            if os.path.exists(merged_classified_file):
                os.remove(merged_classified_file)
            if os.path.exists(pre_classified_cache_file):
                os.remove(pre_classified_cache_file)

        end_time = time.time()
        logger.info(f"--- Pipeline '{config.mode}' complete! ---")
        logger.info(f"Total time: {(end_time - start_time):.2f} seconds")
        logger.info(f"Final output file: {rehydrated_file}")

        if return_output_path:
            return rehydrated_file

    except Exception as e:
        logger.error(f"--- PIPELINE FAILED ---")
        logger.error(f"Error: {e}")
        if return_output_path:
            return None
        sys.exit(1)
