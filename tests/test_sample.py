"""Sample data determinism and promises."""

import statistics
from pathlib import Path

from usability_score.cli import main
from usability_score.io import load_sus, load_tlx
from usability_score.sample import write_sample


def test_deterministic(tmp_path: Path) -> None:
    a, b = tmp_path / "a", tmp_path / "b"
    write_sample(a, 42)
    write_sample(b, 42)
    for name in ("sus.csv", "tlx.csv"):
        assert (a / name).read_bytes() == (b / name).read_bytes()
        assert b"\r" not in (a / name).read_bytes()


def test_different_seed_differs(tmp_path: Path) -> None:
    write_sample(tmp_path / "a", 1)
    write_sample(tmp_path / "b", 2)
    assert (tmp_path / "a" / "sus.csv").read_bytes() != (tmp_path / "b" / "sus.csv").read_bytes()


def test_promises(tmp_path: Path) -> None:
    write_sample(tmp_path, 42)
    sus = load_sus(tmp_path / "sus.csv")
    tlx = load_tlx(tmp_path / "tlx.csv")
    assert len(sus) == len(tlx) == 24
    assert [e.participant for e in sus][:2] == ["p01", "p02"]
    mean = {g: statistics.fmean(e.sus for e in sus if e.group == g) for g in ("design_a", "design_b")}
    assert mean["design_b"] - mean["design_a"] >= 10
    raw = {g: statistics.fmean(e.raw for e in tlx if e.group == g) for g in ("design_a", "design_b")}
    assert raw["design_b"] < raw["design_a"]


def test_cli_sample(tmp_path: Path) -> None:
    assert main(["sample", "--out", str(tmp_path / "out")]) == 0
    assert (tmp_path / "out" / "sus.csv").exists()
