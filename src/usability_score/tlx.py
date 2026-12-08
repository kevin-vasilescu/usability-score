"""NASA-TLX scoring."""

from __future__ import annotations

from collections.abc import Sequence

SCALES = ("mental", "physical", "temporal", "performance", "effort", "frustration")
WEIGHT_TOTAL = 15


def raw_tlx(ratings: Sequence[float]) -> float:
    """Return the mean of the six ratings.

    Raises:
        ValueError: If there are not six ratings.
    """
    if len(ratings) != 6:
        raise ValueError("NASA-TLX needs six ratings")
    return sum(ratings) / 6


def weighted_tlx(ratings: Sequence[float], weights: Sequence[float]) -> float:
    """Return sum(rating x weight) / 15.

    Raises:
        ValueError: If there are not six ratings and six weights.
    """
    if len(ratings) != 6 or len(weights) != 6:
        raise ValueError("NASA-TLX needs six ratings and six weights")
    return sum(r * w for r, w in zip(ratings, weights, strict=True)) / WEIGHT_TOTAL
