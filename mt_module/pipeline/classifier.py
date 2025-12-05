import os
import time
import json
import pyarrow.parquet as pq
import httpx
import asyncio
import uuid
from multiprocessing import Pool
from loguru import logger
from mt_module.pipeline import merge
from mt_module.config import LOGS_DIR

# --- Configuration ---
INPUT_FILE = ""
OUTPUT_DIR = ""
SYSTEM_MESSAGE_FILE = ""
EXAMPLES_FILE = ""
PROJECT_ID_COLUMN = ""
PROJECT_TEXT = ""
BASE_NAME = ""
CLASSIFICATION_DIMENSIONS = {}

API_KEY = os.getenv("API_KEY", "")
API_URL = os.getenv("API_URL", "")

BATCH_SIZE = 10000
NUM_WORKERS = 6
TOTAL_CONCURRENT_REQUESTS = 100

# --- API & Worker Functions ---
def load_system_message():
    """Loads the system message from a file."""
    try:
        with open(SYSTEM_MESSAGE_FILE, 'r') as f:
            return f.read()
    except FileNotFoundError as e:
        logger.error(f"{SYSTEM_MESSAGE_FILE} not found. {e}")
        logger.error("Please create this file and add your system prompt to it.")
        exit(1)

def load_examples():
    """Loads the system message from a file."""
    try:
        with open(EXAMPLES_FILE, 'r') as f:
            return f.read()
    except FileNotFoundError as e:
        logger.error(f"{EXAMPLES_FILE} not found. {e}")
        logger.error("Please create this file and add your system prompt to it.")
        exit(1)


def normalize_scores(scores_dict):
    """
    Normalize scores to sum to 1.0.

    Args:
        scores_dict: Dictionary of category: score pairs

    Returns:
        Dictionary with normalized scores
    """
    total = sum(scores_dict.values())
    if total == 0:
        # If all scores are 0, return default: 1.0 at first position, 0.0 for others
        return {n: 1.0 if i == 0 else 0.0 for i, n in enumerate(scores_dict.keys())}
    return {k: v / total for k, v in scores_dict.items()}


def get_dynamic_label(result_text, labels_to_check, default_label):
    """
    Extract a single label from text response for 'label' type classification.

    Args:
        result_text: The text response from the model
        labels_to_check: List of valid labels
        default_label: Default label if no match found

    Returns:
        The matched label or default label
    """
    upper_text = result_text.upper()
    for label in labels_to_check:
        if label.upper() in upper_text:
            return label
    return default_label


def parse_classification_response(result_text, classification_dimensions):
    """
    Parse the classification response based on the configured dimensions.

    Args:
        result_text: The raw response text from the API
        classification_dimensions: Dict of dimension configs

    Returns:
        Dictionary with results for each dimension. Format depends on dimension type:
        - label type: {dimension_name: "label_value"}
        - graded type: {dimension_name: {category1: score1, category2: score2, ...}}
    """
    results = {}

    # Check if we have any graded dimensions (expect JSON response)
    has_graded = any(dim.type == 'graded' for dim in classification_dimensions.values())

    if has_graded:
        # Try to parse as JSON
        try:
            # Extract JSON from markdown code blocks if present
            text_to_parse = result_text.strip()
            if '```json' in text_to_parse.lower():
                # Extract content between ```json and ```
                start_idx = text_to_parse.lower().find('```json') + 7
                end_idx = text_to_parse.find('```', start_idx)
                text_to_parse = text_to_parse[start_idx:end_idx].strip()
            elif '```' in text_to_parse:
                # Extract content between ``` and ```
                start_idx = text_to_parse.find('```') + 3
                end_idx = text_to_parse.find('```', start_idx)
                text_to_parse = text_to_parse[start_idx:end_idx].strip()

            json_response = json.loads(text_to_parse)

            # Process each dimension
            for dim_name, dim_config in classification_dimensions.items():
                if dim_name in json_response:
                    dim_result = json_response[dim_name]

                    if dim_config.type == 'graded':
                        # Validate and optionally normalize scores
                        scores = {}
                        for category in dim_config.categories:
                            score = dim_result.get(category, 0.0)
                            # Handle various score types (number, list, string)
                            if score is None:
                                scores[category] = 0.0
                            elif isinstance(score, list):
                                # If it's a list, take the first element or 0.0 if empty
                                scores[category] = float(score[0]) if score else 0.0
                            else:
                                scores[category] = float(score)

                        # Normalize if configured
                        if dim_config.normalize:
                            scores = normalize_scores(scores)

                        results[dim_name] = scores
                    else:  # label type
                        # For label type in JSON, extract the value
                        if isinstance(dim_result, dict):
                            # If it's a dict, get the first non-zero category
                            label = max(dim_result.items(), key=lambda x: x[1])[0]
                        else:
                            label = str(dim_result)
                        results[dim_name] = get_dynamic_label(label, dim_config.categories, dim_config.categories[0])
                else:
                    # Dimension not in response, use defaults
                    logger.warning("Dimension not in response, using default")
                    if dim_config.type == 'graded':
                        # Default label: 1 at first position, 0 for others
                        results[dim_name] = {cat: 1.0 if i == 0 else 0.0 for i, cat in enumerate(dim_config.categories)}
                    else:
                        results[dim_name] = dim_config.categories[0]

        except (json.JSONDecodeError, KeyError, ValueError) as e:
            logger.warning(f"Failed to parse JSON response: {e}. Using text matching fallback.")
            # Fallback to text matching for all dimensions
            for dim_name, dim_config in classification_dimensions.items():
                if dim_config.type == 'label':
                    results[dim_name] = get_dynamic_label(result_text, dim_config.categories, dim_config.categories[0])
                else:
                    # For graded, return default label: 1 at first position, 0 for others
                    results[dim_name] = {cat: 1.0 if i == 0 else 0.0 for i, cat in enumerate(dim_config.categories)}
    else:
        # All label types, use simple text matching
        for dim_name, dim_config in classification_dimensions.items():
            results[dim_name] = get_dynamic_label(result_text, dim_config.categories, dim_config.categories[0])

    return results

