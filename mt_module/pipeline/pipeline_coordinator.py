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

    os.makedirs(pipeline_data_dir, exist_ok=True)

    # --- 2. Set Configurations for all imported scripts ---
    deduplicate.SOURCE_FILE = config.input_file
    deduplicate.UNIQUE_TEXTS_FILE = unique_texts_file
    deduplicate.HASH_ID_COLUMN = config.text_hash_id
    deduplicate.FILTER_DICT = config.filter_dict
    deduplicate.CLASSIFY_COLS = config.classify_cols
    deduplicate.TEXT_COL = config.text_column

    merge.SOURCE_DIR = classified_batches_dir
    merge.FINAL_FILE = merged_classified_file
    merge.ID_COLUMN = config.text_hash_id

    rehydrate.SOURCE_FILE = config.input_file
    rehydrate.CLASSIFIED_FILE = merged_classified_file
    rehydrate.REHYDRATED_FILE = rehydrated_file
    rehydrate.HASH_ID_COLUMN = config.text_hash_id
    rehydrate.TEXT_COL = config.text_column
    rehydrate.CLASSIFICATION_DIMENSIONS = config.classification_dimensions
    rehydrate.PIPELINE_MODE = config.mode
    rehydrate.FILTER_DICT = config.filter_dict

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
            batch_size = max(3, int(number_of_projects / (2 * config.num_workers)))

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
        classifier.LLM_NAME = config.llm_name
        classifier.PROMPT_REPETITION = config.prompt_repetition
        classifier.TEMPERATURE = config.temperature
        # Note: TEMPERATURE is also forwarded to workers via init_worker's initargs in classifier.main()


        # RAG specific config
        classifier.RAG_ENABLED = config.rag_enabled
        classifier.VECTOR_STORE_PATH = config.vector_store_path
        classifier.RETRIEVAL_TOP_K = config.retrieval_top_k
        classifier.EMBEDDING_MODEL_NAME = config.embedding_model_name

        classifier.main()

        logger.info("--- STEP 3: Merging Batches ---")
        merge.merge_batches()

        logger.info("--- STEP 4: Rehydrating Data ---")
        rehydrate.rehydrate_data()

        if config.mode == 'evaluate':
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

        end_time = time.time()
        logger.info(f"--- Pipeline '{config.mode}' complete! ---")
        logger.info(f"Total time: {(end_time - start_time):.2f} seconds")
        logger.info(f"Final output file: {rehydrated_file}")

    except Exception as e:
        logger.error(f"--- PIPELINE FAILED ---")
        logger.error(f"Error: {e}")
        sys.exit(1)
