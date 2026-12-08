"""Summaries and result documents shared by every report format."""

from __future__ import annotations

import statistics
from collections.abc import Sequence
from typing import Any

from .io import SusEntry, TlxEntry
from .stats import clip, mean_ci
from .sus import share_above
from .tlx import SCALES

SMALL_N = 8
NOTE = (
    "Assumptions: confidence intervals use the Student t distribution and assume roughly "
    "normal scores; they are very wide for small samples. Questionnaire answers are ordinal, "
    "so means are a convention. Intervals are clipped to the 0 to 100 scale for display."
)


def _percent(confidence: float) -> str:
    return f"{confidence * 100:g}%"


def describe(values: Sequence[float], confidence: float) -> dict[str, Any]:
    """Return n, mean, median, sd, min, max and the clipped and raw t interval."""
    ci = mean_ci(values, confidence)
    return {
        "n": len(values),
        "mean": statistics.fmean(values),
        "median": statistics.median(values),
        "sd": ci[1] if ci else None,
        "min": min(values),
        "max": max(values),
        "ci_lower": clip(ci[2]) if ci else None,
        "ci_upper": clip(ci[3]) if ci else None,
        "ci_lower_unclipped": ci[2] if ci else None,
        "ci_upper_unclipped": ci[3] if ci else None,
    }


def _groups(entries: Sequence[Any]) -> dict[str, list[Any]]:
    groups: dict[str, list[Any]] = {"all": list(entries)}
    names = sorted({e.group for e in entries if e.group})
    for name in names:
        groups[name] = [e for e in entries if e.group == name]
    return groups


def _warnings(n: int) -> list[str]:
    return [f"n = {n} is below {SMALL_N}: intervals are very wide"] if n < SMALL_N else []


def _ci_text(summary: dict[str, Any], confidence: float) -> str:
    if summary["ci_lower"] is None:
        return ""
    return f" ({_percent(confidence)} CI {summary['ci_lower']:.1f} to {summary['ci_upper']:.1f})"


def sus_result(entries: Sequence[SusEntry], benchmark: float, confidence: float) -> dict[str, Any]:
    """Build the SUS result document."""
    summaries: dict[str, dict[str, Any]] = {}
    for name, rows in _groups(entries).items():
        scores = [e.sus for e in rows]
        summary = describe(scores, confidence)
        summary["mean_usability"] = statistics.fmean(e.usability for e in rows)
        summary["mean_learnability"] = statistics.fmean(e.learnability for e in rows)
        summary["share_above_benchmark"] = share_above(scores, benchmark)
        summaries[name] = summary
    overall = summaries["all"]
    headline = (
        f"{overall['n']} participants. Mean SUS {overall['mean']:.1f}"
        f"{_ci_text(overall, confidence)}, median {overall['median']:.1f}. "
        f"{round(overall['share_above_benchmark'] * 100, 1):g}% scored above the {benchmark:g} benchmark."
    )
    return {
        "kind": "sus",
        "benchmark": benchmark,
        "confidence": confidence,
        "headline": headline,
        "group_lines": [
            f"{n}: n={s['n']}, mean {s['mean']:.1f}{_ci_text(s, confidence)}, median {s['median']:.1f}"
            for n, s in summaries.items()
            if n != "all"
        ],
        "warnings": _warnings(overall["n"]),
        "summaries": summaries,
        "participants": [
            {
                "participant": e.participant,
                "group": e.group,
                "sus": e.sus,
                "usability": e.usability,
                "learnability": e.learnability,
            }
            for e in entries
        ],
        "assumptions": NOTE
        + f" The {benchmark:g} benchmark is a rough convention, not a pass mark.",
    }


def tlx_result(entries: Sequence[TlxEntry], confidence: float) -> dict[str, Any]:
    """Build the NASA-TLX result document."""
    weighted = all(e.weighted is not None for e in entries)
    summaries: dict[str, dict[str, Any]] = {}
    for name, rows in _groups(entries).items():
        summary = describe([e.raw for e in rows], confidence)
        if weighted:
            wsum = describe([e.weighted for e in rows if e.weighted is not None], confidence)
            summary["weighted"] = wsum
        summary["subscales"] = {
            s: statistics.fmean(e.ratings[i] for e in rows) for i, s in enumerate(SCALES)
        }
        summaries[name] = summary
    overall = summaries["all"]
    headline = f"{overall['n']} participants. Mean raw TLX {overall['mean']:.1f}" + _ci_text(
        overall, confidence
    )
    if weighted:
        headline += f", mean weighted TLX {overall['weighted']['mean']:.1f}"
    headline += f", median {overall['median']:.1f}."
    return {
        "kind": "tlx",
        "confidence": confidence,
        "headline": headline,
        "group_lines": [
            f"{n}: n={s['n']}, mean raw {s['mean']:.1f}{_ci_text(s, confidence)}"
            for n, s in summaries.items()
            if n != "all"
        ],
        "warnings": _warnings(overall["n"]),
        "summaries": summaries,
        "participants": [
            {
                "participant": e.participant,
                "group": e.group,
                "raw": e.raw,
                "weighted": e.weighted,
            }
            for e in entries
        ],
        "assumptions": NOTE + " Higher means more workload on every scale; for performance, 0 is perfect.",
    }
