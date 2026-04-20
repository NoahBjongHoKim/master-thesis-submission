"""Centralized styling utilities for consistent visualizations."""

from functools import wraps
from pathlib import Path
from typing import Optional, Dict, Any

import matplotlib.pyplot as plt
import yaml

from mt_module.config import PROJ_ROOT


# Global style configuration cache
_STYLE_CONFIG = None


def load_style_config(config_path: Optional[Path] = None) -> Dict[str, Any]:
    """
    Load style configuration from YAML file.

    Args:
        config_path: Path to style_config.yaml. Defaults to config_analysis/style_config.yaml

    Returns:
        Style configuration dictionary
    """
    global _STYLE_CONFIG

    if _STYLE_CONFIG is not None:
        return _STYLE_CONFIG

    if config_path is None:
        config_path = PROJ_ROOT / 'config_analysis' / 'style_config.yaml'

    if not config_path.exists():
        # Return minimal defaults if config doesn't exist
        return {
            'figure': {'dpi': 100, 'figsize': [12, 8]},
            'colors': {'categorical': ['#264653', '#2A9D8F', '#E9C46A']},
            'fonts': {'title_size': 14, 'label_size': 12}
        }

    with open(config_path, 'r') as f:
        _STYLE_CONFIG = yaml.safe_load(f)

    return _STYLE_CONFIG


def get_style_config() -> Dict[str, Any]:
    """Get the current style configuration."""
    return load_style_config()


def get_colors(palette: str = 'categorical') -> list:
    """
    Get color palette from style config.

    Args:
        palette: Name of color palette ('categorical', 'blues', 'sequential', 'diverging',
                 'primary', 'secondary', 'accent', 'bilateral', 'multilateral', ...)

    Returns:
        List of color values or a single color string
    """
    config = load_style_config()
    colors = config.get('colors', {})

    if palette in colors:
        value = colors[palette]
        # Wrap scalars in a list so callers can always iterate
        return value if isinstance(value, list) else [value]

    # Fallback
    return ['#2166AC', '#4A90C4', '#6AAFD6', '#F07D00', '#F5A84B']


def get_color(name: str) -> str:
    """
    Get a single named color from the style config.

    Args:
        name: Color key ('primary', 'secondary', 'accent', 'bilateral', 'multilateral', ...)

    Returns:
        Hex color string
    """
    config = load_style_config()
    colors = config.get('colors', {})
    value = colors.get(name)
    if isinstance(value, list):
        return value[0]
    return value or '#2166AC'


def apply_matplotlib_style():
    """Apply matplotlib rcParams from style config."""
    config = load_style_config()

    # Font settings — try primary family, fall back to fallback list
    fonts = config.get('fonts', {})
    primary_family = fonts.get('family', 'sans-serif')
    fallback = fonts.get('fallback', ['sans-serif'])
    plt.rcParams['font.family'] = 'sans-serif'
    plt.rcParams['font.sans-serif'] = [primary_family] + fallback
    plt.rcParams['font.size'] = fonts.get('tick_size', 10)
    plt.rcParams['axes.titlesize'] = fonts.get('title_size', 14)
    plt.rcParams['axes.labelsize'] = fonts.get('label_size', 11)
    plt.rcParams['legend.fontsize'] = fonts.get('legend_size', 9)

    # Figure settings
    figure = config.get('figure', {})
    plt.rcParams['figure.dpi'] = figure.get('dpi', 100)
    plt.rcParams['figure.facecolor'] = figure.get('facecolor', 'white')
    plt.rcParams['savefig.dpi'] = figure.get('dpi', 300)
    plt.rcParams['savefig.bbox'] = 'tight'

    # Grid settings
    grid = config.get('grid', {})
    plt.rcParams['axes.grid'] = grid.get('show', True)
    plt.rcParams['grid.alpha'] = grid.get('alpha', 0.3)
    plt.rcParams['grid.linestyle'] = grid.get('linestyle', '--')
    plt.rcParams['grid.linewidth'] = grid.get('linewidth', 0.5)

    # Legend settings
    legend = config.get('legend', {})
    plt.rcParams['legend.frameon'] = legend.get('frameon', True)
    plt.rcParams['legend.fancybox'] = legend.get('fancybox', False)
    plt.rcParams['legend.shadow'] = legend.get('shadow', False)
    plt.rcParams['legend.framealpha'] = legend.get('framealpha', 0.9)


def apply_style(func):
    """
    Decorator to apply consistent styling to plotting functions.

    Automatically applies matplotlib style settings before executing the function.

    Example:
        >>> @apply_style
        >>> def plot_histogram(data):
        >>>     plt.hist(data)
        >>>     plt.xlabel('Value')
        >>>     plt.ylabel('Frequency')
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        apply_matplotlib_style()
        return func(*args, **kwargs)

    return wrapper


def get_figure_size(aspect_ratio: Optional[float] = None) -> tuple:
    """
    Get figure size from config, optionally with custom aspect ratio.

    Args:
        aspect_ratio: Width/height ratio. If None, uses config default.

    Returns:
        (width, height) tuple in inches
    """
    config = load_style_config()
    figsize = config.get('figure', {}).get('figsize', [12, 8])

    if aspect_ratio is not None:
        width = figsize[0]
        height = width / aspect_ratio
        return (width, height)

    return tuple(figsize)


def save_figure(fig, filename: str, **kwargs):
    """
    Save figure with consistent settings from config.

    Args:
        fig: Matplotlib figure object
        filename: Output filename
        **kwargs: Additional savefig arguments (override config)
    """
    config = load_style_config()
    figure_config = config.get('figure', {})

    # Get default save settings
    save_kwargs = figure_config.get('savefig_kwargs', {})
    save_kwargs.update(kwargs)  # Override with user kwargs

    # Ensure format is set
    filename_str = str(filename)
    if 'format' not in save_kwargs and '.' not in filename_str:
        save_kwargs['format'] = figure_config.get('format', 'png')

    fig.savefig(filename, **save_kwargs)
