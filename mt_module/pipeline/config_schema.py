"""
Configuration schema for the Classification Pipeline using Pydantic.
Provides type checking and validation for configuration files.
"""

from typing import Annotated, List, Dict, Any, Optional, Literal, Union
from pydantic import BaseModel, Discriminator, Field, Tag, field_validator, model_validator
from pathlib import Path
import yaml
from mt_module.config import PROJ_ROOT, DATA_DIR


class ClassificationDimension(BaseModel):
    """Configuration for a single-label classification dimension."""

    type: Literal['label'] = Field(
        ...,
        description="Classification type: 'label' for single label output."
    )

    categories: List[str] = Field(
        ...,
        description="List of valid category labels for this dimension."
    )

    output_field: Optional[str] = Field(
        default=None,
        description="JSON key to extract the label from in the LLM response. "
                    "When set, the response is parsed as JSON and this key is read. "
                    "When None, the raw response text is scanned for category strings (legacy behaviour)."
    )

    class Config:
        extra = 'forbid'


class PromptChainChild(BaseModel):
    """Configuration for a single child prompt in a prompt chain."""

    prompt_file: str = Field(
        ...,
        description="Path to the child prompt file."
    )

    output_field: str = Field(
        ...,
        description="Key to read from the child's JSON response (e.g. 'is_climate_linked')."
    )

    class Config:
        extra = 'forbid'


class PromptChainParent(BaseModel):
    """Configuration for the parent prompt in a prompt chain."""

    prompt_file: str = Field(
        ...,
        description="Path to the parent prompt file."
    )

    output_field: str = Field(
        default="labels",
        description="JSON key to read from the parent's response (e.g. 'labels' for a list of sectors)."
    )

    class Config:
        extra = 'forbid'


class PromptChainDimension(BaseModel):
    """Configuration for a prompt-chain classification dimension (parent -> children)."""

    type: Literal['prompt_chain'] = Field(
        ...,
        description="Classification type: 'prompt_chain' for a parent-then-children prompt flow."
    )

    parent: PromptChainParent = Field(
        ...,
        description="Parent prompt configuration."
    )

    children: Dict[str, PromptChainChild] = Field(
        ...,
        description="Child prompts keyed by label name. A child only runs if its key appears in the parent's output."
    )

    class Config:
        extra = 'forbid'


class LabelListDimension(BaseModel):
    """Configuration for a label-list classification dimension.

    Runs a single prompt and stores the raw list returned in the output_field
    directly as a column value (e.g. ["food", "water"]).  No child prompts are
    called.
    """

    type: Literal['label_list'] = Field(
        ...,
        description="Classification type: 'label_list' for a single prompt that returns a list of labels."
    )

    prompt_file: str = Field(
        ...,
        description="Path to the prompt file."
    )

    output_field: str = Field(
        default="labels",
        description="JSON key to read the list from in the LLM response."
    )

    output_column: str = Field(
        ...,
        description="Column name to write the resulting label list into."
    )

    class Config:
        extra = 'forbid'


# Discriminated union: Pydantic routes to the correct model based on the `type` field.
ClassificationDimensionUnion = Annotated[
    Union[
        Annotated[PromptChainDimension, Tag("prompt_chain")],
        Annotated[ClassificationDimension, Tag("label")],
        Annotated[LabelListDimension, Tag("label_list")],
    ],
    Discriminator("type"),
]


