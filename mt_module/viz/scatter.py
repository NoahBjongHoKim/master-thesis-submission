"""Reusable scatter plot helpers."""

import numpy as np
import matplotlib.pyplot as plt
from scipy import stats


def add_regression_line(
    ax: plt.Axes,
    x: np.ndarray,
    y: np.ndarray,
    fontsize: int = 9,
) -> None:
    """
    Fit an OLS regression to *(x, y)*, draw the trend line, and annotate
    *r*, *p*, and *n* in the bottom-right corner of *ax*.

    Non-finite values are silently dropped before fitting.  Nothing is drawn
    when fewer than three valid points remain.

    Args:
        ax:       Axes to draw into.
        x:        x-values (1-D array).
        y:        y-values (1-D array), already transformed if needed
                  (e.g. pass ``np.log10(y)`` for a log-scale regression).
        fontsize: Font size for the annotation text.
    """
    mask = np.isfinite(x) & np.isfinite(y)
    xc, yc = x[mask], y[mask]
    if len(xc) < 3:
        return
    slope, intercept, r, p, _ = stats.linregress(xc, yc)
    x_line = np.linspace(xc.min(), xc.max(), 200)
    ax.plot(
        x_line, slope * x_line + intercept,
        color="#333333", linewidth=1.5, linestyle="--", alpha=0.8, zorder=3,
    )
    p_str = "p < 0.001" if p < 0.001 else f"p = {p:.3f}"
    ax.text(
        0.97, 0.05,
        f"r = {r:.3f}  ({p_str})  n = {len(xc)}",
        transform=ax.transAxes, ha="right", va="bottom", fontsize=fontsize,
        bbox=dict(boxstyle="round,pad=0.3", fc="white", alpha=0.7, ec="none"),
    )
