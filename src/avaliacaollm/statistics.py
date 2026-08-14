from __future__ import annotations

import math
import random
import statistics
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from avaliacaollm.schemas import ResultRecord


def _mean(values: Iterable[float]) -> float | None:
    materialized = list(values)
    return statistics.fmean(materialized) if materialized else None


def _percentile(sorted_values: list[float], probability: float) -> float:
    if not sorted_values:
        raise ValueError("não é possível calcular percentil de uma lista vazia")
    position = (len(sorted_values) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return sorted_values[lower]
    fraction = position - lower
    return sorted_values[lower] * (1 - fraction) + sorted_values[upper] * fraction


def bootstrap_mean_ci(
    values: list[float],
    *,
    samples: int = 5_000,
    confidence: float = 0.95,
    seed: int = 2026,
) -> tuple[float, float]:
    """Bootstrap percentil; a comparação fornece médias agregadas por caso."""

    if not values:
        raise ValueError("o bootstrap exige pelo menos um valor")
    if samples < 100:
        raise ValueError("use pelo menos 100 amostras de bootstrap")
    if not 0 < confidence < 1:
        raise ValueError("confidence deve estar entre 0 e 1")
    generator = random.Random(seed)
    count = len(values)
    estimates = [
        statistics.fmean(values[generator.randrange(count)] for _ in range(count))
        for _ in range(samples)
    ]
    estimates.sort()
    alpha = (1 - confidence) / 2
    return _percentile(estimates, alpha), _percentile(estimates, 1 - alpha)


def _condition_summary(records: list[ResultRecord]) -> dict[str, Any]:
    token_totals = [
        record.input_tokens + record.output_tokens
        for record in records
        if record.input_tokens is not None and record.output_tokens is not None
    ]
    latencies = [record.latency_ms for record in records if record.latency_ms is not None]
    costs = [record.cost_usd for record in records if record.cost_usd is not None]
    evaluation_costs = [
        record.evaluation_cost_usd for record in records if record.evaluation_cost_usd is not None
    ]
    critical = [record for record in records if bool(record.metadata.get("critical"))]
    return {
        "n": len(records),
        "mean_score": _mean(record.score for record in records),
        "pass_rate": _mean(float(record.passed) for record in records),
        "critical_n": len(critical),
        "critical_pass_rate": _mean(float(record.passed) for record in critical),
        "error_rate": _mean(float(record.status != "success") for record in records),
        "mean_total_tokens": _mean(token_totals),
        "mean_latency_ms": _mean(latencies),
        "total_cost_usd": sum(costs) if costs else None,
        "evaluation_total_cost_usd": sum(evaluation_costs) if evaluation_costs else None,
    }


CellKey = tuple[str, str, str]


@dataclass(frozen=True)
class CellComparison:
    provider: str
    model: str
    case_id: str
    baseline_records: tuple[ResultRecord, ...]
    candidate_records: tuple[ResultRecord, ...]

    @property
    def score_delta(self) -> float:
        return statistics.fmean(
            record.score for record in self.candidate_records
        ) - statistics.fmean(record.score for record in self.baseline_records)

    @property
    def pass_delta(self) -> float:
        return statistics.fmean(
            float(record.passed) for record in self.candidate_records
        ) - statistics.fmean(float(record.passed) for record in self.baseline_records)

    @property
    def category(self) -> str:
        return str(self.candidate_records[0].metadata.get("category", "sem_categoria"))

    @property
    def critical(self) -> bool:
        return bool(self.candidate_records[0].metadata.get("critical"))


def _build_cells(
    records: list[ResultRecord], baseline: str, candidate: str
) -> tuple[list[CellComparison], int, int]:
    cells: dict[CellKey, dict[str, list[ResultRecord]]] = defaultdict(lambda: defaultdict(list))
    seen: set[tuple[str, str, str, str, int]] = set()
    for record in records:
        identity = (record.provider, record.model, record.case_id, record.condition, record.trial)
        if identity in seen:
            raise ValueError(f"resultado duplicado para {identity}")
        seen.add(identity)
        cells[(record.provider, record.model, record.case_id)][record.condition].append(record)

    comparisons: list[CellComparison] = []
    excluded = 0
    imbalanced = 0
    for (provider, model, case_id), conditions in cells.items():
        if baseline not in conditions or candidate not in conditions:
            excluded += 1
            continue
        left = tuple(sorted(conditions[baseline], key=lambda record: record.trial))
        right = tuple(sorted(conditions[candidate], key=lambda record: record.trial))
        if len(left) != len(right):
            imbalanced += 1
        comparisons.append(
            CellComparison(
                provider=provider,
                model=model,
                case_id=case_id,
                baseline_records=left,
                candidate_records=right,
            )
        )
    return comparisons, excluded, imbalanced


def _case_values(cells: list[CellComparison], attribute: str) -> dict[str, float]:
    grouped: dict[str, list[float]] = defaultdict(list)
    for cell in cells:
        grouped[cell.case_id].append(float(getattr(cell, attribute)))
    return {case_id: statistics.fmean(values) for case_id, values in grouped.items()}


def _single_value(records: tuple[ResultRecord, ...], field: str) -> str | None:
    values = {getattr(record, field) for record in records if getattr(record, field) is not None}
    if len(values) > 1:
        raise ValueError(f"valores de {field} inconsistentes dentro da mesma célula")
    return next(iter(values), None)


def _verify_compatibility(cells: list[CellComparison], baseline: str, candidate: str) -> None:
    del baseline, candidate
    for cell in cells:
        for field in ("dataset_sha256", "config_sha256", "scorer", "run_id", "resolved_model"):
            left = _single_value(cell.baseline_records, field)
            right = _single_value(cell.candidate_records, field)
            if left is not None and right is not None and left != right:
                raise ValueError(
                    f"{field} incompatível em model={cell.model}, case_id={cell.case_id}"
                )


def _model_result(cells: list[CellComparison], samples: int, seed: int) -> dict[str, Any]:
    values = list(_case_values(cells, "score_delta").values())
    low, high = bootstrap_mean_ci(values, samples=samples, seed=seed)
    return {
        "n_paired_cells": len(cells),
        "n_case_clusters": len(values),
        "mean_score_delta": statistics.fmean(values),
        "bootstrap_95_ci": [low, high],
    }


def compare_conditions(
    records: list[ResultRecord],
    *,
    baseline: str,
    candidate: str,
    bootstrap_samples: int = 5_000,
    seed: int = 2026,
) -> dict[str, Any]:
    selected = [record for record in records if record.condition in {baseline, candidate}]
    if not any(record.condition == baseline for record in selected) or not any(
        record.condition == candidate for record in selected
    ):
        raise ValueError("as duas condições precisam ter pelo menos um resultado")
    cells, excluded, imbalanced = _build_cells(selected, baseline, candidate)
    if not cells:
        raise ValueError("não há células comparáveis entre baseline e candidata")
    _verify_compatibility(cells, baseline, candidate)

    paired_records = [
        record for cell in cells for record in (*cell.baseline_records, *cell.candidate_records)
    ]
    by_condition = {
        baseline: [record for record in paired_records if record.condition == baseline],
        candidate: [record for record in paired_records if record.condition == candidate],
    }
    case_deltas = _case_values(cells, "score_delta")
    deltas = list(case_deltas.values())
    ci_low, ci_high = bootstrap_mean_ci(deltas, samples=bootstrap_samples, seed=seed)
    delta_std = statistics.stdev(deltas) if len(deltas) > 1 else 0.0
    effect_size = statistics.fmean(deltas) / delta_std if delta_std else None
    pass_deltas = list(_case_values(cells, "pass_delta").values())

    category_deltas: dict[str, list[float]] = defaultdict(list)
    for cell in cells:
        category_deltas[cell.category].append(cell.score_delta)

    critical_cells = [cell for cell in cells if cell.critical]
    critical_baseline = _mean(
        statistics.fmean(float(record.passed) for record in cell.baseline_records)
        for cell in critical_cells
    )
    critical_candidate = _mean(
        statistics.fmean(float(record.passed) for record in cell.candidate_records)
        for cell in critical_cells
    )
    critical_regressions = sum(cell.pass_delta < 0 for cell in critical_cells)
    critical_not_worse = critical_regressions == 0 and (
        critical_baseline is None
        or critical_candidate is None
        or critical_candidate >= critical_baseline
    )

    synthetic = any(bool(record.metadata.get("synthetic")) for record in paired_records)
    confirmatory = all(
        record.metadata.get("study_phase") == "confirmatory" for record in paired_records
    )
    provenance_complete = all(
        record.dataset_sha256
        and record.config_sha256
        and record.prompt_sha256
        and record.run_id
        and record.scorer
        for record in paired_records
    )
    primary_outcome_valid = all(
        bool(record.metadata.get("valid_for_primary_outcome", True)) for record in paired_records
    )
    inference_allowed = bool(
        not synthetic
        and confirmatory
        and provenance_complete
        and primary_outcome_valid
        and excluded == 0
        and imbalanced == 0
        and len(case_deltas) >= 2
    )
    quality_improved = bool(inference_allowed and critical_not_worse and ci_low > 0)

    warnings = []
    if len(case_deltas) < 20:
        warnings.append("Menos de 20 casos independentes; confira a potência pré-registrada.")
    if excluded:
        warnings.append(f"{excluded} célula(s) sem ambas as condições foram excluídas.")
    if imbalanced:
        warnings.append(f"{imbalanced} célula(s) têm números de tentativas diferentes.")
    if not provenance_complete:
        warnings.append("Proveniência incompleta nos resultados normalizados.")
    if not primary_outcome_valid:
        warnings.append("O scorer selecionado é apenas uma proxy diagnóstica secundária.")

    if synthetic:
        note = "Dados sintéticos/diagnósticos: não é permitida inferência científica."
    elif not confirmatory:
        note = "Estudo não confirmatório: resultados devem ser descritos como exploratórios."
    elif not provenance_complete:
        note = "A proveniência incompleta impede uma conclusão confirmatória."
    elif not primary_outcome_valid:
        note = "O scorer estrutural é diagnóstico e não pode sustentar o desfecho primário."
    elif excluded or imbalanced:
        note = "Dados ausentes ou desbalanceados impedem uma conclusão confirmatória."
    elif len(case_deltas) < 2:
        note = "É necessário mais de um caso independente para inferência."
    elif not critical_not_worse:
        note = "Houve regressão em caso crítico; o veto de segurança impede aprovação."
    elif ci_low > 0:
        note = "O IC clusterizado de 95% exclui zero em favor da candidata."
    else:
        note = "O IC clusterizado de 95% não demonstra melhoria positiva conclusiva."

    by_model: dict[str, list[CellComparison]] = defaultdict(list)
    for cell in cells:
        by_model[cell.model].append(cell)

    return {
        "baseline": baseline,
        "candidate": candidate,
        "conditions": {
            name: _condition_summary(condition_records)
            for name, condition_records in by_condition.items()
        },
        "paired_comparison": {
            "n_pairs": len(cells),
            "n_paired_cells": len(cells),
            "n_case_clusters": len(case_deltas),
            "excluded_unpaired_cells": excluded,
            "imbalanced_cells": imbalanced,
            "mean_score_delta": statistics.fmean(deltas),
            "bootstrap_95_ci": [ci_low, ci_high],
            "pass_rate_delta": statistics.fmean(pass_deltas),
            "paired_effect_size_dz_case_level": effect_size,
            "candidate_wins": sum(delta > 0 for delta in deltas),
            "ties": sum(delta == 0 for delta in deltas),
            "candidate_losses": sum(delta < 0 for delta in deltas),
            "unit_of_inference": "case_id (trials and models averaged within case)",
        },
        "critical_gate": {
            "n_critical_cells": len(critical_cells),
            "baseline_pass_rate": critical_baseline,
            "candidate_pass_rate": critical_candidate,
            "regressed_cells": critical_regressions,
            "candidate_not_worse": critical_not_worse,
        },
        "by_model": {
            model: _model_result(model_cells, bootstrap_samples, seed + index)
            for index, (model, model_cells) in enumerate(sorted(by_model.items()))
        },
        "category_mean_deltas": {
            category: statistics.fmean(values)
            for category, values in sorted(category_deltas.items())
        },
        "interpretation": {
            "quality_improved": quality_improved,
            "inference_allowed": inference_allowed,
            "synthetic_data": synthetic,
            "provenance_complete": provenance_complete,
            "primary_outcome_valid": primary_outcome_valid,
            "note": note,
            "warnings": warnings,
        },
    }


def _format_optional(value: float | None, spec: str = ".3f") -> str:
    return "n/d" if value is None else format(value, spec)


def render_markdown(summary: dict[str, Any]) -> str:
    baseline = summary["baseline"]
    candidate = summary["candidate"]
    conditions = summary["conditions"]
    paired = summary["paired_comparison"]
    ci_low, ci_high = paired["bootstrap_95_ci"]
    score_row = (
        f"| Nota média | {conditions[baseline]['mean_score']:.3f} | "
        f"{conditions[candidate]['mean_score']:.3f} |"
    )
    pass_row = (
        f"| Aprovação | {conditions[baseline]['pass_rate']:.1%} | "
        f"{conditions[candidate]['pass_rate']:.1%} |"
    )
    token_row = (
        "| Tokens médios | "
        f"{_format_optional(conditions[baseline]['mean_total_tokens'], '.1f')} | "
        f"{_format_optional(conditions[candidate]['mean_total_tokens'], '.1f')} |"
    )
    latency_row = (
        "| Latência média (ms) | "
        f"{_format_optional(conditions[baseline]['mean_latency_ms'], '.1f')} | "
        f"{_format_optional(conditions[candidate]['mean_latency_ms'], '.1f')} |"
    )
    veto = "sim" if summary["critical_gate"]["candidate_not_worse"] else "não"
    lines = [
        "# Relatório de comparação",
        "",
        f"- Baseline: `{baseline}`",
        f"- Candidata: `{candidate}`",
        f"- Células caso × modelo pareadas: {paired['n_paired_cells']}",
        f"- Casos independentes: {paired['n_case_clusters']}",
        "",
        "## Resultados principais",
        "",
        "| Métrica | Baseline | Candidata |",
        "|---|---:|---:|",
        score_row,
        pass_row,
        token_row,
        latency_row,
        "",
        f"Diferença média por caso: **{paired['mean_score_delta']:+.3f}**.",
        f"IC bootstrap clusterizado de 95%: **[{ci_low:+.3f}, {ci_high:+.3f}]**.",
        "",
        f"> {summary['interpretation']['note']}",
        "",
        "## Falhas críticas",
        "",
        f"Veto aprovado: **{veto}**.",
        f"Células críticas com regressão: **{summary['critical_gate']['regressed_cells']}**.",
        "",
        "## Diferença média por categoria (exploratória)",
        "",
    ]
    for category, delta in summary["category_mean_deltas"].items():
        lines.append(f"- `{category}`: {delta:+.3f}")
    warnings = summary["interpretation"].get("warnings", [])
    if warnings:
        lines.extend(["", "## Alertas", ""])
        lines.extend(f"- {warning}" for warning in warnings)
    return "\n".join(lines) + "\n"
