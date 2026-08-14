import pytest

from avaliacaollm.pairwise import summarize_pairwise_annotations


def _annotation(
    pair_id: str,
    presentation: str,
    winner: str,
) -> dict[str, object]:
    return {
        "pair_id": pair_id,
        "presentation": presentation,
        "winner": winner,
        "reviewer": "reviewer-01",
        "rationale": "justificativa",
    }


def _key(
    pair_id: str,
    presentation: str,
    condition_a: str,
    condition_b: str,
) -> dict[str, object]:
    return {
        "pair_id": pair_id,
        "presentation": presentation,
        "condition_a": condition_a,
        "condition_b": condition_b,
    }


def test_summarize_pairwise_annotations_decodes_mirrors() -> None:
    public = [
        _annotation("p1", "first", "A"),
        _annotation("p1", "mirror", "B"),
        _annotation("p2", "first", "A"),
        _annotation("p2", "mirror", "tie"),
    ]
    private = [
        _key("p1", "first", "universal", "baseline"),
        _key("p1", "mirror", "baseline", "universal"),
        _key("p2", "first", "baseline", "universal"),
        _key("p2", "mirror", "universal", "baseline"),
    ]

    summary = summarize_pairwise_annotations(
        reversed(public),
        reversed(private),
        baseline="baseline",
        candidate="universal",
    )

    assert summary == {
        "total_presentations": 4,
        "total_pairs": 2,
        "candidate_wins": 2,
        "baseline_wins": 1,
        "ties": 1,
        "candidate_win_rate_excluding_ties": pytest.approx(2 / 3),
        "position_consistency_rate": 0.5,
    }


def test_summarize_pairwise_annotations_treats_two_ties_as_consistent() -> None:
    public = [
        _annotation("p1", "first", "tie"),
        _annotation("p1", "mirror", "tie"),
    ]
    private = [
        _key("p1", "first", "baseline", "universal"),
        _key("p1", "mirror", "universal", "baseline"),
    ]

    summary = summarize_pairwise_annotations(
        public,
        private,
        baseline="baseline",
        candidate="universal",
    )

    assert summary["ties"] == 2
    assert summary["candidate_win_rate_excluding_ties"] is None
    assert summary["position_consistency_rate"] == 1.0


@pytest.mark.parametrize("winner", [None, "", "candidate", "a", "TIE"])
def test_summarize_pairwise_annotations_rejects_invalid_winner(winner: object) -> None:
    public = [
        {
            **_annotation("p1", "first", "A"),
            "winner": winner,
        },
        _annotation("p1", "mirror", "B"),
    ]
    private = [
        _key("p1", "first", "universal", "baseline"),
        _key("p1", "mirror", "baseline", "universal"),
    ]

    with pytest.raises(ValueError, match="winner"):
        summarize_pairwise_annotations(
            public,
            private,
            baseline="baseline",
            candidate="universal",
        )


def test_summarize_pairwise_annotations_rejects_duplicate_public_key() -> None:
    public = [
        _annotation("p1", "first", "A"),
        _annotation("p1", "first", "B"),
    ]

    with pytest.raises(ValueError, match="duplicada"):
        summarize_pairwise_annotations(
            public,
            [],
            baseline="baseline",
            candidate="universal",
        )


def test_summarize_pairwise_annotations_rejects_duplicate_private_key() -> None:
    public = [
        _annotation("p1", "first", "A"),
        _annotation("p1", "mirror", "B"),
    ]
    duplicate = _key("p1", "first", "universal", "baseline")

    with pytest.raises(ValueError, match="chave privada duplicada"):
        summarize_pairwise_annotations(
            public,
            [duplicate, duplicate],
            baseline="baseline",
            candidate="universal",
        )


def test_summarize_pairwise_annotations_requires_first_and_mirror() -> None:
    public = [_annotation("p1", "first", "A")]
    private = [_key("p1", "first", "universal", "baseline")]

    with pytest.raises(ValueError, match="first e mirror"):
        summarize_pairwise_annotations(
            public,
            private,
            baseline="baseline",
            candidate="universal",
        )


def test_summarize_pairwise_annotations_requires_matching_public_and_private_rows() -> None:
    public = [
        _annotation("p1", "first", "A"),
        _annotation("p1", "mirror", "B"),
    ]
    private = [
        _key("p1", "first", "universal", "baseline"),
        _key("p2", "mirror", "baseline", "universal"),
    ]

    with pytest.raises(ValueError, match="não correspondem"):
        summarize_pairwise_annotations(
            public,
            private,
            baseline="baseline",
            candidate="universal",
        )


def test_summarize_pairwise_annotations_rejects_invalid_condition_mapping() -> None:
    public = [
        _annotation("p1", "first", "A"),
        _annotation("p1", "mirror", "B"),
    ]
    private = [
        _key("p1", "first", "universal", "outra"),
        _key("p1", "mirror", "baseline", "universal"),
    ]

    with pytest.raises(ValueError, match="exatamente baseline e candidate"):
        summarize_pairwise_annotations(
            public,
            private,
            baseline="baseline",
            candidate="universal",
        )


def test_summarize_pairwise_annotations_requires_mirrored_key_mapping() -> None:
    public = [
        _annotation("p1", "first", "A"),
        _annotation("p1", "mirror", "A"),
    ]
    private = [
        _key("p1", "first", "universal", "baseline"),
        _key("p1", "mirror", "universal", "baseline"),
    ]

    with pytest.raises(ValueError, match="não espelha"):
        summarize_pairwise_annotations(
            public,
            private,
            baseline="baseline",
            candidate="universal",
        )