async def call_deepseek_api(client, semaphore, system_prompt, user_text, examples_text, row_id):
    """
    Sends a single, async API request with error handling and retries.
    Returns parsed classification results based on CLASSIFICATION_DIMENSIONS config.
    """
    json_payload = {
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": "## 4. PROJECT TO CLASSIFY" + "\n" + user_text + "\n" + examples_text}
        ],
        "max_tokens": 1000,  # Increased for JSON responses
        "temperature": 0.1,
    }
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    max_retries = 5
    base_delay = 1.0
    timeout_config = httpx.Timeout(30.0, read=60.0)

    async with semaphore:
        for attempt in range(max_retries):
            try:
                if user_text is None or not str(user_text).strip():
                    # Return default values for empty text
                    default_result = {}
                    for dim_name, dim_config in CLASSIFICATION_DIMENSIONS.items():
                        if dim_config.type == 'label':
                            default_result[dim_name] = dim_config.categories[0]
                        else:  # graded
                            default_result[dim_name] = {cat: 1.0 if i == 0 else 0.0 for i, cat in enumerate(dim_config.categories)}
                    return default_result

                response = await client.post(API_URL, json=json_payload, headers=headers, timeout=timeout_config)

                if response.status_code == 429 or response.status_code >= 500:
                    logger.warning(f"HTTP {response.status_code} for {row_id}. Retrying... (Attempt {attempt + 1})")
                    delay = (base_delay * 2 ** attempt) + (os.getpid() % 1000 / 1000.0)
                    await asyncio.sleep(delay)
                    continue

                response.raise_for_status()

                try:
                    result_text = response.json()['choices'][0]['message']['content']
                except Exception as e:
                    logger.error(
                        f"API PARSING ERROR for {row_id} (Attempt {attempt + 1})\n"
                        f"Error Type: {type(e).__name__}\n"
                        f"Error Details: {e}\n"
                        f"Raw Response Text (first 500 chars): {response.text[:500]}"
                    )
                    return {"ERROR": "ERROR_PARSING"}

                # Parse the classification response
                return parse_classification_response(result_text, CLASSIFICATION_DIMENSIONS)

            except httpx.HTTPStatusError as e:
                logger.error(f"HTTPStatusError for {row_id} (Attempt {attempt + 1}): {e}")
                delay = (base_delay * 2 ** attempt) + (os.getpid() % 1000 / 1000.0)
                await asyncio.sleep(delay)
                if attempt == max_retries - 1:
                    return {"ERROR": "ERROR_HTTP"}
                else:
                    continue
            except Exception as e:
                error_type = type(e).__name__
                logger.error(
                    f"GENERAL/NETWORK ERROR for {row_id} (Attempt {attempt + 1})\n"
                    f"Error Type: {error_type}\n"
                    f"Error Details: {e}"
                )

                if attempt == max_retries - 1:
                    return {"ERROR": "ERROR_GENERAL"}
                delay = (base_delay * 2 ** attempt) + (os.getpid() % 1000 / 1000.0)
                await asyncio.sleep(delay)

        return {"ERROR": "ERROR_RETRIES_FAILED"}


