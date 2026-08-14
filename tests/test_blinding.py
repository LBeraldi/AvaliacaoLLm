import pytest

from avaliacaollm.blinding import build_blinded_pairs
from avaliacaollm.schemas import ResultRecord


def _record(
    condition: str,
    response: str,
    *,
    case_id: str = "case_001",
    provider: str = "openai",
    model: str = "openai/test-model",
    trial: int = 1,
) -> ResultRecord:
    return ResultRecord(
        case_id=case_id,
        condition=condition,
        provider=provider,
        model=model,
        trial=trial,
        score=1.0,
        passed=True,
        response=response,
    )


def test_build_blinded_pairs_emits_mirrored_presentations_without_conditions() -> None:
    records = [
        _record("baseline", "resposta baseline"),
        _record("universal_v1", "resposta universal"),
    ]

    public_rows, private_rows = build_blinded_pairs(
        records,
        baseline="baseline",
        candidate="universal_v1",
        seed=2026,
    )

    assert len(public_rows) == 2
    assert len(private_rows) == 2
    assert public_rows[0]["pair_id"] == public_rows[1]["pair_id"]
    assert [row["presentation"] for row in public_rows] == ["first", "mirror"]
    assert public_rows[0]["response_a"] == public_rows[1]["response_b"]
    assert public_rows[0]["response_b"] == public_rows[1]["response_a"]
    assert {public_rows[0]["response_a"], public_rows[0]["response_b"]} == {
        "resposta baseline",
        "resposta universal",
    }
    assert all("condition_a" not in row and "condition_b" not in row for row in public_rows)
    assert all(
        row["reviewer"] is None and row["winner"] is None and row["rationale"] is None
        for row in public_rows
    )
    assert private_rows[0]["condition_a"] == private_rows[1]["condition_b"]
    assert private_rows[0]["condition_b"] == private_rows[1]["condition_a"]


def test_build_blinded_pairs_preserves_trials_and_is_input_order_invariant() -> None:
    records = [
        _record("baseline", "b2", trial=2),
        _record("universal_v1", "u1", trial=1),
        _record("universal_v1", "u2", trial=2),
        _record("baseline", "b1", trial=1),
    ]

    first = build_blinded_pairs(
        records,
        baseline="baseline",
        candidate="universal_v1",
        seed=7,
    )
    second = build_blinded_pairs(
        reversed(records),
        baseline="baseline",
        candidate="universal_v1",
        seed=7,
    )

    assert first == second
    public_rows, _ = first
    assert len(public_rows) == 4
    assert len({row["pair_id"] for row in public_rows}) == 2


def test_build_blinded_pairs_rejects_duplicate_cell() -> None:
    records = [
        _record("baseline", "b1"),
        _record("baseline", "b2"),
        _record("universal_v1", "u1"),
    ]

    with pytest.raises(ValueError, match="duplicado"):
        build_blinded_pairs(
            records,
            baseline="baseline",
            candidate="universal_v1",
            seed=1,
        )


def test_build_blinded_pairs_rejects_incomplete_pair() -> None:
    with pytest.raises(ValueError, match="par incompleto"):
        build_blinded_pairs(
            [_record("baseline", "sem candidata")],
            baseline="baseline",
            candidate="universal_v1",
            seed=1,
        )


def test_build_blinded_pairs_requires_distinct_conditions() -> None:
    with pytest.raises(ValueError, match="diferentes"):
        build_blinded_pairs(
            [_record("baseline", "resposta")],
            baseline="baseline",
            candidate="baseline",
            seed=1,
        )