class PipelineConfig(BaseModel):
    """Main configuration schema for the classification pipeline."""

    # Pipeline mode
    mode: Literal['process', 'evaluate', 'prompt_debug'] = Field(
        ...,
        description=(
            "Pipeline mode: 'process' for large datasets, 'evaluate' for test sets with evaluation, "
            "'prompt_debug' for evaluate + Prompt Debug Report (stores cot/reasoning columns)"
        )
    )

    # Prompt Debug Settings
    prompt_debug_sample_size: int = Field(
        default=10,
        gt=0,
        description="Maximum number of misaligned samples to show per category in the Prompt Debug Report."
    )

    # Model Settings
    llm_name: str = Field(
        default="deepseek-chat",
        description="Name of the language model to use for classification."
    )

    # Time Series Settings
    time_series: bool = Field(
        default=False,
        description="Enable time series mode: processes all files with matching prefix sequentially"
    )

    input_prefix: Optional[str] = Field(
        default=None,
        description="File prefix for time series mode (e.g., 'CRS-all-translated_year_'). Required when time_series=True"
    )

    # Input/Output Settings
    input_file: str = Field(
        ...,
        description="Path to the input file (.csv or .parquet) in normal mode. In time_series mode, this should be the directory containing the files."
    )

    prompt_file: str = Field(
        default=str(PROJ_ROOT / "config_data/prompts/prompt_prefiltering.md"),
        description="Path to the system prompt file"
    )

    include_recipient: bool = Field(
        default=False,
        description="Whether to include recipient information"
    )

    output_base_dir: str = Field(
        default=str(DATA_DIR / "interim"),
        description="Base directory for pipeline output files"
    )

    processed_dir: str = Field(
        default=str(DATA_DIR / "processed"),
        description="Directory for final processed files in time series mode"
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

    temperature: float = Field(
        default=0.1,
        gt=0,
        description="Set the temperature of the api call"
    )

    prompt_repetition: bool = Field(
        default=False,
        description="Enable or disable prompt repetition."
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
    classification_dimensions: Dict[str, ClassificationDimensionUnion] = Field(
        ...,
        description="Dictionary of classification dimensions. Each value is either a 'label' dimension or a 'prompt_chain' dimension."
    )

    filter_dict: Dict[str, Any] = Field(
        default_factory=dict,
        description="Dictionary for filtering data. Example: {'SectorCode': [720.0, 730.0]}"
    )

    classify_cols: List[str] = Field(
        default_factory=list,
        description="Columns to include in classification"
    )

    # Pre-classified cache Settings
    pre_classified_dir: Optional[str] = Field(
        default=None,
        description=(
            "Optional path to a directory of already-classified files (.csv or .parquet). "
            "Before running the LLM, the pipeline will look up each project's text_hash in "
            "these files and reuse existing results, skipping the LLM call for those rows."
        )
    )

    # Cleanup Settings
    cleanup_intermediate_files: bool = Field(
        default=True,
        description="Whether to delete intermediate files after pipeline completion"
    )

    @field_validator('prompt_file')
    @classmethod
    def validate_file_exists(cls, v: str, info) -> str:
        """Validate that required files exist."""
        if v and not Path(v).exists():
            raise ValueError(f"{info.field_name} does not exist: {v}")
        return v

    @field_validator('input_file')
    @classmethod
    def validate_input_file_exists(cls, v: str, info) -> str:
        """Validate that input file exists (only checked in non-time-series mode)."""
        # This validator runs before model_validator, so we can't check time_series here
        # The actual validation happens in validate_time_series_settings
        return v

    @field_validator('input_file')
    @classmethod
    def validate_file_extension(cls, v: str, info) -> str:
        """Validate that input file has correct extension (skipped in time_series mode)."""
        # Skip extension validation in time_series mode since input_file should be a directory
        # The actual validation happens in validate_time_series_settings
        if v and info.data.get('time_series') is not True:
            ext = Path(v).suffix.lower()
            if ext not in ['.csv', '.parquet']:
                raise ValueError(f"Input file must be .csv or .parquet, got {ext}")
        return v
        
    @model_validator(mode='after')
    def validate_prompt_chain_files(self):
        """Validate that all prompt files referenced inside prompt_chain and label_list dimensions exist."""
        for dim_name, dim_config in self.classification_dimensions.items():
            if dim_config.type == 'prompt_chain':
                if not Path(dim_config.parent.prompt_file).exists():
                    raise ValueError(f"Dimension '{dim_name}': parent.prompt_file does not exist: {dim_config.parent.prompt_file}")
                for child_name, child in dim_config.children.items():
                    if not Path(child.prompt_file).exists():
                        raise ValueError(
                            f"Dimension '{dim_name}': children.{child_name}.prompt_file does not exist: {child.prompt_file}"
                        )
            elif dim_config.type == 'label_list':
                if not Path(dim_config.prompt_file).exists():
                    raise ValueError(f"Dimension '{dim_name}': prompt_file does not exist: {dim_config.prompt_file}")
        return self

    @model_validator(mode='after')
    def validate_time_series_settings(self):
        """Validate time series mode configuration."""
        if self.time_series:
            if not self.input_prefix:
                raise ValueError("`input_prefix` must be set when time_series mode is enabled.")
            # In time series mode, input_file should point to the directory containing the files
            input_path = Path(self.input_file)
            if not input_path.exists():
                raise ValueError(f"Input directory does not exist: {self.input_file}")
            if not input_path.is_dir():
                raise ValueError(f"In time_series mode, input_file must be a directory, not a file: {self.input_file}")
        else:
            # Normal mode: validate input_file exists and is a file
            input_path = Path(self.input_file)
            if not input_path.exists():
                raise ValueError(f"Input file does not exist: {self.input_file}")
        return self

    @model_validator(mode='after')
    def validate_batch_size_for_evaluation(self):
        """Warn if batch size is large for evaluation or prompt_debug mode."""
        if self.mode in ('evaluate', 'prompt_debug') and self.batch_size > 5000:
            print(f"Warning: Large batch_size ({self.batch_size}) for {self.mode} mode. Consider reducing it.")
        return self

    class Config:
        """Pydantic configuration."""
        extra = 'forbid'  # Raise error if unknown fields are present
        validate_assignment = True

def load_config(config_path: str | Path) -> PipelineConfig:
    """
    Load and validate configuration from a YAML file.
    """
    config_file = Path(config_path)
    if not config_file.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")

    with open(config_file, 'r') as f:
        config_dict = yaml.safe_load(f)

    try:
        config = PipelineConfig(**config_dict)
        print(f"✓ Configuration loaded and validated successfully from {config_path}")
        return config
    except Exception as e:
        print(f"✗ Configuration validation failed:")
        raise ValueError(f"Invalid configuration: {e}")

if __name__ == "__main__":
    # Example of creating an example config, can be adapted as needed
    pass
