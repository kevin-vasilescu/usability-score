"""Regenerate golden files (run through ``make golden``)."""

from pathlib import Path

from usability_score.analysis import sus_result, tlx_result
from usability_score.io import load_sus, load_tlx
from usability_score.render import to_json, to_markdown

HERE = Path(__file__).parent
SMALL = HERE / "fixtures" / "small"
GOLDEN = HERE / "golden"


def outputs() -> dict[str, str]:
    """Return golden file name to content for both fixtures."""
    sus = sus_result(load_sus(SMALL / "sus.csv"), 68, 0.95)
    tlx = tlx_result(load_tlx(SMALL / "tlx.csv"), 0.95)
    return {
        "sus.md": to_markdown(sus),
        "sus.json": to_json(sus),
        "tlx.md": to_markdown(tlx),
        "tlx.json": to_json(tlx),
    }


if __name__ == "__main__":
    GOLDEN.mkdir(exist_ok=True)
    for name, text in outputs().items():
        (GOLDEN / name).write_bytes(text.encode("utf-8"))