async def process_batch_async(batch_df, system_prompt, examples_text, id_column, project_text, max_requests_per_worker):
    """
    This function is run by a single worker process.
    It processes one batch using concurrent async API calls.
    Creates columns based on classification dimension types:
    - label type: single column {dimension_name}
    - graded type: multiple columns {dimension_name}_{category}
    """
    pid = os.getpid()
    logger.debug(f"[Worker {pid}] Processing batch of {len(batch_df)} rows... Time: {time.ctime()}")

    semaphore = asyncio.Semaphore(max_requests_per_worker)
    limits = httpx.Limits(max_connections=max_requests_per_worker, max_keepalive_connections=10)

    async with httpx.AsyncClient(limits=limits) as client:
        tasks = []
        for _, row in batch_df.iterrows():
            row_id = row[id_column]
            user_text_content = (row[project_text] or "")
            tasks.append(call_deepseek_api(client, semaphore, system_prompt, user_text_content, examples_text, row_id))

        results = await asyncio.gather(*tasks)

    # Process results into appropriate columns
    # results is a list of dicts, one per row
    # Each dict has format: {dimension_name: value_or_dict}

    for dim_name, dim_config in CLASSIFICATION_DIMENSIONS.items():
        if dim_config.type == 'label':
            # Create single column for this dimension
            batch_df[dim_name] = [result.get(dim_name, dim_config.categories[0]) for result in results]
        else:  # graded
            # Create one column per category
            for category in dim_config.categories:
                col_name = f"{dim_name}_{category}"
                batch_df[col_name] = [
                    result.get(dim_name, {}).get(category, 0.0) if isinstance(result.get(dim_name), dict) else 0.0
                    for result in results
                ]

    logger.info(f"[Worker {pid}] Finished batch of {len(batch_df)} rows.")
    return batch_df


def init_worker(classification_dimensions, input_file, output_dir, project_id_column, project_text,
                batch_size, total_concurrent_requests, num_workers, system_message_file, examples_text, base_name):
    """
    Initializer function for Pool workers to set global variables.
    This ensures each worker process has the correct configuration values
    that are set by main.py, preventing them from reverting to module-level defaults.
    """
    global CLASSIFICATION_DIMENSIONS, INPUT_FILE, OUTPUT_DIR, PROJECT_ID_COLUMN, PROJECT_TEXT
    global BATCH_SIZE, TOTAL_CONCURRENT_REQUESTS, NUM_WORKERS, SYSTEM_MESSAGE_FILE, EXAMPLES_FILE, BASE_NAME

    CLASSIFICATION_DIMENSIONS = classification_dimensions
    INPUT_FILE = input_file
    OUTPUT_DIR = output_dir
    PROJECT_ID_COLUMN = project_id_column
    PROJECT_TEXT = project_text
    BATCH_SIZE = batch_size
    TOTAL_CONCURRENT_REQUESTS = total_concurrent_requests
    NUM_WORKERS = num_workers
    SYSTEM_MESSAGE_FILE = system_message_file
    EXAMPLES_FILE = examples_text
    BASE_NAME = base_name


def process_batch_wrapper(args_tuple):
    """
    A simple wrapper to unpack arguments for the 'map' function.
    """
    batch_df, system_prompt, examples_text, id_column, project_text, max_requests_per_worker, worker_id = args_tuple

    # Loguru's logger is already global, no need to get it
    return asyncio.run(
        process_batch_async(batch_df, system_prompt, examples_text, id_column, project_text, max_requests_per_worker))


