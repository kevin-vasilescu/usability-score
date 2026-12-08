"""Summaries, reports and CLI against the worked examples."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from usability_score.analysis import sus_result, tlx_result
from usability_score.cli import main
from usability_score.io import load_sus, load_tlx
from usability_score.render import to_html, to_json, to_markdown, to_text


def test_sus_summary(sus_csv: Path) -> None:
    # scores 75, 85, 50, 100: mean 77.5, median (75+85)/2 = 80, share above 68 = 3/4
    s = sus_result(load_sus(sus_csv), 68, 0.95)["summaries"]["all"]
    assert (s["n"], s["mean"], s["median"], s["min"], s["max"]) == (4, 77.5, 80.0, 50, 100)
    assert s["sd"] == pytest.approx(21.0159, abs=1e-3)
    assert s["mean_usability"] == pytest.approx(76.5625)
    assert s["mean_learnability"] == pytest.approx(81.25)
    assert s["share_above_benchmark"] == 0.75
    assert s["ci_lower"] == pytest.approx(44.059, abs=1e-3)
    assert s["ci_upper"] == 100.0
    assert s["ci_upper_unclipped"] == pytest.approx(110.941, abs=1e-3)


def test_sus_headline_and_warning(sus_csv: Path) -> None:
    result = sus_result(load_sus(sus_csv), 68, 0.95)
    assert result["headline"] == (
        "4 participants. Mean SUS 77.5 (95% CI 44.1 to 100.0), median 80.0. "
        "75% scored above the 68 benchmark."
    )
    assert "intervals are very wide" in result["warnings"][0]


def test_tlx_summary(tlx_csv: Path) -> None:
    # raw (53.3333 + 28.3333) / 2 = 40.8333; weighted (65.3333 + 34) / 2 = 49.6667
    s = tlx_result(load_tlx(tlx_csv), 0.95)["summaries"]["all"]
    assert s["mean"] == pytest.approx(40.8333, abs=1e-4)
    assert s["weighted"]["mean"] == pytest.approx(49.6667, abs=1e-4)
    assert s["subscales"] == {
        "mental": 50, "physical": 15, "temporal": 50, "performance": 50, "effort": 50, "frustration": 30,
    }


def test_groups_and_reports(tmp_path: Path) -> None:
    head = "participant,group,q1,q2,q3,q4,q5,q6,q7,q8,q9,q10\n"
    best, worst = ",".join(["5", "1"] * 5), ",".join(["1", "5"] * 5)
    path = tmp_path / "g.csv"
    path.write_text(head + f"a,x,{best}\nb,x,{best}\nc,y,{worst}\nd,y,{worst}\n")
    result = sus_result(load_sus(path), 68, 0.9)
    assert list(result["summaries"]) == ["all", "x", "y"]
    assert result["summaries"]["x"]["mean"] == 100
    assert "x: n=2" in to_text(result)
    assert "| x |" in to_markdown(result)
    assert json.loads(to_json(result))["summaries"]["y"]["mean"] == 0
    assert "90% CI" in result["headline"]


def test_single_participant_has_no_interval(tmp_path: Path) -> None:
    path = tmp_path / "one.csv"
    path.write_text("participant,q1,q2,q3,q4,q5,q6,q7,q8,q9,q10\np1,3,3,3,3,3,3,3,3,3,3\n")
    result = sus_result(load_sus(path), 68, 0.95)
    assert result["summaries"]["all"]["ci_lower"] is None
    assert "CI" not in result["headline"]
    assert "n/a" in to_markdown(result)


def test_html_is_self_contained(sus_csv: Path, tlx_csv: Path) -> None:
    for result in (sus_result(load_sus(sus_csv), 68, 0.95), tlx_result(load_tlx(tlx_csv), 0.95)):
        page = to_html(result)
        for banned in ("http://", "https://", "<script", "xmlns", "<link"):
            assert banned not in page
        assert "<svg" in page and "<table>" in page


def test_tlx_without_weights_reports(tmp_path: Path) -> None:
    path = tmp_path / "t.csv"
    path.write_text("participant,mental,physical,temporal,performance,effort,frustration\np1,10,20,30,40,50,60\np2,20,30,40,50,60,70\n")
    result = tlx_result(load_tlx(path), 0.95)
    assert "weighted" not in result["headline"]
    assert "mental mean" in to_markdown(result)
    assert to_html(result).count("<svg") == 2


def test_cli_sus(sus_csv: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["sus", str(sus_csv)]) == 0
    out = capsys.readouterr().out
    assert "Mean SUS 77.5" in out and "median 80.0" in out and "75% scored above the 68" in out


def test_cli_fail_below(sus_csv: Path) -> None:
    assert main(["sus", str(sus_csv), "--fail-below", "80"]) == 3
    assert main(["sus", str(sus_csv), "--fail-below", "70"]) == 0


def test_cli_fail_below_uses_group_means(tmp_path: Path) -> None:
    head = "participant,group,q1,q2,q3,q4,q5,q6,q7,q8,q9,q10\n"
    best, worst = ",".join(["5", "1"] * 5), ",".join(["1", "5"] * 5)
    path = tmp_path / "g.csv"
    path.write_text(head + f"a,x,{best}\nb,y,{worst}\n")
    assert main(["sus", str(path), "--fail-below", "40"]) == 3


def test_cli_tlx(tlx_csv: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["tlx", str(tlx_csv)]) == 0
    out = capsys.readouterr().out
    assert "40.8" in out and "49.7" in out


def test_cli_out_files(sus_csv: Path, tmp_path: Path) -> None:
    for fmt, marker in (("md", "# SUS report"), ("json", '"kind": "sus"'), ("html", "<!DOCTYPE html>")):
        out = tmp_path / f"r.{fmt}"
        assert main(["sus", str(sus_csv), "--format", fmt, "--out", str(out)]) == 0
        data = out.read_bytes()
        assert marker in data.decode("utf-8") and b"\r" not in data


def test_cli_formats_to_stdout(sus_csv: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["sus", str(sus_csv), "--format", "json"]) == 0
    assert json.loads(capsys.readouterr().out)["kind"] == "sus"


def test_cli_validate(sus_csv: Path, tlx_csv: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["validate", str(sus_csv), "--kind", "sus"]) == 0
    assert main(["validate", str(tlx_csv), "--kind", "tlx"]) == 0
    assert "4 rows valid" in capsys.readouterr().out
    bad = tmp_path / "bad.csv"
    bad.write_text("participant,q1,q2,q3,q4,q5,q6,q7,q8,q9,q10\np1,0,3,3,3,3,3,3,3,3,3\n")
    assert main(["validate", str(bad), "--kind", "sus"]) == 1
    assert "line 2: q1" in capsys.readouterr().err


def test_cli_usage_errors(capsys: pytest.CaptureFixture[str]) -> None:
    assert main([]) == 2
    assert main(["sus", "x.csv", "--confidence", "1.5"]) == 2
    assert main(["bogus"]) == 2
    assert main(["--version"]) == 0
    assert "usescore 0.1.0" in capsys.readouterr().out


def test_cli_missing_file(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["sus", "does-not-exist.csv"]) == 1
    assert "file not found" in capsys.readouterr().err


def test_cli_subprocess(sus_csv: Path) -> None:
    done = subprocess.run(
        [sys.executable, "-m", "usability_score", "sus", str(sus_csv)], capture_output=True, text=True, check=False
    )
    assert done.returncode == 0 and "Mean SUS 77.5" in done.stdout
