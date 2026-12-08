"""SUS and TLX scoring against hand-calculated examples."""

import pytest

from usability_score.sus import contributions, score_sus
from usability_score.tlx import raw_tlx, weighted_tlx


def test_all_threes() -> None:
    # every contribution is 2, sum 20, 2.5 * 20 = 50
    assert score_sus([3] * 10).sus == 50


def test_extremes() -> None:
    assert score_sus([5, 1, 5, 1, 5, 1, 5, 1, 5, 1]).sus == 100
    assert score_sus([1, 5, 1, 5, 1, 5, 1, 5, 1, 5]).sus == 0


def test_example_one() -> None:
    answers = [4, 2, 5, 1, 4, 2, 5, 2, 4, 1]
    # 3,3,4,4,3,3,4,3,3,4 = 34 -> 85; learnability 12.5*(4+4) = 100; usability 3.125*26 = 81.25
    assert contributions(answers) == [3, 3, 4, 4, 3, 3, 4, 3, 3, 4]
    score = score_sus(answers)
    assert (score.sus, score.learnability, score.usability) == (85.0, 100.0, 81.25)


def test_invalid_answers() -> None:
    with pytest.raises(ValueError):
        score_sus([3] * 9)
    with pytest.raises(ValueError):
        score_sus([6] + [3] * 9)


def test_tlx_examples() -> None:
    # p1: 320/6 = 53.3333; weighted 70*5+20*0+60*3+40*2+80*4+50*1 = 980, /15 = 65.3333
    assert raw_tlx([70, 20, 60, 40, 80, 50]) == pytest.approx(53.3333, abs=1e-4)
    assert weighted_tlx([70, 20, 60, 40, 80, 50], [5, 0, 3, 2, 4, 1]) == pytest.approx(65.3333, abs=1e-4)
    # p2: 170/6 = 28.3333; weighted 510/15 = 34
    assert raw_tlx([30, 10, 40, 60, 20, 10]) == pytest.approx(28.3333, abs=1e-4)
    assert weighted_tlx([30, 10, 40, 60, 20, 10], [1, 0, 2, 5, 3, 4]) == 34.0


def test_tlx_wrong_lengths() -> None:
    with pytest.raises(ValueError):
        raw_tlx([1, 2])
    with pytest.raises(ValueError):
        weighted_tlx([1] * 6, [1] * 5)
