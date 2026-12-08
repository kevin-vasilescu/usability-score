# usability-score

Score SUS and NASA-TLX questionnaires correctly, with confidence intervals and a shareable report, in one command.

[![CI](https://github.com/kevin-vasilescu/usability-score/actions/workflows/ci.yml/badge.svg)](https://github.com/kevin-vasilescu/usability-score/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python versions](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue)

## Why this exists

SUS reverse-coding and NASA-TLX weighting are easy to get wrong in a spreadsheet, and small usability
samples need intervals, not just a mean. `usescore` does the scoring, the t-based confidence interval and
the report in one command, with no runtime dependencies.

Live demo: [sample SUS report](https://kevin-vasilescu.github.io/usability-score/demo/) (needs GitHub Pages enabled for the `/docs` folder).

## Install

```bash
pip install git+https://github.com/kevin-vasilescu/usability-score.git
```

## 60-second quickstart

Output below was captured from real runs on synthetic sample data (seed 42).

```console
$ usescore sample --out examples
wrote examples/sus.csv
wrote examples/tlx.csv
$ usescore validate examples/sus.csv --kind sus
examples/sus.csv: 24 rows valid
$ usescore validate examples/tlx.csv --kind tlx
examples/tlx.csv: 24 rows valid
$ usescore sus examples/sus.csv
24 participants. Mean SUS 61.0 (95% CI 52.2 to 69.9), median 60.0. 29.2% scored above the 68 benchmark.
design_a: n=12, mean 43.5 (95% CI 37.1 to 49.9), median 41.2
design_b: n=12, mean 78.5 (95% CI 70.6 to 86.5), median 80.0
$ usescore tlx examples/tlx.csv
24 participants. Mean raw TLX 53.1 (95% CI 45.5 to 60.7), mean weighted TLX 53.2, median 50.8.
design_a: n=12, mean raw 69.8 (95% CI 65.9 to 73.7)
design_b: n=12, mean raw 36.5 (95% CI 32.8 to 40.1)
```

Write a report with `--format md|json|html --out PATH`. A Markdown excerpt (`examples/sus_report.md`):

```markdown
# SUS report

24 participants. Mean SUS 61.0 (95% CI 52.2 to 69.9), median 60.0. 29.2% scored above the 68 benchmark.

## Summary

| group | n | mean | median | sd | min | max | usability | learnability | share above benchmark | CI lower | CI upper |
|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 24 | 61.0417 | 60 | 21.032 | 27.5 | 92.5 | 60.9375 | 61.4583 | 0.2917 | 52.1606 | 69.9227 |
| design_a | 12 | 43.5417 | 41.25 | 10.0825 | 27.5 | 60 | 42.4479 | 47.9167 | 0 | 37.1355 | 49.9478 |
| design_b | 12 | 78.5417 | 80 | 12.4526 | 60 | 92.5 | 79.4271 | 75 | 0.5833 | 70.6297 | 86.4536 |
```

## CSV formats

`sus.csv`: `participant` (unique), optional `group`, then `q1` to `q10` as integers 1 to 5.

`tlx.csv`: `participant` (unique), optional `group`, `mental`, `physical`, `temporal`, `performance`, `effort`,
`frustration` (0 to 100; higher is more workload, and for performance 0 is perfect), and optionally the weights
`w_mental`, `w_physical`, `w_temporal`, `w_performance`, `w_effort`, `w_frustration` (integers 0 to 5 summing to 15).
Weights are all-or-nothing across rows. Files are read as UTF-8 and tolerate a BOM and CRLF line endings.

## Gate a CI pipeline on a score

```bash
usescore sus results/sus.csv --fail-below 70
```

The report prints first. The exit code is 3 when the overall mean (or, with groups, any group mean) is below the
score. On the sample data, `--fail-below 101` exits with code 3.

## How to read the scores

- SUS runs from 0 to 100 in steps of 2.5. Higher means better perceived usability. Learnability uses items 4 and 10; usability uses the other eight.
- The 68 benchmark is a rough convention for an average score, not a pass mark.
- The confidence interval shows where the true mean plausibly lies. Few participants give a very wide interval.
- Raw TLX is the mean of six ratings. Weighted TLX scales each rating by how often the participant chose it in 15 pairwise comparisons. Lower means less workload.

## Python API

```python
from pathlib import Path

from usability_score.analysis import sus_result
from usability_score.io import load_sus
from usability_score.stats import mean_ci
from usability_score.sus import score_sus

print(score_sus([4, 2, 5, 1, 4, 2, 5, 2, 4, 1]).sus)  # 85.0
print(mean_ci([2, 4, 6, 8], 0.95))  # (mean, sd, lower, upper)
result = sus_result(load_sus(Path("sus.csv")), benchmark=68, confidence=0.95)
print(result["headline"])
```

## Command reference

| Command | Purpose |
|---|---|
| `usescore sus FILE [--benchmark 68] [--confidence 0.95] [--format text\|md\|json\|html] [--out PATH] [--fail-below SCORE]` | Score SUS |
| `usescore tlx FILE [--confidence 0.95] [--format text\|md\|json\|html] [--out PATH]` | Score NASA-TLX |
| `usescore validate FILE --kind sus\|tlx` | Validate a file, naming CSV line numbers |
| `usescore sample [--seed 42] --out DIR` | Write synthetic `sus.csv` and `tlx.csv` |
| `usescore --version` | Print the version |

Exit codes: 0 success, 1 data or validation error, 2 usage error, 3 below the `--fail-below` threshold.

## Limitations

- SUS measures overall perceived usability. It does not say what to fix.
- The 68 benchmark is a rough convention, not a pass mark.
- The t interval assumes roughly normal scores and is very wide for small samples.
- SUS and TLX answers are ordinal, so means are a convention.
- Weighted TLX needs the real 15-comparison pairwise procedure.
- Scores are only comparable when the questionnaire wording matches.
- Sample data is synthetic and illustrative, not empirical.

## Responsible use

Use participant codes, never names. Handle real data under your study's consent rules and do not commit it to a public repository. The tool makes no network requests and sends no telemetry.

## Development

```bash
pip install -e ".[dev]"
make test
make lint
make golden   # regenerate golden files, then review the diff
```

See [docs/formulas.md](docs/formulas.md) and [docs/decisions.md](docs/decisions.md). Licensed under the MIT License.
