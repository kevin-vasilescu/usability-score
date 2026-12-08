"""Statistics tests against closed forms and published critical values."""

import math

import pytest

from usability_score.stats import mean_ci, student_t_cdf, student_t_ppf


def test_df1_closed_form() -> None:
    # CDF = 0.5 + atan(t)/pi, so CDF(1) = 0.75
    assert student_t_cdf(1, 1) == pytest.approx(0.75, abs=1e-9)


def test_df2_closed_form() -> None:
    # CDF = 0.5 + t / (2 sqrt(2 + t^2)); t = 2 gives 0.5 + 2 / (2 * sqrt(6))
    assert student_t_cdf(2, 2) == pytest.approx(0.5 + 2 / (2 * math.sqrt(6)), abs=1e-9)


def test_df3_closed_form() -> None:
    # CDF(sqrt(3)) = 0.75 + 1 / (2 pi) for df = 3
    assert student_t_cdf(math.sqrt(3), 3) == pytest.approx(0.75 + 1 / (2 * math.pi), abs=1e-9)


def test_symmetry_and_zero() -> None:
    assert student_t_cdf(0, 5) == 0.5
    assert student_t_cdf(-1.3, 7) == pytest.approx(1 - student_t_cdf(1.3, 7))


@pytest.mark.parametrize(
    ("df", "crit"),
    [(1, 12.7062), (2, 4.3027), (3, 3.1824), (10, 2.2281), (29, 2.0452), (120, 1.9799)],
)
def test_critical_values(df: int, crit: float) -> None:
    assert student_t_ppf(0.975, df) == pytest.approx(crit, abs=1e-3)


def test_ppf_lower_tail_and_median() -> None:
    assert student_t_ppf(0.5, 4) == 0.0
    assert student_t_ppf(0.025, 3) == pytest.approx(-3.1824, abs=1e-3)


def test_invalid_arguments() -> None:
    with pytest.raises(ValueError):
        student_t_cdf(1, 0)
    with pytest.raises(ValueError):
        student_t_ppf(1.0, 3)


def test_mean_ci() -> None:
    # mean 5, sd sqrt(20/3) = 2.581989, se 1.290994, t(0.975, 3) = 3.182446
    result = mean_ci([2, 4, 6, 8], 0.95)
    assert result is not None
    mean, sd, lower, upper = result
    assert mean == 5
    assert sd == pytest.approx(2.581989, abs=1e-6)
    assert lower == pytest.approx(0.8915, abs=1e-3)
    assert upper == pytest.approx(9.1085, abs=1e-3)


def test_mean_ci_single_value() -> None:
    assert mean_ci([3.0]) is None
