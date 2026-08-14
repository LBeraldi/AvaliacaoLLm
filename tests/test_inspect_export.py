import pytest
from inspect_ai.scorer import Score

from avaliacaollm.inspect_export import _select_score


def test_select_score_accepts_registered_suffix() -> None:
    expected = Score(value=0.75)
    selected = _select_score({"avaliacaollm/rigor_rules": expected}, "rigor_rules")
    assert selected is expected


def test_select_score_lists_available_names() -> None:
    with pytest.raises(ValueError, match="outro"):
        _select_score({"outro": Score(value=1.0)}, "rigor_rules")
