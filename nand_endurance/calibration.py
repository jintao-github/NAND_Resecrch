"""Fit endurance model parameters to bench measurements.

The fit is a brute-force search in log space: it stays dependency-free and is
fast enough for the few hundred aggregated points a characterisation run
produces.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from . import dataset

__all__ = ["fit_power_law", "load_measurements"]


def load_measurements(path: str | Path) -> List[Tuple[float, float]]:
    """Read ``cycles, errors, bits`` rows and return ``(cycles, rber)`` points."""
    rows = dataset.read_csv(path)
    points: List[Tuple[float, float]] = []
    for row in rows:
        bits = float(row.get("bits") or 0)
        if bits <= 0:
            continue
        points.append((float(row["cycles"]), float(row.get("errors") or 0) / bits))
    if not points:
        raise ValueError(f"no usable measurements in {path}")
    return points


def _aggregate(points: Iterable[Tuple[float, float]]) -> List[Tuple[float, float]]:
    """Average repeated measurements at the same cycle count."""
    buckets: Dict[float, List[float]] = {}
    for cycles, value in points:
        buckets.setdefault(float(cycles), []).append(float(value))
    return sorted(
        (cycles, sum(values) / len(values))
        for cycles, values in buckets.items()
        if cycles > 0 and values
    )


def fit_power_law(
    points: Sequence[Tuple[float, float]],
    fresh_rber: Optional[float] = None,
    saturation: float = 0.04,
    betas: Optional[Sequence[float]] = None,
    scales: Optional[Sequence[float]] = None,
) -> Dict[str, float]:
    """Least-squares fit of ``RBER = R0 * (1 + (N/W)**beta)`` in log space."""
    aggregated = _aggregate(points)
    if len(aggregated) < 2:
        raise ValueError("need at least two distinct cycle points")

    r0 = fresh_rber if fresh_rber else min(value for _, value in aggregated)
    if r0 <= 0:
        raise ValueError("fresh RBER must be positive")

    beta_grid = list(betas) if betas else [0.5 + 0.05 * i for i in range(51)]
    scale_grid = (
        list(scales)
        if scales
        else [10 ** (2.0 + 0.05 * i) for i in range(61)]
    )

    best_error = math.inf
    best_scale = 0.0
    best_beta = 0.0
    for beta in beta_grid:
        for scale in scale_grid:
            error = 0.0
            for cycles, observed in aggregated:
                predicted = min(r0 * (1.0 + (cycles / scale) ** beta), saturation)
                error += (math.log(predicted) - math.log(observed)) ** 2
            if error < best_error:
                best_error, best_scale, best_beta = error, scale, beta

    return {
        "wear_scale": round(best_scale, 3),
        "beta": round(best_beta, 3),
        "fresh_rber": r0,
        "saturation_rber": saturation,
        "log_rmse": round(math.sqrt(best_error / len(aggregated)), 4),
        "points": len(aggregated),
        "max_cycles": int(max(cycles for cycles, _ in aggregated)),
    }

