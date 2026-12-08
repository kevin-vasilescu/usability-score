# Contributing

1. Create a virtual environment and run `pip install -e ".[dev]"`.
2. Run `make test` and `make lint` before opening a pull request.
3. Add tests with hand-calculated expectations for every behaviour change.
4. Regenerate golden files only with `make golden` and review the diff.
5. Use Conventional Commit messages such as `feat(sus): ...` or `fix(io): ...`.

The package has no runtime dependencies. Keep it that way.
