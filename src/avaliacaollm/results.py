from __future__ import annotations

import json
from pathlib import Path

from avaliacaollm.schemas import ResultRecord


def load_results(path: str | Path) -> list[ResultRecord]:
    results_path = Path(path)
    records: list[ResultRecord] = []
    with results_path.open("r", encoding="utf-8") as file:
        for line_number, raw_line in enumerate(file, start=1):
            line = raw_line.strip()
            if not line:
                continue
            try:
                records.append(ResultRecord.model_validate_json(line))
            except ValueError as error:
                raise ValueError(
                    f"Resultado inválido em {results_path}:{line_number}: {error}"
                ) from error
    if not records:
        raise ValueError(f"O arquivo {results_path} não contém resultados")
    return records


def write_json(path: str | Path, data: object) -> None:
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def write_results(
    path: str | Path,
    records: list[ResultRecord],
    *,
    append: bool = False,
) -> None:
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    mode = "a" if append else "w"
    with output_path.open(mode, encoding="utf-8", newline="\n") as file:
        for record in records:
            file.write(record.model_dump_json(exclude_none=True) + "\n")
