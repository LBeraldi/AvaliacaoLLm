import pytest
from pydantic import ValidationError

from avaliacaollm.schemas import ExperimentConfig


def _minimal_config() -> dict:
    return {
        "schema_version": 1,
        "experiment_id": "test",
        "title": "Teste",
        "dataset": "data.jsonl",
        "conditions": [
            {"name": "baseline", "prompt": "baseline.md"},
            {"name": "candidate", "prompt": "candidate.md"},
        ],
        "models": [{"id": "mockllm/model"}],
        "analysis": {"baseline": "baseline", "candidate": "candidate"},
    }


def test_confirmatory_config_requires_preregistration() -> None:
    payload = _minimal_config()
    payload["study"] = {"phase": "confirmatory"}

    with pytest.raises(ValidationError, match="preregistration_url"):
        ExperimentConfig.model_validate(payload)


def test_duplicate_conditions_are_rejected() -> None:
    payload = _minimal_config()
    payload["conditions"][1]["name"] = "baseline"

    with pytest.raises(ValidationError, match="condições devem ser únicos"):
        ExperimentConfig.model_validate(payload)


def test_enabled_grader_requires_model() -> None:
    payload = _minimal_config()
    payload["grader"] = {"enabled": True}

    with pytest.raises(ValidationError, match="grader.model"):
        ExperimentConfig.model_validate(payload)
