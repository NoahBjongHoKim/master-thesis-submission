import os
import time
import json
import fcntl
import pyarrow.parquet as pq
import httpx
import asyncio
import uuid
from multiprocessing import Pool
from pathlib import Path

from loguru import logger

from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from sqlalchemy.testing.suite import TempTableElementsTest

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
PROMPT_REPETITION = False

API_KEY = os.getenv("API_KEY", "")
API_URL = os.getenv("API_URL", "")
LLM_NAME = "deepseek-chat" # Default LLM name

BATCH_SIZE = 10000
NUM_WORKERS = 6
TOTAL_CONCURRENT_REQUESTS = 100
PROMPT_DEBUG = False  # When True, cot and per-child reasoning are stored as columns

# --- RAG Configuration ---
RAG_ENABLED = False
VECTOR_STORE_PATH = ""
RETRIEVAL_TOP_K = 4
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"
vector_store = None
TEMPERATURE = 0.1


# --- RAG Functions ---
def load_vector_store():
    """Loads the FAISS vector store into the global variable."""
    global vector_store
    if RAG_ENABLED and VECTOR_STORE_PATH and Path(VECTOR_STORE_PATH).exists():
        logger.debug(f"Loading vector store from {VECTOR_STORE_PATH}...")
        try:
            embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL_NAME)
            vector_store = FAISS.load_local(VECTOR_STORE_PATH, embeddings, allow_dangerous_deserialization=True)
            logger.debug("Vector store loaded successfully.")
        except Exception as e:
            logger.error(f"Failed to load vector store: {e}")
            vector_store = None
    else:
        logger.debug("RAG is disabled or vector store path is not set.")


def get_retrieved_context(query: str) -> str:
    """Retrieves context from the vector store for a given query."""
    if not RAG_ENABLED or not vector_store or not query:
        return ""

    try:
        docs = vector_store.similarity_search(query, k=RETRIEVAL_TOP_K)
        context = "\n\n".join([doc.page_content for doc in docs])
        return context
    except Exception as e:
        logger.warning(f"Failed to retrieve context for query: {e}")
        return ""


