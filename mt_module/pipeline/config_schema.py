"""
Configuration schema for the Classification Pipeline using Pydantic.
Provides type checking and validation for configuration files.
"""

from typing import List, Dict, Any, Optional, Literal, Union
from pydantic import BaseModel, Field, field_validator, model_validator
from pathlib import Path
import yaml
from mt_module.config import PROJ_ROOT, DATA_DIR


class ClassificationDimension(BaseModel):
    """Configuration for a single classification dimension."""

    type: Literal['label', 'graded'] = Field(
        ...,
        description="Classification type: 'label' for single label output, 'graded' for scored categories"
    )

    categories: List[str] = Field(
        ...,
        min_length=1,
        description="List of category labels for this dimension"
    )

    normalize: bool = Field(
        default=True,
        description="For graded type: whether to normalize scores to sum to 1.0. Ignored for label type."
    )

    @model_validator(mode='after')
    def validate_normalize_for_label(self):
        """Warn if normalize is set for label type (it will be ignored)."""
        if self.type == 'label' and not self.normalize:
            print(f"Warning: 'normalize' field is ignored for classification type 'label'")
        return self

    class Config:
        extra = 'forbid'


class PipelineConfig(BaseModel):
    """Main configuration schema for the classification pipeline."""

    # Pipeline mode
    mode: Literal['process', 'evaluate'] = Field(
        ...,
        description="Pipeline mode: 'process' for large datasets, 'evaluate' for test sets with evaluation"
    )

    # Input/Output Settings
    input_file: str = Field(
        ...,
        description="Path to the input file (.csv or .parquet)"
    )

    prompt_file: str = Field(
        default=str(PROJ_ROOT / "config_data/prompts/prompt_prefiltering.md"),
        description="Path to the system prompt file"
    )

    examples_file: str = Field(
        default=str(PROJ_ROOT / "config_data/prompts/examples.md"),
        description="Path to the examples file"
    )

    include_recipient: bool = Field(
        default=False,
        description="Whether to include recipient information"
    )

    output_base_dir: str = Field(
        default=str(DATA_DIR / "interim"),
        description="Base directory for pipeline output files"
    )

    # Processing Settings
    batch_size: int = Field(
        default=10000,
        gt=0,
        description="Number of rows per batch for the classifier"
    )

    max_requests: int = Field(
        default=70,
        gt=0,
        description="Maximum total concurrent requests"
    )

    num_workers: int = Field(
        default=7,
        gt=0,
        description="Number of worker threads"
    )

    # Text Processing Settings
    text_hash_id: str = Field(
        default="text_hash",
        description="Column name for text hash identifier"
    )

    text_column: str = Field(
        default="text",
        description="Column name containing text to classify"
    )

    # Classification Settings
    classification_dimensions: Dict[str, ClassificationDimension] = Field(
        ...,
        description="Dictionary of classification dimensions. Each key is a dimension name, value is a ClassificationDimension config."
    )

    filter_dict: Dict[str, Any] = Field(
        default_factory=dict,
        description="Dictionary for filtering data. Example: {'SectorCode': [720.0, 730.0]}"
    )

    classify_cols: List[str] = Field(
        default_factory=list,
        description="Columns to include in classification"
    )

    # Cleanup Settings
    cleanup_intermediate_files: bool = Field(
        default=True,
        description="Whether to delete intermediate files after pipeline completion"
    )

    @field_validator('input_file', 'prompt_file')
    @classmethod
    def validate_file_exists(cls, v: str, info) -> str:
        """Validate that required files exist."""
        if not Path(v).exists():
            raise ValueError(f"{info.field_name} does not exist: {v}")
        return v

    @field_validator('input_file')
    @classmethod
    def validate_file_extension(cls, v: str) -> str:
        """Validate that input file has correct extension."""
        ext = Path(v).suffix.lower()
        if ext not in ['.csv', '.parquet']:
            raise ValueError(f"Input file must be .csv or .parquet, got {ext}")
        return v

    @model_validator(mode='after')
    def validate_batch_size_for_evaluation(self):
        """Warn if batch size is large for evaluation mode."""
        if self.mode == 'evaluate' and self.batch_size > 5000:
            print(f"Warning: Large batch_size ({self.batch_size}) for evaluation mode. Consider reducing it.")
        return self

    class Config:
        """Pydantic configuration."""
        extra = 'forbid'  # Raise error if unknown fields are present
        validate_assignment = True

def load_config(config_path: str | Path) -> PipelineConfig:
    """
    Load and validate configuration from a YAML file.

    Args:
        config_path: Path to the YAML configuration file (str or Path)

    Returns:
        PipelineConfig: Validated configuration object

    Raises:
        FileNotFoundError: If config file doesn't exist
        ValueError: If config validation fails
    """
    config_file = Path(config_path)  # Converts str to Path, or keeps Path as-is
    if not config_file.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")

    with open(config_file, 'r') as f:
        config_dict = yaml.safe_load(f)

    # Validate and parse with Pydantic
    try:
        config = PipelineConfig(**config_dict)
        print(f"✓ Configuration loaded and validated successfully from {config_path}")
        return config
    except Exception as e:
        print(f"✗ Configuration validation failed:")
        raise ValueError(f"Invalid configuration: {e}")


def create_example_config(output_path: str = "config_example.yaml"):
    """
    Create an example configuration file with all options documented.

    Args:
        output_path: Path where to save the example config
    """
    example_config = {
        'mode': 'process',
        'input_file': str(DATA_DIR / "raw" / "your_input_file.parquet"),
        'prompt_file': str(PROJ_ROOT / "Code" / "Prompts" / "prompt_prefiltering.md"),
        'include_recipient': False,
        'output_base_dir': str(DATA_DIR / "interim"),
        'batch_size': 10000,
        'max_requests': 70,
        'num_workers': 7,
        'text_hash_id': 'text_hash',
        'text_column': 'text',
        'labels': [
            'CLIMATE CHANGE DISASTER',
            'NATURAL DISASTER',
            'CONFLICTS',
            'EPIDEMICS',
            'OTHER'
        ],
        'filter_dict': {},
        'classify_cols': [],
        'cleanup_intermediate_files': True
    }

    with open(output_path, 'w') as f:
        yaml.dump(example_config, f, default_flow_style=False, sort_keys=False)

    print(f"Example configuration file created at: {output_path}")


if __name__ == "__main__":
    # Create example config when run directly
    create_example_config()
