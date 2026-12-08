"""Golden output tests; regenerate only with ``make golden``."""

import pytest

from tests.regen_golden import GOLDEN, outputs


@pytest.mark.parametrize("name", ["sus.md", "sus.json", "tlx.md", "tlx.json"])
def test_golden(name: str) -> None:
    assert (GOLDEN / name).read_bytes().decode("utf-8") == outputs()[name]
