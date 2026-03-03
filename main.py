import sys
from pathlib import Path
import typer
from loguru import logger

# Add the module to the Python path
sys.path.append(str(Path(__file__).parent))

from mt_module.pipeline.pipeline_coordinator import run_pipeline
from mt_module.rag import build_vector_store as rag_builder
from mt_module.pipeline.config_schema import load_config

app = typer.Typer()

# Default config path for debugging
DEFAULT_CONFIG = Path("/Users/noahkim/Library/Mobile Documents/com~apple~CloudDocs/Documents/Studium/Master_Thesis/mt-repository/config_data/config_catclass_eval.yaml")

def run_main_pipeline(config_file: Path = DEFAULT_CONFIG):
    """
    Runs the full data processing and classification pipeline.
    """
    try:
        config = load_config(config_file)
    except Exception as e:
        logger.error(f"Error loading configuration: {e}")
        sys.exit(1)
    run_pipeline(config)

@app.command()
def main(
        config_file: Path = typer.Argument(
            DEFAULT_CONFIG,
            help="Path to the YAML configuration file."
        )
):
    """
    Runs the full data processing and classification pipeline.
    """
    run_main_pipeline(config_file)


@app.command()
def build_rag_index(
    config_file: Path = typer.Argument(
        ...,
        help="Path to the YAML configuration file."
    )
):
    """
    Builds the RAG vector store from PDF documents specified in the config.
    """
    logger.info("--- Building RAG Index ---")
    try:
        config = load_config(config_file)
    except Exception as e:
        logger.error(f"Error loading configuration: {e}")
        sys.exit(1)

    if not config.rag_enabled:
        logger.warning("RAG is not enabled in the configuration. Skipping index build.")
        return

    rag_builder.build_vector_store(
        pdf_dir=config.pdf_documents_path,
        vector_store_path=config.vector_store_path,
        chunk_size=1000,
        chunk_overlap=200,
        embedding_model_name=config.embedding_model_name
    )
    logger.info("--- RAG Index Building Complete ---")


if __name__ == "__main__":
    if len(sys.argv) == 1:  # No arguments = direct debug mode
        run_main_pipeline()
    else:  # Arguments provided = use CLI
        app()

