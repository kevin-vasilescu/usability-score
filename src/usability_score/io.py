"""CSV loading and validation with CSV line numbers (header is line 1)."""

from __future__ import annotations

import csv
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

from .sus import score_sus
from .tlx import SCALES, WEIGHT_TOTAL, raw_tlx, weighted_tlx

SUS_COLUMNS = tuple(f"q{i}" for i in range(1, 11))
WEIGHT_COLUMNS = tuple(f"w_{s}" for s in SCALES)
_INT_1_5 = re.compile(r"^[1-5]$")
_INT = re.compile(r"^\d+$")


class DataError(Exception):
    """Raised when an input file cannot be used; carries every problem found."""

    def __init__(self, problems: list[str]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


@dataclass(frozen=True)
class SusEntry:
    """One validated SUS row."""

    participant: str
    group: str
    sus: float
    usability: float
    learnability: float


@dataclass(frozen=True)
class TlxEntry:
    """One validated NASA-TLX row."""

    participant: str
    group: str
    ratings: tuple[float, ...]
    raw: float
    weighted: float | None


@dataclass
class _Table:
    header: list[str]
    rows: list[tuple[int, dict[str, str]]] = field(default_factory=list)


def _read(path: Path) -> _Table:
    try:
        text = path.read_text(encoding="utf-8-sig")
    except FileNotFoundError as exc:
        raise DataError([f"{path}: file not found"]) from exc
    except UnicodeDecodeError as exc:
        raise DataError([f"{path}: not valid UTF-8"]) from exc
    except OSError as exc:
        raise DataError([f"{path}: cannot be read ({exc.strerror})"]) from exc
    reader = csv.reader(text.splitlines())
    table: _Table | None = None
    for raw in reader:
        if not any(cell.strip() for cell in raw):
            continue
        if table is None:
            table = _Table(header=[c.strip() for c in raw])
            continue
        cells = [c.strip() for c in raw] + [""] * (len(table.header) - len(raw))
        table.rows.append((reader.line_num, dict(zip(table.header, cells, strict=False))))
    if table is None:
        raise DataError([f"{path}: file is empty"])
    return table


def _check_columns(table: _Table, required: tuple[str, ...]) -> list[str]:
    missing = [c for c in ("participant", *required) if c not in table.header]
    return [f"missing columns: {', '.join(missing)}"] if missing else []


def _participants(table: _Table, problems: list[str]) -> None:
    seen: dict[str, int] = {}
    for line, row in table.rows:
        name = row.get("participant", "")
        if not name:
            problems.append(f"line {line}: participant is empty")
        elif name in seen:
            problems.append(
                f"line {line}: duplicate participant {name!r} (first on line {seen[name]})"
            )
        else:
            seen[name] = line


def load_sus(path: Path) -> list[SusEntry]:
    """Load and validate a SUS CSV file.

    Raises:
        DataError: With every problem found, each naming its CSV line.
    """
    table = _read(path)
    problems = _check_columns(table, SUS_COLUMNS)
    if problems:
        raise DataError(problems)
    _participants(table, problems)
    entries: list[SusEntry] = []
    for line, row in table.rows:
        bad = [c for c in SUS_COLUMNS if not _INT_1_5.match(row[c])]
        for col in bad:
            problems.append(f"line {line}: {col} must be an integer 1 to 5, got {row[col]!r}")
        if not bad and row["participant"]:
            score = score_sus([int(row[c]) for c in SUS_COLUMNS])
            entries.append(
                SusEntry(
                    row["participant"],
                    row.get("group", ""),
                    score.sus,
                    score.usability,
                    score.learnability,
                )
            )
    if problems:
        raise DataError(problems)
    return entries


def _number(text: str) -> float | None:
    try:
        value = float(text)
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def load_tlx(path: Path) -> list[TlxEntry]:
    """Load and validate a NASA-TLX CSV file.

    Raises:
        DataError: With every problem found, each naming its CSV line.
    """
    table = _read(path)
    problems = _check_columns(table, SCALES)
    if problems:
        raise DataError(problems)
    has_weight_cols = [c for c in WEIGHT_COLUMNS if c in table.header]
    if has_weight_cols and len(has_weight_cols) != 6:
        absent = [c for c in WEIGHT_COLUMNS if c not in table.header]
        raise DataError([f"weights need all six columns; missing: {', '.join(absent)}"])
    _participants(table, problems)
    with_weights = [
        any(row[c] for c in has_weight_cols) for _, row in table.rows
    ] if has_weight_cols else []
    if with_weights and any(with_weights) and not all(with_weights):
        for (line, _), present in zip(table.rows, with_weights, strict=True):
            if not present:
                problems.append(f"line {line}: weights missing but present on other rows")
    expect_weights = bool(with_weights) and all(with_weights)
    entries: list[TlxEntry] = []
    for line, row in table.rows:
        ratings: list[float] = []
        for col in SCALES:
            value = _number(row[col])
            if value is None or not 0 <= value <= 100:
                problems.append(f"line {line}: {col} must be a number 0 to 100, got {row[col]!r}")
            else:
                ratings.append(value)
        weights: list[int] = []
        if expect_weights:
            for col in WEIGHT_COLUMNS:
                if _INT.match(row[col]) and int(row[col]) <= 5:
                    weights.append(int(row[col]))
                else:
                    problems.append(f"line {line}: {col} must be an integer 0 to 5, got {row[col]!r}")
            if len(weights) == 6 and sum(weights) != WEIGHT_TOTAL:
                problems.append(f"line {line}: weights sum to {sum(weights)}, expected {WEIGHT_TOTAL}")
        if len(ratings) == 6 and row["participant"] and (not expect_weights or len(weights) == 6):
            weighted = weighted_tlx(ratings, weights) if weights else None
            entries.append(
                TlxEntry(row["participant"], row.get("group", ""), tuple(ratings), raw_tlx(ratings), weighted)
            )
    if problems:
        raise DataError(problems)
    return entries
