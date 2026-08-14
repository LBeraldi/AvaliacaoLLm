from __future__ import annotations

from inspect_ai.scorer import Score, Scorer, Target, mean, scorer, stderr
from inspect_ai.solver import TaskState

from avaliacaollm.scoring import score_response


@scorer(metrics=[mean(), stderr()])
def rigor_rules() -> Scorer:
    """Proxy lexical/estrutural diagnóstico; não mede correção factual independente."""

    async def score(state: TaskState, target: Target) -> Score:
        result = score_response(state.output.completion, state.metadata)
        failures = [check.detail for check in result.checks if not check.passed]
        explanation = "; ".join(failures) if failures else "todas as regras objetivas passaram"
        return Score(
            value=result.score,
            answer=state.output.completion,
            explanation=explanation,
            metadata={
                "passed": result.passed,
                "word_count": result.word_count,
                "checks": [check.model_dump() for check in result.checks],
                "scorer_kind": "structural_proxy",
                "valid_for_primary_outcome": False,
            },
        )

    return score
