from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from inspect_ai.log import EvalLog, list_eval_logs, read_eval_log
from inspect_ai.scorer import Score

from avaliacaollm.schemas import ResultRecord


def discover_logs(sources: list[str | Path]) -> list[str]:
    logs: list[str] = []
    for source in sources:
        path = Path(source)
        if path.is_dir():
            logs.extend(info.name for info in list_eval_logs(str(path), recursive=True))
        elif path.is_file():
            logs.append(str(path.resolve()))
        else:
            raise ValueError(f"log não encontrado: {path}")
    unique = sorted(set(logs))
    if not unique:
        raise ValueError("nenhum arquivo de log foi encontrado")
    return unique


def _select_score(scores: dict[str, Score] | None, scorer_name: str) -> Score:
    if not scores:
        raise ValueError("a amostra não possui pontuação")
    if scorer_name in scores:
        return scores[scorer_name]
    matches = [score for name, score in scores.items() if name.endswith(scorer_name)]
    if len(matches) == 1:
        return matches[0]
    available = ", ".join(sorted(scores))
    raise ValueError(f"scorer '{scorer_name}' não encontrado; disponíveis: {available}")


def _usage_value(usage: Any, field: str) -> int | None:
    if usage is None:
        return None
    value = getattr(usage, field, None)
    return int(value) if value is not None else None


def _usage_float(usage: Any, field: str) -> float | None:
    if usage is None:
        return None
    value = getattr(usage, field, None)
    return float(value) if value is not None else None


def _total_model_usage(sample: Any, field: str) -> float | None:
    values: list[float] = [
        value
        for usage in (sample.model_usage or {}).values()
        if (value := getattr(usage, field, None)) is not None
    ]
    return float(sum(values)) if values else None


def _total_model_usage_int(sample: Any, field: str) -> int | None:
    value = _total_model_usage(sample, field)
    return int(value) if value is not None else None


def _as_text(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        parts = []
        for item in value:
            role = getattr(item, "role", None)
            content = getattr(item, "text", None) or getattr(item, "content", None) or str(item)
            parts.append(f"{role}: {content}" if role else str(content))
        return "\n".join(parts)
    return str(value)


def records_from_eval_log(
    log: EvalLog,
    *,
    condition: str | None = None,
    scorer_name: str = "rigor_rules",
    source: str | Path | None = None,
) -> list[ResultRecord]:
    """Normaliza um log usando hashes congelados no momento da execução."""

    if not log.samples:
        raise ValueError("o log não contém amostras")
    eval_metadata = log.eval.metadata or {}
    resolved_condition = condition or eval_metadata.get("condition")
    if not isinstance(resolved_condition, str) or not resolved_condition:
        raise ValueError("condition não foi informada nem registrada em log.eval.metadata")
    model = log.eval.model
    provider = model.split("/", 1)[0] if "/" in model else "unknown"
    records: list[ResultRecord] = []
    for sample in log.samples:
        sample_error = sample.error or sample.output.error
        scorer_error: str | None = None
        try:
            selected_score = _select_score(sample.scores, scorer_name)
            score_value = selected_score.as_float()
            if math.isnan(score_value):
                raise ValueError("o scorer retornou NaN")
            score_metadata = selected_score.metadata or {}
        except (TypeError, ValueError) as error:
            score_value = 0.0
            scorer_error = f"scorer_error: {error}"
            score_metadata = {
                "passed": False,
                "score_on_error": True,
                "scorer_kind": "scorer_error",
                "valid_for_primary_outcome": False,
            }
        threshold = float(sample.metadata.get("threshold", 0.8))
        usage = sample.output.usage
        output_time = sample.output.time
        error_text = str(sample_error) if sample_error is not None else scorer_error
        default_primary_validity = bool(
            scorer_name == "model_graded_qa" and eval_metadata.get("grader_calibration_reference")
        )
        records.append(
            ResultRecord(
                case_id=str(sample.id),
                condition=resolved_condition,
                provider=provider,
                model=model,
                resolved_model=sample.output.model,
                trial=sample.epoch,
                score=score_value,
                passed=bool(score_metadata.get("passed", score_value >= threshold))
                and error_text is None,
                input=_as_text(sample.input),
                target=_as_text(sample.target),
                response=sample.output.completion,
                status=(
                    "judge_error"
                    if scorer_error
                    else ("provider_error" if sample_error else "success")
                ),
                error=error_text,
                run_id=str(eval_metadata.get("run_id") or log.eval.run_id),
                scorer=scorer_name,
                input_tokens=_usage_value(usage, "input_tokens"),
                output_tokens=_usage_value(usage, "output_tokens"),
                cost_usd=_usage_float(usage, "total_cost"),
                evaluation_input_tokens=_total_model_usage_int(sample, "input_tokens"),
                evaluation_output_tokens=_total_model_usage_int(sample, "output_tokens"),
                evaluation_cost_usd=_total_model_usage(sample, "total_cost"),
                latency_ms=(
                    float(output_time) * 1000
                    if output_time is not None
                    else (float(sample.total_time) * 1000 if sample.total_time else None)
                ),
                prompt_sha256=eval_metadata.get("prompt_sha256"),
                dataset_sha256=eval_metadata.get("dataset_sha256"),
                config_sha256=eval_metadata.get("config_sha256"),
                metadata={
                    **sample.metadata,
                    "inspect_log": str(source or log.location or ""),
                    "scorer": scorer_name,
                    "scorer_kind": score_metadata.get("scorer_kind", "independent_judge"),
                    "valid_for_primary_outcome": bool(
                        score_metadata.get("valid_for_primary_outcome", default_primary_validity)
                    ),
                    "study_phase": eval_metadata.get("study_phase"),
                    "synthetic": bool(eval_metadata.get("synthetic", False)),
                },
            )
        )
    return records


def export_inspect_logs(
    sources: list[str | Path],
    *,
    condition: str | None = None,
    scorer_name: str = "rigor_rules",
) -> list[ResultRecord]:
    records: list[ResultRecord] = []
    for log_path in discover_logs(sources):
        log = read_eval_log(log_path)
        records.extend(
            records_from_eval_log(
                log,
                condition=condition,
                scorer_name=scorer_name,
                source=log_path,
            )
        )
    return records
