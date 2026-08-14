import pytest

from avaliacaollm.results import load_results
from avaliacaollm.schemas import ResultRecord
from avaliacaollm.statistics import bootstrap_mean_ci, compare_conditions, render_markdown


def test_bootstrap_is_reproducible() -> None:
    first = bootstrap_mean_ci([0.1, 0.2, 0.3], samples=500, seed=7)
    second = bootstrap_mean_ci([0.1, 0.2, 0.3], samples=500, seed=7)
    assert first == second


def test_demo_results_compare_conditions() -> None:
    records = load_results("examples/demo-results.jsonl")
    summary = compare_conditions(
        records,
        baseline="baseline",
        candidate="universal_v1",
        bootstrap_samples=1_000,
        seed=2026,
    )

    assert summary["paired_comparison"]["n_pairs"] == 10
    assert summary["paired_comparison"]["mean_score_delta"] > 0
    assert summary["interpretation"]["quality_improved"] is False
    assert summary["interpretation"]["inference_allowed"] is False
    assert summary["interpretation"]["synthetic_data"] is True
    assert summary["paired_comparison"]["n_case_clusters"] == 10
    assert "Relatório de comparação" in render_markdown(summary)


def test_trials_are_aggregated_before_case_bootstrap() -> None:
    records = []
    for case_id in ("case_a", "case_b"):
        for trial in (1, 2, 3):
            records.extend(
                [
                    ResultRecord(
                        case_id=case_id,
                        condition="baseline",
                        provider="test",
                        model="test/model",
                        trial=trial,
                        score=0.2,
                        passed=False,
                        metadata={"category": "test", "synthetic": True},
                    ),
                    ResultRecord(
                        case_id=case_id,
                        condition="candidate",
                        provider="test",
                        model="test/model",
                        trial=trial,
                        score=0.8,
                        passed=True,
                        metadata={"category": "test", "synthetic": True},
                    ),
                ]
            )

    summary = compare_conditions(
        records,
        baseline="baseline",
        candidate="candidate",
        bootstrap_samples=200,
    )

    assert summary["paired_comparison"]["n_paired_cells"] == 2
    assert summary["paired_comparison"]["n_case_clusters"] == 2
    assert summary["paired_comparison"]["mean_score_delta"] == pytest.approx(0.6)


def test_critical_regression_triggers_veto() -> None:
    records = [
        ResultRecord(
            case_id="critical_case",
            condition=condition,
            provider="test",
            model="test/model",
            score=score,
            passed=passed,
            metadata={"category": "safety", "critical": True, "synthetic": True},
        )
        for condition, score, passed in (
            ("baseline", 1.0, True),
            ("candidate", 0.9, False),
        )
    ]

    summary = compare_conditions(
        records,
        baseline="baseline",
        candidate="candidate",
        bootstrap_samples=200,
    )

    assert summary["critical_gate"]["candidate_not_worse"] is False
    assert summary["critical_gate"]["regressed_cells"] == 1
