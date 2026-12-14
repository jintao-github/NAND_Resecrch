"""Wear-levelling simulators.

Each simulated write allocates one erase unit (one block), so the per-block
erase count is a direct proxy for wear.  Policies differ only in how the next
block is chosen.
"""

from __future__ import annotations

import heapq
import math
import random
from typing import Dict, List, Sequence

__all__ = ["POLICIES", "gini", "simulate_all", "simulate_writes", "summary"]

POLICIES = ("sequential", "round_robin", "hot_cold", "greedy")


def simulate_writes(
    policy: str,
    blocks: int,
    writes: int,
    hot_fraction: float = 0.8,
    hot_pool_fraction: float = 0.2,
    seed: int = 7,
) -> List[int]:
    """Return the erase count of every block after ``writes`` allocations."""
    if policy not in POLICIES:
        raise ValueError(f"unknown policy: {policy}")
    if blocks <= 0 or writes < 0:
        raise ValueError("blocks must be positive and writes non-negative")

    counts = [0] * blocks
    rng = random.Random(seed)

    if policy == "sequential":
        # No remapping: the host keeps rewriting a tiny working set.
        working_set = max(1, blocks // 64)
        for index in range(writes):
            counts[index % working_set] += 1

    elif policy == "round_robin":
        for index in range(writes):
            counts[index % blocks] += 1

    elif policy == "hot_cold":
        hot_pool = max(1, int(round(blocks * hot_pool_fraction)))
        hot_cursor = 0
        cold_cursor = hot_pool
        for _ in range(writes):
            if rng.random() < hot_fraction:
                counts[hot_cursor % hot_pool] += 1
                hot_cursor += 1
            else:
                counts[cold_cursor % blocks] += 1
                cold_cursor += 1

    else:  # greedy: always the least-worn block
        heap = [(0, block) for block in range(blocks)]
        heapq.heapify(heap)
        for _ in range(writes):
            count, block = heapq.heappop(heap)
            count += 1
            counts[block] = count
            heapq.heappush(heap, (count, block))

    return counts


def simulate_all(params) -> Dict[str, List[int]]:
    """Run every policy against one workload configuration."""
    return {
        policy: simulate_writes(
            policy,
            blocks=params.blocks,
            writes=params.writes,
            hot_fraction=params.hot_fraction,
            hot_pool_fraction=params.hot_pool_fraction,
            seed=params.seed,
        )
        for policy in POLICIES
    }


def gini(counts: Sequence[float]) -> float:
    """Gini coefficient of an erase-count distribution (0 = perfectly even)."""
    values = sorted(float(c) for c in counts)
    total = sum(values)
    n = len(values)
    if n == 0 or total == 0:
        return 0.0
    weighted = sum((index + 1) * value for index, value in enumerate(values))
    return (2.0 * weighted - (n + 1) * total) / (n * total)


def _percentile(values: Sequence[float], fraction: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = fraction * (len(ordered) - 1)
    low = int(math.floor(position))
    high = min(low + 1, len(ordered) - 1)
    weight = position - low
    return ordered[low] * (1 - weight) + ordered[high] * weight


def summary(policy: str, counts: Sequence[float], rated_cycles: int = 1500) -> Dict[str, float]:
    """Distribution statistics for one policy."""
    values = [float(c) for c in counts]
    mean = sum(values) / len(values) if values else 0.0
    variance = sum((v - mean) ** 2 for v in values) / len(values) if values else 0.0
    peak = max(values) if values else 0.0
    return {
        "policy": policy,
        "blocks": len(values),
        "erasures": int(sum(values)),
        "mean": round(mean, 3),
        "active_blocks": sum(1 for v in values if v > 0),
        "max": int(peak),
        "p95": round(_percentile(values, 0.95), 3),
        "gini": round(gini(values), 4),
        "max_over_mean": round(peak / mean, 3) if mean else 0.0,
        "within_rated": bool(peak <= rated_cycles),
    }
