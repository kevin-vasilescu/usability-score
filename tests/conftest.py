"""Shared fixtures."""

from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures" / "small"


@pytest.fixture
def sus_csv() -> Path:
    """Example 2 fixture."""
    return FIXTURES / "sus.csv"


@pytest.fixture
def tlx_csv() -> Path:
    """Example 4 fixture."""
    return FIXTURES / "tlx.csv"
