"""Loading and validation errors with CSV line numbers."""

from pathlib import Path

import pytest

from usability_score.io import DataError, load_sus, load_tlx

SUS_HEAD = "participant,q1,q2,q3,q4,q5,q6,q7,q8,q9,q10\n"
TLX_HEAD = "participant,mental,physical,temporal,performance,effort,frustration"
W_HEAD = ",w_mental,w_physical,w_temporal,w_performance,w_effort,w_frustration"


def _write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "f.csv"
    path.write_bytes(text.encode("utf-8"))
    return path


def _problems(func, path: Path) -> list[str]:  # type: ignore[no-untyped-def]
    with pytest.raises(DataError) as info:
        func(path)
    return list(info.value.problems)


@pytest.mark.parametrize("bad", ["0", "6", "3.5", ""])
def test_sus_bad_response(tmp_path: Path, bad: str) -> None:
    path = _write(tmp_path, SUS_HEAD + f"p1,{bad},2,4,2,4,2,4,2,4,2\n")
    assert any(p.startswith("line 2: q1") for p in _problems(load_sus, path))


def test_sus_duplicate_and_empty_participant(tmp_path: Path) -> None:
    row = ",".join(["3"] * 10)
    path = _write(tmp_path, SUS_HEAD + f"p1,{row}\np1,{row}\n,{row}\n")
    problems = _problems(load_sus, path)
    assert any("line 3: duplicate participant" in p for p in problems)
    assert any("line 4: participant is empty" in p for p in problems)


def test_bom_and_crlf(tmp_path: Path) -> None:
    text = "\ufeff" + (SUS_HEAD + "p1," + ",".join(["3"] * 10) + "\n").replace("\n", "\r\n")
    assert load_sus(_write(tmp_path, text))[0].sus == 50


def test_file_problems(tmp_path: Path) -> None:
    assert "file is empty" in _problems(load_sus, _write(tmp_path, ""))[0]
    assert "missing columns" in _problems(load_sus, _write(tmp_path, "participant,q1\np1,3\n"))[0]
    bad = tmp_path / "bin.csv"
    bad.write_bytes(b"\xff\xfe\x00bad")
    assert "UTF-8" in _problems(load_sus, bad)[0]
    assert "not found" in _problems(load_sus, tmp_path / "nope.csv")[0]


def test_optional_group(tmp_path: Path) -> None:
    text = "participant,group," + SUS_HEAD.split(",", 1)[1] + "p1,a," + ",".join(["3"] * 10) + "\n"
    assert load_sus(_write(tmp_path, text))[0].group == "a"


def test_tlx_rating_range(tmp_path: Path) -> None:
    path = _write(tmp_path, TLX_HEAD + "\np1,101,0,0,0,0,0\np2,abc,0,0,0,0,0\n")
    problems = _problems(load_tlx, path)
    assert any(p.startswith("line 2: mental") for p in problems)
    assert any(p.startswith("line 3: mental") for p in problems)


def test_tlx_weights_sum(tmp_path: Path) -> None:
    path = _write(tmp_path, TLX_HEAD + W_HEAD + "\np1,1,1,1,1,1,1,5,0,3,2,3,1\n")
    assert "weights sum to 14" in _problems(load_tlx, path)[0]


def test_tlx_weight_out_of_range(tmp_path: Path) -> None:
    path = _write(tmp_path, TLX_HEAD + W_HEAD + "\np1,1,1,1,1,1,1,6,0,3,2,3,1\n")
    assert "w_mental" in _problems(load_tlx, path)[0]


def test_tlx_partial_weights(tmp_path: Path) -> None:
    path = _write(tmp_path, TLX_HEAD + W_HEAD + "\np1,1,1,1,1,1,1,5,0,3,2,4,1\np2,1,1,1,1,1,1,,,,,,\n")
    assert "line 3: weights missing" in _problems(load_tlx, path)[0]


def test_tlx_missing_weight_columns(tmp_path: Path) -> None:
    path = _write(tmp_path, TLX_HEAD + ",w_mental\np1,1,1,1,1,1,1,15\n")
    assert "missing" in _problems(load_tlx, path)[0]


def test_tlx_without_weights(tmp_path: Path) -> None:
    entries = load_tlx(_write(tmp_path, TLX_HEAD + "\np1,10,20,30,40,50,60\n"))
    assert entries[0].weighted is None
    assert entries[0].raw == 35