# --- Climate Hit Logging ---
def log_climate_hit(row_id, primary_label, hits, user_text=""):
    """
    Write one log entry per project whenever any child dimension fires is_climate_linked=1.

    Entries are appended to a date-stamped file in LOGS_DIR.  The function
    acquires an exclusive file lock before writing so concurrent worker
    processes cannot interleave their output.

    Args:
        row_id:        Project identifier (PROJECT_ID_COLUMN value).
        primary_label: Primary sector label returned by the parent prompt.
        hits:          List of (category_name, reasoning) tuples for every
                       child that returned is_climate_linked=1.
        user_text:     The raw project description that was classified.
    """
    if not hits:
        return

    log_path = LOGS_DIR / f"climate_hits_{time.strftime('%Y-%m-%d')}.log"

    lines = [
        "=" * 80,
        f"PROJECT ID     : {row_id}",
        f"PRIMARY SECTOR : {primary_label}",
        f"TIMESTAMP      : {time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"DESCRIPTION    : {user_text}",
        f"CLIMATE LINK HITS ({len(hits)} categor{'y' if len(hits) == 1 else 'ies'}):",
    ]
    for category, reasoning in hits:
        lines.append(f"  [{category}]")
        lines.append(f"    Reasoning: {reasoning}")
    lines.append("=" * 80)
    lines.append("")

    entry = "\n".join(lines) + "\n"

    with open(log_path, "a", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            f.write(entry)
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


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


def validate_label(text, labels_to_check, default_value):
    """
    Extract a single label from text by case-insensitive substring match.

    Args:
        text: String to search for a label
        labels_to_check: List of valid labels
        default_value: Returned if no label is found

    Returns:
        The first matched label, or default_value.
    """
    upper_text = str(text).upper()
    for label in labels_to_check:
        if label.upper() in upper_text:
            return label
    return default_value


def extract_json(text):
    """Strip markdown code fences and parse JSON from API response text."""
    text = text.strip()
    if '```json' in text.lower():
        start = text.lower().find('```json') + 7
        end = text.rfind('```')
        text = text[start:end].strip()
    elif '```' in text:
        start = text.find('```') + 3
        end = text.rfind('```')
        text = text[start:end].strip()
    return json.loads(text)


def parse_label_response(result_text, classification_dimensions):
    """
    Parse a label-type classification response.

    Per-dimension behaviour:
      - output_field is set  → parse JSON, read that key, validate against categories.
      - output_field is None → legacy path: check if dim_name itself is a JSON key,
                               otherwise substring-scan the raw text.

    Falls back to the default category (categories[0]) on any parse failure.

    Args:
        result_text: Raw response text from the API
        classification_dimensions: Dict of label-type dimension configs

    Returns:
        Dictionary mapping dimension name -> matched label.
    """
    results = {}

    # Try to parse JSON once; used by both paths below.
    json_response = None
    try:
        json_response = extract_json(result_text)
    except (json.JSONDecodeError, KeyError, ValueError):
        pass

    for dim_name, dim_config in classification_dimensions.items():
        default = dim_config.categories[0]

        if dim_config.output_field:
            # --- explicit key extraction ---
            if json_response and dim_config.output_field in json_response:
                results[dim_name] = validate_label(
                    str(json_response[dim_config.output_field]), dim_config.categories, default
                )
            else:
                # JSON missing or key absent — fall back to scanning raw text
                results[dim_name] = validate_label(result_text, dim_config.categories, default)
        else:
            # --- legacy behaviour: key == dim_name, or full-text scan ---
            if json_response and dim_name in json_response:
                results[dim_name] = validate_label(
                    str(json_response[dim_name]), dim_config.categories, default
                )
            else:
                results[dim_name] = validate_label(result_text, dim_config.categories, default)

    return results


async def call_deepseek_api(client, semaphore, system_prompt, user_text, examples_text, retrieved_context, row_id):
    """
    Sends a single, async API request with error handling and retries.
    """
    user_content = ""
    if RAG_ENABLED and retrieved_context:
        user_content = (
            "## Detailed definitions of some possible indicators. They are NOT necessarily true and there might be others that fit better.\n"
            f"{retrieved_context}\n\n"
            "## PROJECT TO CLASSIFY\n"
            f"{user_text}\n{examples_text}"
        )
    else:
        user_content = (f"\n ## PROJECT TO CLASSIFY"
                        f"\n INPUT:"
                        f"\n{user_text}"
                        f"\n OUTPUT:")

    if PROMPT_REPETITION:
        json_payload = {
            "model": LLM_NAME, # Use the configurable LLM_NAME
            "messages": [
                {"role": "system", "content": system_prompt + examples_text},
                {"role": "user", "content": user_content},
                {"role": "system", "content": system_prompt + examples_text},
                {"role": "user", "content": user_content}
            ],
            "max_tokens": 1000,
            "temperature": 0.1,
        }
        headers = {
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        }
    else:
        json_payload = {
            "model": LLM_NAME,  # Use the configurable LLM_NAME
            "messages": [
                {"role": "system", "content": system_prompt + examples_text},
                {"role": "user", "content": user_content}
            ],
            "max_tokens": 1000,
            "temperature": TEMPERATURE,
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
                    return None  # caller decides the default

                response = await client.post(API_URL, json=json_payload, headers=headers, timeout=timeout_config)

                if response.status_code == 429 or response.status_code >= 500:
                    logger.warning(f"HTTP {response.status_code} for {row_id}. Retrying... (Attempt {attempt + 1})")
                    await asyncio.sleep((base_delay * 2 ** attempt) + (os.getpid() % 1000 / 1000.0))
                    continue

                response.raise_for_status()
                return response.json()['choices'][0]['message']['content']

            except Exception as e:
                logger.error(f"Error for {row_id} (Attempt {attempt + 1}): {e}")
                if attempt == max_retries - 1:
                    return {"ERROR": "ERROR_RETRIES_FAILED"}
                await asyncio.sleep((base_delay * 2 ** attempt) + (os.getpid() % 1000 / 1000.0))

        return {"ERROR": "ERROR_RETRIES_FAILED"}


async def run_prompt_chain(client, semaphore, dim_config, user_text, row_id):
    """
    Run a single prompt_chain for one row: call parent, then fan out children
    concurrently for every label that appears in the parent's output.

    Returns:
        Dict with:
            - store_primary_as  -> the primary label string
            - <child_key>       -> 0 or 1 for each child that was called
        Children whose key was NOT in the parent output default to 0.
    """
    # --- load parent prompt texts (small files, cached by OS) ---
    with open(dim_config.parent.prompt_file, 'r') as f:
        parent_prompt = f.read()
    with open(dim_config.parent.examples_file, 'r') as f:
        parent_examples = f.read()

    primary_key = dim_config.parent.output_fields['primary']
    secondary_key = dim_config.parent.output_fields['secondary']
    store_as = dim_config.parent.store_primary_as

    # --- 1. Call parent ---
    parent_raw = await call_deepseek_api(
        client, semaphore, parent_prompt, user_text, parent_examples,
        get_retrieved_context(user_text), row_id
    )

    # Handle empty text or total failure
    if parent_raw is None:
        result = {store_as: "other"}
        result.update({child_name: 0 for child_name in dim_config.children})
        return result
    if isinstance(parent_raw, dict) and "ERROR" in parent_raw:
        result = {store_as: "ERROR"}
        result.update({child_name: "ERROR" for child_name in dim_config.children})
        return result

    # --- 2. Parse parent JSON ---
    parent_cot = ""
    secondary_labels = []
    try:
        parent_json = extract_json(parent_raw)
        # if PROMPT_DEBUG:
            # print(f"[DEBUG {row_id}] Parent JSON: {parent_json}")
        primary_label = str(parent_json.get(primary_key, "other")).strip().lower()
        secondary_raw = parent_json.get(secondary_key, [])
        # Handle both list and single string responses
        if isinstance(secondary_raw, list):
            secondary_labels = [str(s).strip().lower() for s in secondary_raw if s]
        elif secondary_raw:
            secondary_labels = [str(secondary_raw).strip().lower()]
        if PROMPT_DEBUG:
            # print(f"[DEBUG {row_id}] Primary: {primary_label}, Secondaries: {secondary_labels}")
            cot_raw = parent_json.get("cot", [])
            parent_cot = " | ".join(cot_raw) if isinstance(cot_raw, list) else str(cot_raw)
    except (json.JSONDecodeError, KeyError, ValueError) as e:
        logger.warning(f"[{row_id}] Failed to parse parent response: {e}. Falling back to text match.")
        primary_label = validate_label(parent_raw, list(dim_config.children.keys()), "other")
        secondary_labels = []

    # Collect all labels the parent returned (primary + secondary), deduplicated
    active_labels = list(dict.fromkeys([primary_label] + secondary_labels))

    # --- 3. Fan out children concurrently — only for labels that have a child config ---
    async def call_child(child_name, child_config):
        with open(child_config.prompt_file, 'r') as f:
            child_prompt = f.read()
        raw = await call_deepseek_api(
            client, semaphore, child_prompt, user_text, "",
            get_retrieved_context(user_text), f"{row_id}:child:{child_name}"
        )
        if raw is None:
            return child_name, 0, ""
        if isinstance(raw, dict) and "ERROR" in raw:
            return child_name, "ERROR", ""
        try:
            child_json = extract_json(raw)
            #print(f"The child is: {child_json} \n")
            value = int(child_json.get(child_config.output_field, 0))
            reasoning = str(child_json.get("reasoning", "")).strip()
            return child_name, value, reasoning
        except (json.JSONDecodeError, KeyError, ValueError, TypeError) as e:
            logger.warning(f"[{row_id}:child:{child_name}] Failed to parse child response: {e}. Defaulting to 0.")
            return child_name, 0, ""



    child_tasks = [
        call_child(name, cfg)
        for name in active_labels
        if name in dim_config.children
        for cfg in [dim_config.children[name]]
    ]
    child_results = await asyncio.gather(*child_tasks)

    # --- 4. Log any climate-link hits (one entry per project) ---
    hits = [
        (child_name, reasoning)
        for child_name, value, reasoning in child_results
        if value == 1
    ]
    if hits:
        log_climate_hit(row_id, primary_label, hits, user_text)

    # --- 5. Assemble output ---
    result = {store_as: primary_label}
    # Default all children to 0; overwrite with actual results
    for child_name in dim_config.children:
        result[child_name] = 0
    for child_name, value, reasoning in child_results:
        result[child_name] = value

    # Store reasoning fields only in prompt_debug mode
    if PROMPT_DEBUG:
        result[f"{store_as}_cot"] = parent_cot
        secondaries_str = " | ".join(secondary_labels) if secondary_labels else ""
        result[f"{store_as}_secondaries"] = secondaries_str
        child_reasoning_map = {cn: r for cn, _, r in child_results}
        for child_name in dim_config.children:
            result[f"{child_name}_reasoning"] = child_reasoning_map.get(child_name, "")

    #print(f"The result is {result} \n")
    return result


async def process_batch_async(batch_df, system_prompt, examples_text, id_column, project_text,
                            max_requests_per_worker):
    """
    Processes one batch using concurrent async API calls.
    Dispatches to run_prompt_chain() for prompt_chain dimensions, or a direct
    label-classification call for plain label dimensions.
    """
    pid = os.getpid()
    logger.debug(f"[Worker {pid}] Processing batch of {len(batch_df)} rows...")

    semaphore = asyncio.Semaphore(max_requests_per_worker)
    limits = httpx.Limits(max_connections=max_requests_per_worker, max_keepalive_connections=10)

    # Separate dimensions by type so we know what to do per row
    label_dims = {k: v for k, v in CLASSIFICATION_DIMENSIONS.items() if v.type == 'label'}
    chain_dims = {k: v for k, v in CLASSIFICATION_DIMENSIONS.items() if v.type == 'prompt_chain'}

    async def process_row(client, row):
        row_id = row[id_column]
        user_text = row[project_text] or ""
        row_result = {}

        # --- plain label dimensions (single shared call) ---
        if label_dims:
            raw = await call_deepseek_api(
                client, semaphore, system_prompt, user_text, examples_text,
                get_retrieved_context(user_text), row_id
            )
            if raw is None:
                for dim_name, dim_config in label_dims.items():
                    row_result[dim_name] = dim_config.categories[0]
            elif isinstance(raw, dict) and "ERROR" in raw:
                for dim_name in label_dims:
                    row_result[dim_name] = "ERROR"
            else:
                row_result.update(parse_label_response(raw, label_dims))

        # --- prompt_chain dimensions (each chain is independent) ---
        for dim_name, dim_config in chain_dims.items():
            chain_result = await run_prompt_chain(client, semaphore, dim_config, user_text, row_id)
            row_result.update(chain_result)

        return row_result

    async with httpx.AsyncClient(limits=limits) as client:
        tasks = [process_row(client, row) for _, row in batch_df.iterrows()]
        results = await asyncio.gather(*tasks)

    # --- Write result columns back into the DataFrame ---
    for dim_name, dim_config in label_dims.items():
        batch_df[dim_name] = [r.get(dim_name, dim_config.categories[0]) for r in results]

    for dim_name, dim_config in chain_dims.items():
        store_as = dim_config.parent.store_primary_as
        batch_df[store_as] = [r.get(store_as, "other") for r in results]
        for child_name in dim_config.children:
            batch_df[child_name] = [r.get(child_name, 0) for r in results]
        if PROMPT_DEBUG:
            batch_df[f"{store_as}_cot"] = [r.get(f"{store_as}_cot", "") for r in results]
            batch_df[f"{store_as}_secondaries"] = [r.get(f"{store_as}_secondaries", "") for r in results]
            for child_name in dim_config.children:
                batch_df[f"{child_name}_reasoning"] = [r.get(f"{child_name}_reasoning", "") for r in results]

    logger.info(f"[Worker {pid}] Finished batch of {len(batch_df)} rows.")
    return batch_df


def init_worker(classification_dimensions, input_file, output_dir, project_id_column, project_text,
                batch_size, total_concurrent_requests, num_workers, system_message_file, examples_file, base_name,
                rag_enabled, vector_store_path, retrieval_top_k, embedding_model_name, llm_name, temperature,
                prompt_debug):
    """
    Initializer function for Pool workers.
    """
    global CLASSIFICATION_DIMENSIONS, INPUT_FILE, OUTPUT_DIR, PROJECT_ID_COLUMN, PROJECT_TEXT
    global BATCH_SIZE, TOTAL_CONCURRENT_REQUESTS, NUM_WORKERS, SYSTEM_MESSAGE_FILE, EXAMPLES_FILE, BASE_NAME
    global RAG_ENABLED, VECTOR_STORE_PATH, RETRIEVAL_TOP_K, EMBEDDING_MODEL_NAME, LLM_NAME, TEMPERATURE
    global PROMPT_DEBUG

    CLASSIFICATION_DIMENSIONS = classification_dimensions
    INPUT_FILE = input_file
    OUTPUT_DIR = output_dir
    PROJECT_ID_COLUMN = project_id_column
    PROJECT_TEXT = project_text
    BATCH_SIZE = batch_size
    TOTAL_CONCURRENT_REQUESTS = total_concurrent_requests
    NUM_WORKERS = num_workers
    SYSTEM_MESSAGE_FILE = system_message_file
    EXAMPLES_FILE = examples_file
    BASE_NAME = base_name
    RAG_ENABLED = rag_enabled
    VECTOR_STORE_PATH = vector_store_path
    RETRIEVAL_TOP_K = retrieval_top_k
    EMBEDDING_MODEL_NAME = embedding_model_name
    LLM_NAME = llm_name
    TEMPERATURE = temperature
    PROMPT_DEBUG = prompt_debug

    load_vector_store()


def process_batch_wrapper(args_tuple):
    """
    Wrapper to unpack arguments for the 'map' function.
    """
    batch_df, system_prompt, examples_text, id_column, project_text, max_requests_per_worker, worker_id = args_tuple
    return asyncio.run(
        process_batch_async(batch_df, system_prompt, examples_text, id_column, project_text, max_requests_per_worker))


# --- Checkpointing & Batch Generation ---
def get_processed_ids(output_dir, id_column):
    """
    Scans the output directory for already processed project IDs.
    """
    processed_ids = set()
    if not os.path.exists(output_dir):
        return processed_ids

    logger.debug(f"Scanning {output_dir} for completed work...")
    try:
        all_batch_files = [os.path.join(output_dir, f) for f in os.listdir(output_dir) if f.endswith('.parquet')]
        if not all_batch_files:
            logger.info("No completed batches found.")
            return processed_ids

        full_output_table = pq.read_table(all_batch_files, columns=[id_column])
        processed_ids = set(full_output_table[id_column].to_pylist())
        logger.info(f"Found {len(processed_ids)} already processed projects. They will be skipped.")
    except Exception as e:
        logger.warning(f"Could not read processed batches: {e}")
    return processed_ids


def prepare_batch_generator(input_file, system_prompt, examples_text, batch_size, id_column, project_text,
                            processed_ids, max_requests_per_worker):
    """
    Generator that yields batches of data to be processed.
    """
    try:
        parquet_file = pq.ParquetFile(input_file)
    except FileNotFoundError:
        logger.error(f"Input file {input_file} not found.")
        return

    logger.info("Starting to read input file and filter processed rows...")
    total_rows_yielded = 0
    columns_to_read = list(set([id_column, project_text]))

    for i, batch in enumerate(parquet_file.iter_batches(batch_size=batch_size, columns=columns_to_read)):
        batch_df = batch.to_pandas()
        to_process_df = batch_df[~batch_df[id_column].isin(processed_ids)]
        if not to_process_df.empty:
            total_rows_yielded += len(to_process_df)
            yield to_process_df, system_prompt, examples_text, id_column, project_text, max_requests_per_worker, i

    logger.info(f"Total *new* rows to process: {total_rows_yielded}")
    if total_rows_yielded == 0:
        logger.info("All processing is already complete!")


# --- Main Execution ---
def main():
    if not API_KEY:
        logger.error("API_KEY environment variable not set.")
        return

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    processed_ids = get_processed_ids(OUTPUT_DIR, PROJECT_ID_COLUMN)
    system_prompt = load_system_message()
    examples_text = load_examples()

    logger.info(f"Starting classification with {NUM_WORKERS} workers...")
    start_time = time.time()

    max_requests_per_worker = TOTAL_CONCURRENT_REQUESTS // max(1, NUM_WORKERS)
    batch_generator = prepare_batch_generator(
        INPUT_FILE, system_prompt, examples_text, BATCH_SIZE, PROJECT_ID_COLUMN,
        PROJECT_TEXT, processed_ids, max_requests_per_worker
    )

    with Pool(
            processes=NUM_WORKERS,
            initializer=init_worker,
            initargs=(CLASSIFICATION_DIMENSIONS, INPUT_FILE, OUTPUT_DIR, PROJECT_ID_COLUMN, PROJECT_TEXT,
                      BATCH_SIZE, TOTAL_CONCURRENT_REQUESTS, NUM_WORKERS, SYSTEM_MESSAGE_FILE, EXAMPLES_FILE, BASE_NAME,
                      RAG_ENABLED, VECTOR_STORE_PATH, RETRIEVAL_TOP_K, EMBEDDING_MODEL_NAME, LLM_NAME, TEMPERATURE,
                      PROMPT_DEBUG)
    ) as pool:
        for i, processed_batch_df in enumerate(pool.imap_unordered(process_batch_wrapper, batch_generator)):
            batch_filename = os.path.join(OUTPUT_DIR, f"batch_{uuid.uuid4().hex}.parquet")
            try:
                processed_batch_df.to_parquet(batch_filename, index=False)
                logger.debug(f"Batch {i} complete, saved to {batch_filename}")
            except Exception as e:
                logger.critical(f"Failed to write batch {i} to disk! Error: {e}")

    logger.info(f"Total time taken: {time.time() - start_time:.2f} seconds.")
    logger.info(f"All processed batches are in: {OUTPUT_DIR}")

    logger.info("Now starting the merge process...")
    try:
        merge.merge_batches()
        logger.info("Merge process finished successfully.")
    except Exception as e:
        logger.error(f"Merge process failed: {e}")


if __name__ == "__main__":
    main()
