# Incorporating Recipient Country Vulnerability in the Reporting of Adaptation Finance

Repository for the Master's thesis submitted to the Albert Einstein School of Public Policy, ETH Zurich (April 2026).

The project builds a two-step LLM classifier that identifies climate adaptation–relevant ODA projects across eight ND-GAIN sectors and weights them by recipient country vulnerability scores to produce a more complete picture of international adaptation finance than the self-reported OECD Rio marker system.

---

## Repository Architecture

```
mt-repository-submission/
│
├── main.py                        # CLI entrypoint — runs the classification pipeline
├── requirements.txt               # Python dependencies
├── environment.yaml               # Conda environment (Python 3.12, mt-env)
│
├── config_data/                   # Pipeline configuration
│   ├── config_catclass_main.yaml  # Production run config (mode: process)
│   ├── config_catclass_eval.yaml  # Evaluation / debug config (mode: prompt_debug)
│   ├── config_template.yaml       # Blank template to copy for new runs
│   └── prompts/                   # Sector-specific LLM prompts (markdown)
│       ├── prompt_ndgain_categories.md   # Parent prompt: sector selector
│       ├── prompt_food.md
│       ├── prompt_water.md
│       ├── prompt_health.md
│       ├── prompt_ecosystem.md
│       ├── prompt_infrastructure.md
│       ├── prompt_human_habitat.md
│       ├── prompt_general.md
│       └── prompt_other.md
│
├── config_analysis/               # Analysis configuration
│   ├── data_paths.yaml            # Named dataset paths for DataLoader
│   ├── recipient_country_mapping.yaml  # Region groupings
│   └── style_config.yaml          # Matplotlib styling defaults
│
├── data/
│   ├── raw/                       # Original OECD CRS exports (unmodified)
│   ├── external/
│   │   └── nd_gain_countryindex_2025/   # ND-GAIN vulnerability & readiness data
│   ├── interim/                   # Intermediate pipeline outputs (batches, hashes)
│   └── processed/                 # Final analysis-ready files
│       ├── CRS-2023-raw.parquet   # Filtered 2023 CRS extract (pre-classification)
│       └── CRS_2023_main.parquet  # Fully classified & enriched dataset
│
├── mt_module/                     # Main Python package
│   ├── config.py                  # Project-wide paths and sector list constants
│   ├── pipeline/                  # Classification pipeline modules
│   │   ├── pipeline_coordinator.py   # Orchestrates all pipeline steps
│   │   ├── classifier.py             # Async LLM API calls & prompt-chain logic
│   │   ├── deduplicate.py            # SHA256-based deduplication & cache lookup
│   │   ├── merge.py                  # Combines classified batch files
│   │   ├── rehydrate.py              # Joins classifications back to original data
│   │   ├── evaluation.py             # Validation metrics (F1, precision, recall)
│   │   ├── config_schema.py          # Pydantic config validation
│   │   └── pipeline_utils.py         # Shared utilities
│   ├── analysis/                  # Analysis utilities
│   │   ├── loader.py              # DataLoader: discovers & loads datasets by name
│   │   ├── aggregators.py         # Sectoral aggregation helpers
│   │   └── ndgain.py              # ND-GAIN CSV loading (vulnerability, readiness)
│   └── viz/                       # Visualisation modules
│       ├── maps.py                # Choropleth / geographic plots
│       ├── histograms.py          # Distribution plots
│       ├── timeseries_plots.py    # Temporal trends
│       ├── scatter.py             # Scatter / correlation plots
│       └── style.py               # Global plot styling
│
├── scripts/                       # Standalone analysis & utility scripts
│   ├── aggregate_data.py          # Adds vulnerability-weighted columns to processed file
│   ├── sample_analysis.py         # Draws filtered random samples for manual review
│   └── validation_sets.py         # Builds stratified/population validation sets
│   └── results/                   # One script per results section (see below)
│       ├── descriptives.py
│       ├── rio_comparison.py
│       ├── geographic_distribution.py
│       ├── geographic_distribution_interactive.py
│       ├── vulnerability_finance.py
│       ├── readiness_allocation.py
│       └── mismatch_tables.py
│
└── reports/
    ├── results.ipynb              # Jupyter notebook: full results walkthrough
    └── figures/                   # Output figures (auto-created by scripts)
```

