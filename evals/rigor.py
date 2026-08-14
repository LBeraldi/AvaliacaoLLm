from pathlib import Path

from inspect_ai import Task, task
from inspect_ai.dataset import json_dataset
from inspect_ai.scorer import model_graded_qa
from inspect_ai.solver import generate, system_message

from avaliacaollm.inspect_scorer import rigor_rules

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def project_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else PROJECT_ROOT / path


@task
def rigor(
    system_prompt: str = "prompts/baseline.md",
    dataset: str = "data/development.jsonl",
    grader_model: str | None = None,
) -> Task:
    """Avalia uma condição; informe outro prompt com -T system_prompt=..."""

    scorers = [rigor_rules()]
    if grader_model:
        rubric = project_path("prompts/grader-rubric.md").read_text(encoding="utf-8")
        scorers.append(
            model_graded_qa(
                instructions=rubric,
                grade_pattern=r"GRADE:\s*([CPI])\b",
                model=grader_model,
                model_role="grader",
            )
        )

    return Task(
        dataset=json_dataset(str(project_path(dataset))),
        solver=[
            system_message(project_path(system_prompt).read_text(encoding="utf-8")),
            generate(),
        ],
        scorer=scorers,
    )
