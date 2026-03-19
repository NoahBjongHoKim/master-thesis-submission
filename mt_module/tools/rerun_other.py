"""
Utility to rerun classification for entries where 'other' was flagged as 1.
This tool scans processed files for entries where the 'other' sector was identified
as climate-linked, then reruns them through the pipeline with verification text.
"""

import pandas as pd
from pathlib import Path
from loguru import logger
import argparse
from typing import Union
import uuid
import tempfile
import shutil

from mt_module.config import INTERIM_DATA_DIR
from mt_module.pipeline.pipeline_coordinator import run_single_file_pipeline
from mt_module.pipeline.config_schema import PipelineConfig


VERIFICATION_PREFIX = (
    "You identified this as climate linked-before. "
    "Look at it again to verify it's really about climate resilience "
    "and not just motivated by a conflict/security/economic concerns:\n\n"
)


def rerun_other_flagged(
    input_path: Union[str, Path],
    config_path: Union[str, Path],
    text_column: str = "text",
    output_dir: Union[str, Path] = None
) -> Path:
    """
    Rerun classification for entries where 'other' sector was flagged as 1.

    This function:
    1. Reads the input file(s) and filters for entries where 'other' == 1
    2. Prepends verification text to each entry's text column
    3. Creates a temporary dataset with these entries
    4. Runs them through the pipeline using the provided config
    5. Stores results in the output directory

    Args:
        input_path: Path to a single parquet/csv file or directory containing multiple files
        config_path: Path to the pipeline configuration YAML file
        text_column: Name of the column containing the text to classify (default: "text")
        output_dir: Directory to store rerun results. Defaults to interim/rerun_other

    Returns:
        Path to the directory containing rerun results

    Example:
        >>> rerun_other_flagged(
        ...     input_path="data/processed/CRS_2020_rehydrated.parquet",
        ...     config_path="config_data/config_catclass_1.yaml"
        ... )
        Path('data/interim/rerun_other/CRS_2020_rerun')
    """
    input_path = Path(input_path)

    # Set default output directory if not provided
    if output_dir is None:
        output_dir = INTERIM_DATA_DIR / "rerun_other"
    else:
        output_dir = Path(output_dir)

    output_dir.mkdir(parents=True, exist_ok=True)

    # Collect all files to process
    if input_path.is_file():
        files_to_process = [input_path]
        logger.info(f"Processing single file: {input_path.name}")
    elif input_path.is_dir():
        # Look for parquet and csv files
        parquet_files = list(input_path.glob("*.parquet"))
        csv_files = list(input_path.glob("*.csv"))
        files_to_process = sorted(parquet_files + csv_files)
        logger.info(f"Processing directory with {len(files_to_process)} files")
    else:
        raise ValueError(f"Input path does not exist: {input_path}")

    if not files_to_process:
        raise ValueError(f"No parquet or csv files found in: {input_path}")

    # Load configuration
    from mt_module.pipeline.config_schema import load_config
    base_config = load_config(config_path)
    logger.info(f"Loaded configuration from {config_path}")

    # Process each file
    all_results = []

    for file_path in files_to_process:
        logger.info(f"\n{'='*80}")
        logger.info(f"Processing file: {file_path.name}")
        logger.info(f"{'='*80}\n")

        # Read the file
        if file_path.suffix == '.parquet':
            df = pd.read_parquet(file_path)
        else:
            df = pd.read_csv(file_path)

        logger.info(f"Loaded {len(df):,} total rows from {file_path.name}")

        # Filter for entries where 'other' == 1
        if 'other' not in df.columns:
            logger.warning(f"Column 'other' not found in {file_path.name}. Skipping.")
            logger.warning(f"Available columns: {df.columns.tolist()}")
            continue

        other_flagged = df[df['other'] == 1].copy()

        if len(other_flagged) == 0:
            logger.info(f"No entries with 'other' == 1 found in {file_path.name}. Skipping.")
            continue

        logger.info(f"Found {len(other_flagged):,} entries with 'other' == 1 ({len(other_flagged)/len(df)*100:.1f}%)")

        # Prepend verification text to the text column
        if text_column not in other_flagged.columns:
            logger.error(f"Text column '{text_column}' not found in {file_path.name}")
            logger.error(f"Available columns: {other_flagged.columns.tolist()}")
            continue

        logger.info(f"Prepending verification text to '{text_column}' column")
        other_flagged[text_column] = VERIFICATION_PREFIX + other_flagged[text_column].astype(str)

        # Create a temporary file for this subset
        temp_file = tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.parquet',
            delete=False,
            dir=output_dir
        )
        temp_file_path = Path(temp_file.name)
        temp_file.close()

        logger.info(f"Saving filtered entries to temporary file: {temp_file_path.name}")
        other_flagged.to_parquet(temp_file_path, index=False)

        # Create a modified config for this rerun
        rerun_config = base_config.model_copy(deep=True)
        rerun_config.input_file = str(temp_file_path)
        rerun_config.output_base_dir = str(output_dir)
        rerun_config.time_series = False

        # Disable cleanup so we can see intermediate files if needed
        rerun_config.cleanup_intermediate_files = False

        try:
            logger.info("Starting pipeline rerun...")
            result_file = run_single_file_pipeline(rerun_config, return_output_path=True)

            if result_file and Path(result_file).exists():
                # Create a meaningful name for the output
                base_name = file_path.stem.replace('_rehydrated', '')
                final_name = f"{base_name}_rerun_other.parquet"
                final_path = output_dir / final_name

                # Move result to final location
                shutil.move(result_file, final_path)
                logger.success(f"Rerun complete! Results saved to: {final_path}")
                all_results.append(final_path)

                # Clean up the temporary input file
                temp_file_path.unlink()

                # Clean up the pipeline data directory that was created
                pipeline_data_dir = output_dir / f"{temp_file_path.stem}_pipeline_data"
                if pipeline_data_dir.exists():
                    shutil.rmtree(pipeline_data_dir)
                    logger.debug(f"Cleaned up temporary pipeline directory: {pipeline_data_dir}")
            else:
                logger.error(f"Pipeline did not produce output file for {file_path.name}")

        except Exception as e:
            logger.error(f"Failed to rerun classification for {file_path.name}: {e}")
            # Clean up temp file on error
            if temp_file_path.exists():
                temp_file_path.unlink()
            continue

    # Summary
    logger.info(f"\n{'='*80}")
    logger.info("RERUN SUMMARY")
    logger.info(f"{'='*80}")
    logger.info(f"Files processed: {len(files_to_process)}")
    logger.info(f"Successful reruns: {len(all_results)}")
    logger.info(f"Results stored in: {output_dir}")

    if all_results:
        logger.info("\nOutput files:")
        for result_path in all_results:
            logger.info(f"  - {result_path.name}")

    logger.success("Rerun complete!")
    return output_dir


def main():
    """Command-line interface for rerunning 'other' flagged entries."""
    parser = argparse.ArgumentParser(
        description="Rerun classification for entries where 'other' was flagged as 1"
    )
    parser.add_argument(
        "input_path",
        help="Path to a single file or directory containing processed parquet/csv files"
    )
    parser.add_argument(
        "config_path",
        help="Path to the pipeline configuration YAML file"
    )
    parser.add_argument(
        "--text-column",
        default="text",
        help="Name of the column containing text to classify (default: text)"
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Directory to store rerun results (default: data/interim/rerun_other)"
    )

    args = parser.parse_args()

    rerun_other_flagged(
        input_path=args.input_path,
        config_path=args.config_path,
        text_column=args.text_column,
        output_dir=args.output_dir
    )


if __name__ == "__main__":
    main()
