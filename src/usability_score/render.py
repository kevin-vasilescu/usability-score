"""Render result documents as text, Markdown, JSON or self-contained HTML."""

from __future__ import annotations

import json
import re
from html import escape
from typing import Any

FORMATS = ("text", "md", "json", "html")


def _round(value: Any) -> Any:
    if isinstance(value, float):
        return round(value, 4)
    if isinstance(value, dict):
        return {k: _round(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_round(v) for v in value]
    return value


def _fmt(value: Any) -> str:
    if value is None:
        return "n/a"
    if isinstance(value, float):
        return f"{value:.4f}".rstrip("0").rstrip(".")
    return str(value)


def to_json(result: dict[str, Any]) -> str:
    """Serialize with sorted keys and scores rounded to 4 decimals."""
    return json.dumps(_round(result), indent=2, sort_keys=True) + "\n"


def to_text(result: dict[str, Any]) -> str:
    """Plain-English summary: headline, group lines and warnings."""
    lines = [result["headline"], *result["group_lines"]]
    lines += [f"Warning: {w}" for w in result["warnings"]]
    return "\n".join(lines) + "\n"


def _summary_columns(result: dict[str, Any]) -> list[tuple[str, str]]:
    cols = [("n", "n"), ("mean", "mean"), ("median", "median"), ("sd", "sd"), ("min", "min"), ("max", "max")]
    if result["kind"] == "sus":
        cols += [
            ("mean_usability", "usability"),
            ("mean_learnability", "learnability"),
            ("share_above_benchmark", "share above benchmark"),
        ]
    cols += [("ci_lower", "CI lower"), ("ci_upper", "CI upper")]
    return cols


def _summary_rows(result: dict[str, Any]) -> tuple[list[str], list[list[str]]]:
    cols = _summary_columns(result)
    header = ["group"] + [label for _, label in cols]
    rows = [[name] + [_fmt(s[key]) for key, _ in cols] for name, s in result["summaries"].items()]
    if result["kind"] == "tlx" and "weighted" in result["summaries"]["all"]:
        header += ["weighted mean", *(f"{k} mean" for k in result["summaries"]["all"]["subscales"])]
        for row, s in zip(rows, result["summaries"].values(), strict=True):
            row += [_fmt(s["weighted"]["mean"]), *(_fmt(v) for v in s["subscales"].values())]
    elif result["kind"] == "tlx":
        header += [f"{k} mean" for k in result["summaries"]["all"]["subscales"]]
        for row, s in zip(rows, result["summaries"].values(), strict=True):
            row += [_fmt(v) for v in s["subscales"].values()]
    return header, rows


def _participant_rows(result: dict[str, Any]) -> tuple[list[str], list[list[str]]]:
    keys = list(result["participants"][0])
    return keys, [[_fmt(p[k]) for k in keys] for p in result["participants"]]


def to_markdown(result: dict[str, Any]) -> str:
    """Markdown report with summary, per-participant table and assumptions."""
    title = "SUS report" if result["kind"] == "sus" else "NASA-TLX report"
    out = [f"# {title}", "", result["headline"], ""]
    out += [f"- Warning: {w}" for w in result["warnings"]]
    for heading, (header, rows) in (
        ("Summary", _summary_rows(result)),
        ("Participants", _participant_rows(result)),
    ):
        out += ["", f"## {heading}", "", "| " + " | ".join(header) + " |"]
        out.append("|" + "---|" * len(header))
        out += ["| " + " | ".join(r) + " |" for r in rows]
    out += ["", "## Assumptions", "", result["assumptions"], ""]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out))


def _svg_bars(result: dict[str, Any]) -> str:
    key = "sus" if result["kind"] == "sus" else "raw"
    people = result["participants"]
    width, row_h, left = 640, 22, 90
    height = row_h * len(people) + 40
    scale = (width - left - 20) / 100
    parts = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="Score per participant">']
    for i, p in enumerate(people):
        y = 10 + i * row_h
        bar = p[key] * scale
        parts.append(f'<text x="{left - 6}" y="{y + 14}" text-anchor="end" class="t">{escape(p["participant"])}</text>')
        parts.append(f'<rect x="{left}" y="{y + 2}" width="{bar:.2f}" height="{row_h - 6}" class="bar"/>')
        parts.append(f'<text x="{left + bar + 4:.2f}" y="{y + 14}" class="t">{p[key]:.1f}</text>')
    if result["kind"] == "sus":
        x = left + result["benchmark"] * scale
        parts.append(f'<line x1="{x:.2f}" y1="4" x2="{x:.2f}" y2="{height - 22}" class="bench"/>')
        parts.append(f'<text x="{x:.2f}" y="{height - 6}" text-anchor="middle" class="t">benchmark {result["benchmark"]:g}</text>')
    parts.append("</svg>")
    return "".join(parts)


