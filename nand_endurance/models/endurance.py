"""P/E cycling model.

RBER grows as a power law in the cycle count and saturates near end of life::

    RBER(N) = min(RBER_0 * (1 + (N / N_w) ** beta), RBER_sat)
"""

from __future__ import annotations

import math
import random
from typing import Dict, List, Set

from ..config import DeviceSpec, EnduranceParams
from ..metrics import codeword_failure_probability, round_sig

__all__ = ["bad_block_fraction", "cycle_points", "cycle_rber", "simulate"]


def cycle_rber(cycles: float, device: DeviceSpec, params: EnduranceParams) -> float:
    """Expected RBER after ``cycles`` program/erase cycles."""
    if cycles <= 0:
        return device.fresh_rber
    growth = 1.0 + (cycles / params.wear_scale) ** params.beta
    return min(device.fresh_rber * growth, params.saturation_rber)


def bad_block_fraction(cycles: float, device: DeviceSpec, params: EnduranceParams) -> float:
    """Expected fraction of blocks retired as bad, capped at 5%."""
    ratio = cycles / max(device.rated_pe_cycles, 1)
    return min(0.05, 0.01 * ratio ** 2.0)


def cycle_points(params: EnduranceParams) -> List[int]:
    """Cycle nodes spaced geometrically from 50 to ``max_cycles``."""
    if params.cycle_points <= 1:
        return [0, params.max_cycles]
    low, high = 50.0, float(params.max_cycles)
    points: Set[int] = {0}
    for index in range(params.cycle_points):
        value = low * (high / low) ** (index / (params.cycle_points - 1))
        points.add(int(round(value)))
    return sorted(points)


def simulate(device: DeviceSpec, params: EnduranceParams) -> List[Dict[str, float]]:
    """Sweep the cycle nodes and return per-node error statistics."""
    rng = random.Random(params.seed)
    rows: List[Dict[str, float]] = []
    for cycles in cycle_points(params):
        expected = cycle_rber(cycles, device, params)
        noisy = expected * math.exp(params.sigma * rng.gauss(0.0, 1.0))
        noisy = max(min(noisy, params.saturation_rber), device.fresh_rber * 0.5)
        failure = codeword_failure_probability(
            noisy, device.codeword_bits, device.ecc_correctable_bits
        )
        rows.append(
            {
                "cycles": cycles,
                "rber": round_sig(noisy),
                "codeword_failure_probability": round_sig(failure),
                "bad_blocks": int(
                    round(bad_block_fraction(cycles, device, params) * device.total_blocks)
                ),
            }
        )
    return rows
