from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

from avaliacaollm.schemas import EvalCase


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_cases(path: str | Path) -> list[EvalCase]:
    dataset_path = Path(path)
    cases: list[EvalCase] = []

    with dataset_path.open("r", encoding="utf-8") as file:
        for line_number, raw_line in enumerate(file, start=1):
            line = raw_line.strip()
            if not line:
                raise ValueError(
                    f"Linha vazia em {dataset_path}:{line_number}; JSONL do Inspect exige uma "
                    "amostra por linha"
                )
            try:
                data = json.loads(line)
                cases.append(EvalCase.model_validate(data))
            except (json.JSONDecodeError, ValueError) as error:
                raise ValueError(
                    f"Caso inválido em {dataset_path}:{line_number}: {error}"
                ) from error

    if not cases:
        raise ValueError(f"O dataset {dataset_path} não contém casos")

    ids = [case.id for case in cases]
    duplicates = sorted(case_id for case_id, count in Counter(ids).items() if count > 1)
    if duplicates:
        raise ValueError(f"IDs duplicados: {', '.join(duplicates)}")

    return cases
