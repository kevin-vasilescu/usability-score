"""Student t distribution and confidence intervals (standard library only)."""

from __future__ import annotations

import math
import statistics
from collections.abc import Sequence


def student_t_cdf(t: float, df: int) -> float:
    """Return P(T <= t) for Student's t with integer ``df`` degrees of freedom.

    Uses the exact finite series of Abramowitz and Stegun 26.7.3 and 26.7.4.

    Args:
        t: The t statistic.
        df: Degrees of freedom, an integer >= 1.

    Returns:
        The cumulative probability.

    Raises:
        ValueError: If ``df`` < 1.
    """
    if df < 1:
        raise ValueError("df must be >= 1")
    if t == 0:
        return 0.5
    theta = math.atan(abs(t) / math.sqrt(df))
    cos2 = math.cos(theta) ** 2
    if df % 2 == 1:
        total = 0.0
        term = math.cos(theta)
        for k in range(1, (df - 1) // 2 + 1):
            total += term
            term *= cos2 * (2 * k) / (2 * k + 1)
        area = (2 / math.pi) * (theta + math.sin(theta) * total)
    else:
        total = 1.0
        term = 1.0
        for k in range(1, df // 2):
            term *= cos2 * (2 * k - 1) / (2 * k)
            total += term
        area = math.sin(theta) * total
    return 0.5 + math.copysign(area, t) / 2


def student_t_ppf(p: float, df: int) -> float:
    """Return the quantile t with P(T <= t) = p, found by bisection.

    Args:
        p: Probability strictly between 0 and 1.
        df: Degrees of freedom, an integer >= 1.

    Returns:
        The quantile, accurate to about 1e-12.

    Raises:
        ValueError: If ``p`` is outside (0, 1) or ``df`` < 1.
    """
    if not 0 < p < 1:
        raise ValueError("p must be strictly between 0 and 1")
    if p == 0.5:
        return 0.0
    if p < 0.5:
        return -student_t_ppf(1 - p, df)
    low, high = 0.0, 1.0
    while student_t_cdf(high, df) < p:
        low, high = high, high * 2
    while high - low > 1e-12:
        mid = (low + high) / 2
        if student_t_cdf(mid, df) < p:
            low = mid
        else:
            high = mid
    return (low + high) / 2


def mean_ci(
    values: Sequence[float], confidence: float = 0.95
) -> tuple[float, float, float, float] | None:
    """Return (mean, sd, lower, upper) for a t-based interval of the mean.

    Args:
        values: Sample values.
        confidence: Confidence level strictly between 0 and 1.

    Returns:
        ``None`` when fewer than two values are given, otherwise the tuple.
    """
    n = len(values)
    if n < 2:
        return None
    mean = statistics.fmean(values)
    sd = statistics.stdev(values)
    half = student_t_ppf(1 - (1 - confidence) / 2, n - 1) * sd / math.sqrt(n)
    return mean, sd, mean - half, mean + half


def clip(value: float, low: float = 0.0, high: float = 100.0) -> float:
    """Clip ``value`` to the closed interval [low, high]."""
    return max(low, min(high, value))