---

## What Each Part Does

### Data Preparation

| Script / Module | Purpose |
|---|---|
| `scripts/aggregate_data.py` | Joins ND-GAIN sector vulnerability scores onto the classified CRS file; computes `any_climate_link`, `w_<sector>`, and `adaptation_share`. **Run this once after pipeline output is produced.** |
| `scripts/sample_analysis.py` | Draws random samples with optional filters (e.g. by donor, Rio marker) for manual inspection |
| `scripts/validation_sets.py` | Creates the stratified and population validation sets used for classifier evaluation |
| `mt_module/analysis/ndgain.py` | Loads ND-GAIN vulnerability, readiness, and population CSVs into long-form DataFrames |
| `mt_module/analysis/loader.py` | `DataLoader` class: discovers named datasets from `config_analysis/data_paths.yaml` and loads parquet/CSV files with optional year-range and column filters |

### Classification Pipeline

| Module | Purpose |
|---|---|
| `main.py` | CLI entrypoint — accepts a YAML config path and runs the full pipeline |
| `mt_module/pipeline/pipeline_coordinator.py` | Dispatcher: routes to single-file or time-series pipeline; calls deduplicate → classify → merge → rehydrate → evaluate → cleanup |
| `mt_module/pipeline/deduplicate.py` | Hashes each project text (SHA256 of concatenated text columns); skips texts already classified in a pre-classified cache |
| `mt_module/pipeline/classifier.py` | Async HTTP calls to DeepSeek API; runs the parent → children prompt chain; multiprocessing across batches |
| `mt_module/pipeline/merge.py` | Combines parquet batch outputs from all workers into a single classified file |
| `mt_module/pipeline/rehydrate.py` | Left-joins classification columns back onto the original CRS rows by text hash |
| `mt_module/pipeline/evaluation.py` | Computes per-sector precision, recall, F1 against a hand-labelled validation set |
| `mt_module/pipeline/config_schema.py` | Pydantic validation of all pipeline config fields |

### Results & Visualisation

Each script in `scripts/results/` is self-contained and saves figures to `reports/figures/<section>/`. All scripts are also orchestrated through `reports/results.ipynb`.

| Script | Produces |
|---|---|
| `descriptives.py` | Donor-type overview, sector frequency bar chart, `adaptation_share` distribution, sector co-occurrence heatmap |
| `rio_comparison.py` | Over/under-flagging comparison between classifier and Rio marker system per sector |
| `geographic_distribution.py` | Static choropleth maps of adaptation finance by recipient region |
| `geographic_distribution_interactive.py` | Interactive (Plotly) version of geographic distribution |
| `vulnerability_finance.py` | Finance volumes vs. ND-GAIN vulnerability scores by sector and donor type |
| `readiness_allocation.py` | Finance allocation vs. readiness index (governance, social, economic) |
| `mismatch_tables.py` | Tabular breakdowns of classifier–Rio disagreements |

---

## Data Files

### Input: `data/processed/CRS-2023-raw.parquet`

Filtered OECD CRS extract for 2023 (370,339 projects after excluding emergency assistance). Key columns used by the pipeline:

| Column | Description |
|---|---|
| `text` | Concatenated project text: Title + ShortDescription + LongDescription |
| `text_hash` | SHA256 hash of `text` (added during deduplication) |
| `DonorName` | Reporting donor country or agency |
| `RecipientName` | Recipient country or region |
| `RecipientISO` | ISO3 country code of recipient |
| `Year` | Reporting year (2023) |
| `USD_Commitment` | Committed amount in USD millions |
| `AdaptationMarker` | OECD Rio marker: 0 = not targeted, 1 = significant, 2 = principal, NaN = not screened |
| `PurposeCode` | OECD sector/purpose code (multilabelled since 2017) |
| `ChannelCode` | Delivery channel (bilateral, multilateral, multi-bi, etc.) |

### Output: `data/processed/CRS_2023_main.parquet`

All original columns from the raw file, plus the columns added by the pipeline and `scripts/aggregate_data.py`:

**Classification columns** (added by pipeline rehydration):

