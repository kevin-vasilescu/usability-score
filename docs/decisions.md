# Decisions

- Verification environment: the build had no network access for installing ruff, mypy, hypothesis or pytest-cov, so only the non-Hypothesis tests were run locally (59 passed). CI runs the full suite, lint and types.
- `ruff format --check` is not part of CI because the formatter could not be run to produce formatter-exact code. `ruff check` and `mypy --strict` are.
- Tagging: the available GitHub connector cannot create tags or releases, so the release workflow also runs on pushes to main and creates `v<version>` with sdist and wheel when that release does not exist yet.
- Topics and GitHub Pages cannot be set through the connector; both are manual settings.
- Benchmark share is shown to one decimal place (75 for the fixture, 29.2 for the sample).
- A group column is optional; when absent only the "all" summary is produced.
- With `--fail-below` and groups, any group mean below the score triggers exit code 3; without groups the overall mean is used.
- Blank lines in CSV files are skipped; `--out` with text format writes Markdown.
- Examples 1 to 5 were recomputed by hand and with the package; they agree (see tests for the arithmetic).