# --- Checkpointing & Batch Generation ---
def get_processed_ids(output_dir, id_column):
    """
    Scans the output directory to find all project IDs
    that have already been processed and saved.
    """
    processed_ids = set()
    if not os.path.exists(output_dir):
        return processed_ids

    logger.debug(f"Scanning {output_dir} for completed work...")
    try:
        all_batch_files = [
            os.path.join(output_dir, f)
            for f in os.listdir(output_dir) if f.endswith('.parquet')
        ]

        if not all_batch_files:
            logger.info("No completed batches found. Starting from scratch.")
            return processed_ids

        full_output_table = pq.read_table(all_batch_files, columns=[id_column])
        processed_ids = set(full_output_table[id_column].to_pylist())
        logger.info(f"Found {len(processed_ids)} already processed projects. They will be skipped.")

    except Exception as e:
        logger.warning(f"Could not read processed batches. May re-process data. Error: {e}")
        return set()

    return processed_ids


def prepare_batch_generator(input_file, system_prompt, examples_text, batch_size, id_column, project_text,
                            processed_ids, max_requests_per_worker):
    """
    Generator that reads the input file batch by batch
    and skips any rows that are already processed.
    """
    try:
        parquet_file = pq.ParquetFile(input_file)
    except FileNotFoundError:
        logger.error(f"Input file {input_file} not found.")
        exit(1)

    logger.info("Starting to read input file and filter processed rows...")

    total_rows_yielded = 0
    total_rows_skipped = 0

    columns_to_read = list(set([id_column, project_text]))

    for i, batch in enumerate(parquet_file.iter_batches(batch_size=batch_size, columns=columns_to_read)):
        batch_df = batch.to_pandas()

        to_process_df = batch_df[~batch_df[id_column].isin(processed_ids)]
        skipped_in_batch = len(batch_df) - len(to_process_df)
        total_rows_skipped += skipped_in_batch

        if not to_process_df.empty:
            total_rows_yielded += len(to_process_df)
            # Use batch number as worker_id
            yield to_process_df, system_prompt, examples_text, id_column, project_text, max_requests_per_worker, i

    logger.info(f"Finished reading input.")
    logger.info(f"Total rows skipped (already processed): {total_rows_skipped}")
    logger.info(f"Total *new* rows to process: {total_rows_yielded}")
    if total_rows_yielded == 0:
        logger.info("Looks like all processing is already complete!")


# --- Main Execution ---
def main():
    if not API_KEY:
        logger.error("API_KEY environment variable not set.")
        logger.error("Please add API_KEY to .env file in the project root.")
        return

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    processed_ids = get_processed_ids(OUTPUT_DIR, PROJECT_ID_COLUMN)

    logger.info("Loading system message...")
    system_prompt = load_system_message()
    examples_text = load_examples()

    logger.info(f"Starting classification with {NUM_WORKERS} workers...")
    start_time = time.time()

    max_requests_per_worker = TOTAL_CONCURRENT_REQUESTS // max(1, NUM_WORKERS)

    batch_generator = prepare_batch_generator(
        INPUT_FILE,
        system_prompt,
        examples_text,
        BATCH_SIZE,
        PROJECT_ID_COLUMN,
        PROJECT_TEXT,
        processed_ids,
        max_requests_per_worker
    )

    with Pool(
        processes=NUM_WORKERS,
        initializer=init_worker,
        initargs=(CLASSIFICATION_DIMENSIONS, INPUT_FILE, OUTPUT_DIR, PROJECT_ID_COLUMN, PROJECT_TEXT,
                  BATCH_SIZE, TOTAL_CONCURRENT_REQUESTS, NUM_WORKERS, SYSTEM_MESSAGE_FILE, EXAMPLES_FILE, BASE_NAME)
    ) as pool:
        for i, processed_batch_df in enumerate(pool.imap_unordered(process_batch_wrapper, batch_generator)):
            batch_filename = os.path.join(OUTPUT_DIR, f"batch_{uuid.uuid4().hex}.parquet")

            try:
                processed_batch_df.to_parquet(batch_filename, index=False)
                logger.debug(f"Batch {i} complete. Saved {len(processed_batch_df)} rows to {batch_filename}")
            except Exception as e:
                logger.critical(f"Failed to write batch {i} to disk! Error: {e}")

    end_time = time.time()
    logger.info(f"Total time taken: {end_time - start_time:.2f} seconds.")
    logger.info(f"All processed batches are in: {OUTPUT_DIR}")

    logger.info("Now starting the merge process...")

    try:
        merge.merge_batches()
        logger.info("Merge process finished successfully.")
    except Exception as e:
        logger.error(f"Merge process failed: {e}")


if __name__ == "__main__":
    main()
