"""Data-retention model using an Arrhenius acceleration factor::

    AF = exp(Ea / k * (1 / T_ref - 1 / T))
    RBER_ret(t, T) = RBER_0 * scale * (t / t_ref) ** m * AF
"""

from __future__ import annotations

import math
from typing import Dict, List

from ..config import RetentionParams
from ..metrics import round_sig

__all__ = ["BOLTZMANN_EV", "acceleration", "retention_rber", "sweep"]

BOLTZMANN_EV = 8.617333262e-5  # eV / K


def acceleration(
    temperature_c: float,
    reference_c: float,
    activation_ev: float,
) -> float:
    """Arrhenius acceleration factor (> 1 when hotter than the reference)."""
    hot = temperature_c + 273.15
    ref = reference_c + 273.15
    if hot <= 0 or ref <= 0:
        raise ValueError("temperature out of range")
    return math.exp(activation_ev / BOLTZMANN_EV * (1.0 / ref - 1.0 / hot))


def retention_rber(base_rber: float, hours: float, params: RetentionParams) -> float:
    """Additional RBER caused by retention bake ``hours`` at ``params.temperature_c``."""
    if hours <= 0:
        return 0.0
    time_term = (hours / params.reference_hours) ** params.exponent
    factor = acceleration(
        params.temperature_c, params.reference_temperature_c, params.activation_ev
    )
    return base_rber * params.scale * time_term * factor


def sweep(
    base_rber: float,
    params: RetentionParams,
    hours_points: List[float] = (24.0, 168.0, 720.0),
    temperatures: List[float] = (25.0, 85.0),
) -> List[Dict[str, float]]:
    """Retention sweep over bake time and temperature."""
    rows: List[Dict[str, float]] = []
    for temperature in temperatures:
        factor = acceleration(temperature, params.reference_temperature_c, params.activation_ev)
        for hours in hours_points:
            time_term = (hours / params.reference_hours) ** params.exponent
            extra = base_rber * params.scale * time_term * factor
            rows.append(
                {
                    "hours": hours,
                    "temperature_c": temperature,
                    "acceleration": round(factor, 4),
                    "rber": round_sig(extra),
                }
            )
    return rows
