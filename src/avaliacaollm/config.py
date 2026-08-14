from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import yaml

from avaliacaollm.schemas import ExperimentConfig


def load_experiment_config(path: str | Path) -> tuple[ExperimentConfig, Path]:
    """Carrega YAML/JSON e resolve caminhos relativamente à raiz do projeto."""

    config_path = Path(path).resolve()
    try:
        raw = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise ValueError(f"YAML inválido em {config_path}: {error}") from error
    if not isinstance(raw, dict):
        raise ValueError(f"a configuração {config_path} deve ser um objeto YAML/JSON")
    config = ExperimentConfig.model_validate(raw)
    return config, config_path


def resolve_project_path(value: str, *, config_path: Path) -> Path:
    """Resolve caminhos relativos sempre contra o diretório da configuração."""

    path = Path(value)
    if path.is_absolute():
        return path.resolve()
    return (config_path.parent / path).resolve()


def canonical_config_bytes(config: ExperimentConfig) -> bytes:
    payload: dict[str, Any] = config.model_dump(mode="json", exclude_none=True)
    return json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")


def config_sha256(config: ExperimentConfig) -> str:
    return hashlib.sha256(canonical_config_bytes(config)).hexdigest()
