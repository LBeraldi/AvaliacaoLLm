import json

import pytest

from avaliacaollm.dataset import load_cases, sha256_file


def test_development_dataset_is_valid() -> None:
    cases = load_cases("data/development.jsonl")
    assert len(cases) == 19
    assert len({case.id for case in cases}) == len(cases)
    assert len(sha256_file("data/development.jsonl")) == 64


def test_duplicate_ids_are_rejected(tmp_path) -> None:
    case = {
        "id": "same",
        "input": "Pergunta",
        "target": "Critério",
        "metadata": {"category": "teste"},
    }
    dataset = tmp_path / "duplicate.jsonl"
    dataset.write_text(
        json.dumps(case, ensure_ascii=False) + "\n" + json.dumps(case, ensure_ascii=False),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="IDs duplicados"):
        load_cases(dataset)


def test_blank_jsonl_line_is_rejected_for_inspect_compatibility(tmp_path) -> None:
    case = {
        "id": "one",
        "input": "Pergunta",
        "target": "Critério",
        "metadata": {"category": "teste"},
    }
    dataset = tmp_path / "blank.jsonl"
    dataset.write_text(json.dumps(case, ensure_ascii=False) + "\n\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Linha vazia"):
        load_cases(dataset)