def _svg_groups(result: dict[str, Any]) -> str:
    items = list(result["summaries"].items())
    width, row_h, left = 640, 34, 90
    height = row_h * len(items) + 30
    scale = (width - left - 20) / 100
    parts = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="Group means with confidence intervals">']
    for i, (name, s) in enumerate(items):
        y = 10 + i * row_h
        mid = y + 12
        x = left + s["mean"] * scale
        parts.append(f'<text x="{left - 6}" y="{mid + 4}" text-anchor="end" class="t">{escape(name)}</text>')
        if s["ci_lower"] is not None:
            lo, hi = left + s["ci_lower"] * scale, left + s["ci_upper"] * scale
            parts.append(f'<line x1="{lo:.2f}" y1="{mid}" x2="{hi:.2f}" y2="{mid}" class="whisker"/>')
            parts.append(f'<line x1="{lo:.2f}" y1="{mid - 6}" x2="{lo:.2f}" y2="{mid + 6}" class="whisker"/>')
            parts.append(f'<line x1="{hi:.2f}" y1="{mid - 6}" x2="{hi:.2f}" y2="{mid + 6}" class="whisker"/>')
        parts.append(f'<rect x="{x - 5:.2f}" y="{mid - 5}" width="10" height="10" class="mean"/>')
        parts.append(f'<text x="{x:.2f}" y="{mid - 9}" text-anchor="middle" class="t">{s["mean"]:.1f}</text>')
    parts.append("</svg>")
    return "".join(parts)


def _table(header: list[str], rows: list[list[str]]) -> str:
    head = "".join(f"<th scope=\"col\">{escape(h)}</th>" for h in header)
    body = "".join("<tr>" + "".join(f"<td>{escape(c)}</td>" for c in r) + "</tr>" for r in rows)
    return f"<div class=\"scroll\"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>"


CSS = """
:root{--bg:#fff;--fg:#1a1a1a;--line:#bbb;--accent:#0b5cad}
@media (prefers-color-scheme:dark){:root{--bg:#161616;--fg:#eee;--line:#555;--accent:#6cb4ff}}
body{font-family:system-ui,sans-serif;background:var(--bg);color:var(--fg);margin:0 auto;padding:1rem;max-width:60rem;line-height:1.5}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%}
th,td{border:1px solid var(--line);padding:.3rem .6rem;text-align:left}
svg{width:100%;height:auto}.t{fill:var(--fg);font-size:12px}
.bar{fill:var(--accent)}.bench{stroke:var(--fg);stroke-width:2;stroke-dasharray:6 4}
.whisker{stroke:var(--fg);stroke-width:2}.mean{fill:var(--accent);stroke:var(--fg);stroke-width:2}
@media print{body{max-width:none}}
"""


def to_html(result: dict[str, Any]) -> str:
    """Self-contained HTML report: inline CSS, inline SVG, no scripts, no external requests."""
    title = "SUS report" if result["kind"] == "sus" else "NASA-TLX report"
    sh, sr = _summary_rows(result)
    ph, pr = _participant_rows(result)
    warn = "".join(f"<li>{escape(w)}</li>" for w in result["warnings"])
    warn_block = f"<h2>Warnings</h2><ul>{warn}</ul>" if warn else ""
    return (
        f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{title}</title><style>{CSS}</style></head><body>"
        f"<h1>{title}</h1><p>{escape(result['headline'])}</p>{warn_block}"
        f"<h2>Group means with confidence intervals</h2>{_svg_groups(result)}"
        f"<h2>Summary</h2>{_table(sh, sr)}"
        f"<h2>Score per participant</h2>{_svg_bars(result)}"
        f"<h2>Participants</h2>{_table(ph, pr)}"
        f"<h2>Assumptions</h2><p>{escape(result['assumptions'])}</p>"
        "</body></html>\n"
    )


def render(result: dict[str, Any], fmt: str) -> str:
    """Render ``result`` in one of ``FORMATS``."""
    return {"text": to_text, "md": to_markdown, "json": to_json, "html": to_html}[fmt](result)
