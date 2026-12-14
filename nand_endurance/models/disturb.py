"""Read-disturb model: weak-programming accumulates linearly with reads::

    RBER_disturb(R) = RBER_0 * rate * (R / R_ref) * f(N)
"""

from __future__ import annotations

from typing import Dict, List

from ..config import DeviceSpec, DisturbParams
from ..metrics import round_sig

__all__ = ["disturb_rber", "sweep"]


def disturb_rber(
    base_rber: float,
    reads: float,
    params: DisturbParams,
    wear_factor: float = 1.0,
) -> float:
    """RBER increment caused by ``reads`` read operations."""
    if reads <= 0:
        return 0.0
    return base_rber * params.rate * (reads / params.reference_reads) * wear_factor


def sweep(
    base_rber: float,
    params: DisturbParams,
    device: DeviceSpec | None = None,
    reads_points: List[float] = (1e5, 5e5, 1e6, 2e6, 5e6),
) -> List[Dict[str, float]]:
    """Read-disturb sweep; ``increment`` is relative to the fresh device."""
    rows: List[Dict[str, float]] = []
    for reads in reads_points:
        extra = disturb_rber(base_rber, reads, params)
        rows.append(
            {
                "reads": int(reads),
                "rber": round_sig(extra),
                "increment": round_sig(max(0.0, extra)),
            }
        )
    return rows
