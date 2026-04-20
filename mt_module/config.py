from pathlib import Path

from dotenv import load_dotenv
from loguru import logger

# Load environment variables from .env file if it exists
load_dotenv()

# Paths
PROJ_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = PROJ_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
INTERIM_DATA_DIR = DATA_DIR / "interim"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
EXTERNAL_DATA_DIR = DATA_DIR / "external"

MODELS_DIR = PROJ_ROOT / "models"

# ── External data ──────────────────────────────────────────────────────────────

NDGAIN_ROOT = EXTERNAL_DATA_DIR / "nd_gain_countryindex_2025"

# Standard adaptation sector columns used across all analysis scripts
SECTORS: list[str] = [
    "health", "water", "food", "infrastructure",
    "human_habitat", "ecosystem", "other", "general",
]

REPORTS_DIR = PROJ_ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"

LOGS_DIR = PROJ_ROOT / "logs"
LOGS_DIR.mkdir(exist_ok=True)

# Configure loguru with both file and console output
logger.remove(0)  # Remove default handler

# Console handler - with tqdm support if available
try:
    from tqdm import tqdm
    logger.add(lambda msg: tqdm.write(msg, end=""), colorize=True, level="INFO")
except ModuleNotFoundError:
    logger.add(lambda msg: print(msg, end=""), colorize=True, level="INFO")

# File handler - logs everything to a file with rotation
logger.add(
    LOGS_DIR / "mt_module_{time:YYYY-MM-DD}.log",
    rotation="00:00",  # New file at midnight
    retention="30 days",  # Keep logs for 30 days
    level="DEBUG",  # Log everything to file
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
    backtrace=True,
    diagnose=True,
)
