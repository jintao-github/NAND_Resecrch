"""Error-rate metrics and ECC failure estimation.

Everything here is pure Python: the binomial tail is evaluated with ``lgamma``
so that an 8192-bit codeword neither overflows nor underflows.
"""

from __future__ import annotations

import math

__all__ = [
    "codeword_failure_probability",
    "max_supported_rber",
    "rber",
    "round_sig",
]


def rber(errors: int, bits: int) -> float:
    """Raw bit error rate."""
    if bits <= 0:
        raise ValueError("bit count must be positive")
    if errors < 0:
        raise ValueError("error count must be non-negative")
    return errors / bits


def round_sig(value: float, digits: int = 6) -> float:
    """Round to significant digits so tiny probabilities survive CSV export."""
    if value == 0.0:
        return 0.0
    return float(f"{value:.{digits}g}")


def codeword_failure_probability(
    rber_value: float,
    codeword_bits: int,
    correctable_bits: int,
) -> float:
    """Probability that a codeword exceeds the ECC correction capability.

    Models the number of bit errors as ``Binomial(codeword_bits, rber)`` and
    returns ``P(X > correctable_bits)``.
    """
    if codeword_bits <= 0:
        raise ValueError("codeword_bits must be positive")
    if correctable_bits < 0:
        raise ValueError("correctable_bits must be non-negative")
    if rber_value <= 0.0:
        return 0.0
    if rber_value >= 1.0:
        return 0.0 if correctable_bits >= codeword_bits else 1.0
    if correctable_bits >= codeword_bits:
        return 0.0

    n = codeword_bits
    t = correctable_bits
    log_p = math.log(rber_value)
    log_q = math.log1p(-rber_value)
    log_n = math.lgamma(n + 1)

    terms = [
        log_n
        - math.lgamma(k + 1)
        - math.lgamma(n - k + 1)
        + k * log_p
        + (n - k) * log_q
        for k in range(t + 1, n + 1)
    ]
    if not terms:
        return 0.0
    peak = max(terms)
    return min(1.0, math.exp(peak) * sum(math.exp(term - peak) for term in terms))


def max_supported_rber(
    codeword_bits: int,
    correctable_bits: int,
    target_failure: float = 1e-3,
    low: float = 1e-12,
    high: float = 0.5,
    iterations: int = 48,
) -> float:
    """Largest RBER whose codeword failure probability stays below target."""
    if not 0.0 < target_failure < 1.0:
        raise ValueError("target_failure must be in (0, 1)")
    lo, hi = low, high
    for _ in range(iterations):
        mid = math.sqrt(lo * hi) if lo > 0 else (lo + hi) / 2
        if codeword_failure_probability(mid, codeword_bits, correctable_bits) <= target_failure:
            lo = mid
        else:
            hi = mid
    return lo
