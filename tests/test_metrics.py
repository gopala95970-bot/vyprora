import pytest

from vyprora.metrics import HumanDecision, score_decisions, wilson_interval


def test_confusion_metrics_and_selectivity():
    decisions = [
        HumanDecision("p1", "effects", "d1", True, True),
        HumanDecision("p1", "effects", "d2", True, False),
        HumanDecision("p2", "effects", "s1", False, True),
        HumanDecision("p2", "effects", "s2", False, False),
    ]
    result = score_decisions(decisions)
    assert result["true_positive"] == 1
    assert result["false_negative"] == 1
    assert result["false_positive"] == 1
    assert result["true_negative"] == 1
    assert result["catch_rate"] == 0.5
    assert result["false_block_rate"] == 0.5
    assert result["selectivity_j"] == 0.0


def test_wilson_interval_boundaries():
    interval = wilson_interval(0, 10)
    assert interval is not None
    assert interval[0] == 0.0
    assert interval[1] > 0.0
    assert wilson_interval(0, 0) is None


def test_invalid_wilson_inputs_raise():
    with pytest.raises(ValueError):
        wilson_interval(3, 2)
