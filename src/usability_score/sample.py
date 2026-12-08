"""Deterministic synthetic sample data (illustrative, never empirical)."""

from __future__ import annotations

import random
from itertools import combinations
from pathlib import Path

from .io import SUS_COLUMNS, WEIGHT_COLUMNS
from .tlx import SCALES


def _clip01(x: float) -> float:
    return max(0.0, min(1.0, x))


def sample_sus(rng: random.Random) -> str:
    """Return sus.csv text for 24 participants (design_b higher)."""
    lines = ["participant,group," + ",".join(SUS_COLUMNS)]
    for i in range(24):
        design_b = i >= 12
        latent = (0.62 if design_b else 0.30) + 0.30 * rng.random()
        answers = []
        for item in range(1, 11):
            positive = 1 + round(4 * _clip01(latent + (rng.random() - 0.5) * 0.3))
            answers.append(positive if item % 2 == 1 else 6 - positive)
        group = "design_b" if design_b else "design_a"
        lines.append(f"p{i + 1:02d},{group}," + ",".join(map(str, answers)))
    return "\n".join(lines) + "\n"


def sample_tlx(rng: random.Random) -> str:
    """Return tlx.csv text for 24 participants (design_b lower workload)."""
    lines = ["participant,group," + ",".join(SCALES) + "," + ",".join(WEIGHT_COLUMNS)]
    for i in range(24):
        design_b = i >= 12
        base = (0.30 if design_b else 0.60) + 0.15 * rng.random()
        ratings = [round(100 * _clip01(base + (rng.random() - 0.5) * 0.3)) for _ in SCALES]
        wins = [0] * 6
        for a, b in combinations(range(6), 2):
            if rng.random() < 0.5 + (ratings[a] - ratings[b]) / 400:
                wins[a] += 1
            else:
                wins[b] += 1
        group = "design_b" if design_b else "design_a"
        lines.append(f"p{i + 1:02d},{group}," + ",".join(map(str, ratings + wins)))
    return "\n".join(lines) + "\n"


def write_sample(out: Path, seed: int) -> list[Path]:
    """Write sus.csv and tlx.csv into ``out`` (created if needed)."""
    rng = random.Random(seed)
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, text in (("sus.csv", sample_sus(rng)), ("tlx.csv", sample_tlx(rng))):
        path = out / name
        path.write_bytes(text.encode("utf-8"))
        paths.append(path)
    return paths
