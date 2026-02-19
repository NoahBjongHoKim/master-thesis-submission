"""
Shared configuration for the validation workflow.

Edit the paths and parameters in this file before running any validation script.
"""

# ── Input ────────────────────────────────────────────────────────────────────
CLASSIFIED_FILE = (
    "/Users/noahkim/Library/Mobile Documents/com~apple~CloudDocs/Documents/Studium/"
    "Master_Thesis/mt-repository/data/interim/pipeline_data/"
    "CRS-adaptation-testset_pipeline_data/CRS-adaptation-testset_classified_FINAL.csv"
)

# ── Pilot annotation files (used to estimate Neyman weights) ─────────────────
# Blind annotation CSV — provides human labels (ann_* columns).
PILOT_ANNOTATION_FILE = (
    "/Users/noahkim/Library/Mobile Documents/com~apple~CloudDocs/Documents/Studium/"
    "Master_Thesis/mt-repository/data/interim/validation/even_stratified_annotation.csv"
)
# LLM-predictions sidecar — provides primary_sector and any_climate_linked per hash.
PILOT_LLM_PREDS_FILE = (
    "/Users/noahkim/Library/Mobile Documents/com~apple~CloudDocs/Documents/Studium/"
    "Master_Thesis/mt-repository/data/interim/validation/even_stratified_annotation_llm_preds.csv"
)

# ── Outputs ──────────────────────────────────────────────────────────────────
STRATIFIED_ANNOTATION_FILE = (
    "data/interim/validation/validation_stratified_annotation.csv"
)
# Sibling file — written by sample.py, read by prepare_eval.py
LLM_PREDS_FILE = (
    "data/interim/validation/validation_stratified_annotation_llm_preds.csv"
)
EVAL_READY_FILE = "data/interim/validation/validation_eval_ready.csv"

# Optional second-annotator file (used by iaa.py when RUN_IAA=True)
ANNOTATOR2_FILE = (
    "data/interim/validation/validation_stratified_annotation_annotator2.csv"
)

# ── Column names (must match config_catclass_1.yaml) ─────────────────────────
TEXT_COL = "text"
TEXT_HASH_COL = "text_hash"
PRIMARY_SECTOR_COL = "primary_sector"
CHILD_COLS = ["food", "water", "health", "ecosystem", "human_habitat", "infrastructure", "other"]
SECTOR_VALUES = ["food", "water", "health", "ecosystem", "human_habitat", "infrastructure", "other"]

# ── Sampling — defaults (all overridable via CLI flags in sample.py) ──────────
N_MIN_PER_STRATUM = 15      # minimum guaranteed draw per stratum (ñ/H in the formula)
N_TOTAL = 350              # total sample budget n
USE_NEYMAN = True          # True → balanced Neyman allocation; False → equal per-stratum
APPEND_EXISTING = True     # True → append to existing annotation file; False → start fresh
RANDOM_SEED = 42

# ── Annotation column prefix ──────────────────────────────────────────────────
ANN_PREFIX = "ann_"

# ── IAA ───────────────────────────────────────────────────────────────────────
# Set to True and provide ANNOTATOR2_FILE to compute inter-annotator agreement.
RUN_IAA = False