| Column | Type | Description |
|---|---|---|
| `food` | int (0/1) | Project is adaptation-relevant in the food security sector |
| `water` | int (0/1) | Project is adaptation-relevant in the water sector |
| `health` | int (0/1) | Project is adaptation-relevant in the health sector |
| `ecosystem` | int (0/1) | Project is adaptation-relevant in ecosystem services |
| `human_habitat` | int (0/1) | Project is adaptation-relevant in human habitat |
| `infrastructure` | int (0/1) | Project is adaptation-relevant in infrastructure |
| `general` | int (0/1) | Cross-sectoral adaptation relevance (e.g. climate funds, DRR) |
| `other` | int (0/1) | Climate-relevant but not attributable to a specific sector |

**Vulnerability-weighted columns** (added by `scripts/aggregate_data.py`):

| Column | Type | Description |
|---|---|---|
| `any_climate_link` | int (0/1) | 1 if at least one sector flag equals 1 |
| `w_food` | float | `food` × ND-GAIN food vulnerability score for recipient country |
| `w_water` | float | `water` × ND-GAIN water vulnerability score |
| `w_health` | float | `health` × ND-GAIN health vulnerability score |
| `w_ecosystem` | float | `ecosystem` × ND-GAIN ecosystem vulnerability score |
| `w_human_habitat` | float | `human_habitat` × ND-GAIN habitat vulnerability score |
| `w_infrastructure` | float | `infrastructure` × ND-GAIN infrastructure vulnerability score |
| `w_general` | float | `general` × overall ND-GAIN vulnerability score |
| `w_other` | float | `other` × overall ND-GAIN vulnerability score |
| `adaptation_share` | float [0–1] | Σ[T(s)·A(s)·V(s)] / N_touched — the primary outcome variable; weighted share of adaptation activity incorporating recipient vulnerability |

In `prompt_debug` mode, additional reasoning columns are preserved: `_cot`, `_labels`, and `<sector>_reasoning` for each sector.

---

## Setup

```bash
conda env create -f environment.yaml
conda activate mt-env
```

The pipeline requires a DeepSeek API key. Create a `.env` file in the project root:

```
DEEPSEEK_API_KEY=your_key_here
DEEPSEEK_API_URL=https://api.deepseek.com
```

---

## Running the Pipeline

### Basic usage

```bash
python main.py config_data/config_catclass_main.yaml
```

### Configuration

Copy the template and edit the relevant fields:

```bash
cp config_data/config_template.yaml config_data/my_run.yaml
```

Key fields to set in the YAML:

```yaml
mode: process          # 'process' | 'evaluate' | 'prompt_debug'
input_file: "data/processed/CRS-2023-raw.parquet"
output_base_dir: "data/interim/pipeline_data"

batch_size: 1000       # Projects per batch
num_workers: 7         # Parallel worker processes
max_requests: 56       # Max concurrent API requests (num_workers × 8)
temperature: 0.1

# Optional: skip re-classifying texts already processed in a previous run
pre_classified_dir: "data/interim/pipeline_data/CRS-2023-raw_pipeline_data/"

# Set to true to process multiple yearly files from a directory
time_series: false
```

**Pipeline modes:**
- `process` — full end-to-end classification of a dataset
- `evaluate` — classify a hand-labelled validation set and compute F1 metrics
- `prompt_debug` — evaluate mode that also saves per-project chain-of-thought reasoning for auditing disagreements

### After the pipeline: compute vulnerability weights

```bash
python scripts/aggregate_data.py
```

This overwrites `data/processed/CRS_2023_main.parquet` in place with the `any_climate_link`, `w_<sector>`, and `adaptation_share` columns.

---

## Running the Analysis

### Jupyter notebook (recommended)

Open `reports/results.ipynb` to step through the full results section interactively. The notebook imports from `mt_module` and calls the result scripts, producing all figures in `reports/figures/`.

```bash
jupyter notebook reports/results.ipynb
```

### Individual result scripts

Each script can be run standalone from the project root:

```bash
python scripts/results/descriptives.py
python scripts/results/rio_comparison.py
python scripts/results/geographic_distribution.py
python scripts/results/vulnerability_finance.py
python scripts/results/readiness_allocation.py
python scripts/results/mismatch_tables.py
```

Figures are saved to `reports/figures/<section>/` at 300 DPI. Styling can be adjusted globally via `config_analysis/style_config.yaml`.
