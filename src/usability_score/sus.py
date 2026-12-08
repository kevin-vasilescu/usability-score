"""System Usability Scale scoring."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

ODD_ITEMS = (1, 3, 5, 7, 9)


@dataclass(frozen=True)
class SusScore:
    """Scores for one SUS response set."""

    sus: float
    learnability: float
    usability: float


def contributions(answers: Sequence[int]) -> list[int]:
    """Return the ten item contributions (0 to 4 each).

    Args:
        answers: Ten integers from 1 to 5, in item order.

    Raises:
        ValueError: If not ten answers in 1..5.
    """
    if len(answers) != 10 or any(not 1 <= a <= 5 for a in answers):
        raise ValueError("SUS needs ten answers between 1 and 5")
    return [a - 1 if (i + 1) in ODD_ITEMS else 5 - a for i, a in enumerate(answers)]


def score_sus(answers: Sequence[int]) -> SusScore:
    """Score one SUS response set.

    Args:
        answers: Ten integers from 1 to 5.

    Returns:
        SUS (0 to 100), learnability (items 4 and 10) and usability (other eight).
    """
    c = contributions(answers)
    learn = 12.5 * (c[3] + c[9])
    usab = 3.125 * (sum(c) - c[3] - c[9])
    return SusScore(sus=2.5 * sum(c), learnability=learn, usability=usab)


def share_above(scores: Sequence[float], benchmark: float) -> float | None:
    """Return the share of scores strictly above ``benchmark`` (None if empty)."""
    if not scores:
        return None
    return sum(1 for s in scores if s > benchmark) / len(scores)
