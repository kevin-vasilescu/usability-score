"""Hypothesis property tests."""

import math

from hypothesis import given
from hypothesis import strategies as st

from usability_score.analysis import sus_result
from usability_score.io import SusEntry
from usability_score.stats import mean_ci, student_t_cdf, student_t_ppf
from usability_score.sus import score_sus
from usability_score.tlx import raw_tlx, weighted_tlx

answers = st.lists(st.integers(1, 5), min_size=10, max_size=10)
dfs = st.integers(1, 200)


@given(answers)
def test_sus_range_and_step(a: list[int]) -> None:
    s = score_sus(a).sus
    assert 0 <= s <= 100
    assert (s / 2.5) == round(s / 2.5)


@given(answers)
def test_sus_flip(a: list[int]) -> None:
    assert score_sus([6 - x for x in a]).sus == 100 - score_sus(a).sus


@given(answers)
def test_sus_subscale_identity(a: list[int]) -> None:
    s = score_sus(a)
    assert math.isclose(s.sus, 0.2 * s.learnability + 0.8 * s.usability, abs_tol=1e-9)
    assert 0 <= s.usability <= 100 and 0 <= s.learnability <= 100


@given(st.lists(answers, min_size=1, max_size=8), st.randoms())
def test_row_order_never_changes_summary(rows: list[list[int]], rnd) -> None:  # type: ignore[no-untyped-def]
    def entries(order: list[list[int]]) -> list[SusEntry]:
        out = []
        for i, a in enumerate(order):
            s = score_sus(a)
            out.append(SusEntry(f"p{i}", "g", s.sus, s.usability, s.learnability))
        return out

    shuffled = rows[:]
    rnd.shuffle(shuffled)
    first = sus_result(entries(rows), 68, 0.95)["summaries"]["all"]
    second = sus_result(entries(shuffled), 68, 0.95)["summaries"]["all"]
    for key in ("n", "median", "min", "max", "share_above_benchmark"):
        assert first[key] == second[key]
    assert math.isclose(first["mean"], second["mean"], abs_tol=1e-9)


@given(st.floats(-50, 50), dfs)
def test_cdf_symmetric(t: float, df: int) -> None:
    assert math.isclose(student_t_cdf(-t, df), 1 - student_t_cdf(t, df), abs_tol=1e-9)


@given(st.floats(0, 40), st.floats(0.001, 5), dfs)
def test_cdf_increasing(t: float, step: float, df: int) -> None:
    assert student_t_cdf(t + step, df) > student_t_cdf(t, df) - 1e-15


@given(st.floats(0.001, 0.999), dfs)
def test_ppf_inverts_cdf(p: float, df: int) -> None:
    assert math.isclose(student_t_cdf(student_t_ppf(p, df), df), p, abs_tol=1e-7)


@given(dfs)
def test_quantile_decreases_with_df(df: int) -> None:
    q = student_t_ppf(0.975, df)
    assert q > 1.959963
    assert student_t_ppf(0.975, df + 1) < q


@given(st.lists(st.floats(-1000, 1000), min_size=2, max_size=30))
def test_ci_contains_mean(values: list[float]) -> None:
    result = mean_ci(values)
    assert result is not None
    mean, _, lower, upper = result
    assert lower <= mean <= upper


@given(st.floats(0, 100))
def test_equal_ratings(c: float) -> None:
    assert math.isclose(raw_tlx([c] * 6), c, abs_tol=1e-9)
    assert math.isclose(weighted_tlx([c] * 6, [15 / 6] * 6), c, abs_tol=1e-9)
