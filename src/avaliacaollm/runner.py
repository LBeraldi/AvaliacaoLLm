from __future__ import annotations

import contextlib
import importlib.metadata
import os
import platform
import random
import subprocess
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from inspect_ai import Task, eval_set
from inspect_ai.dataset import MemoryDataset, Sample
from inspect_ai.log import read_eval_log
from inspect_ai.model import GenerateConfig, get_model
from inspect_ai.scorer import model_graded_qa
from inspect_ai.solver import generate, system_message

from avaliacaollm.config import config_sha256, resolve_project_path
from avaliacaollm.dataset import load_cases, sha256_file
from avaliacaollm.inspect_export import records_from_eval_log
from avaliacaollm.inspect_scorer import rigor_rules
from avaliacaollm.results import write_json, write_results
from avaliacaollm.schemas import ExperimentConfig, ResultRecord
from avaliacaollm.statistics import compare_conditions, render_markdown

PROMPT_DOI = "10.5281/zenodo.21876589"
CANONICAL_PROMPT_SHA256 = "9378b68ba2cf4b83cc4e92c41dffe7d3795171bc35c77a1b6b0f39cf008e97a8"


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def _git_state(root: Path) -> dict[str, Any]:
    commit: str | None = None
    dirty: bool | None = None
    with contextlib.suppress(OSError, subprocess.SubprocessError):
        commit = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
            timeout=5,
        ).stdout.strip()
    with contextlib.suppress(OSError, subprocess.SubprocessError):
        dirty = bool(
            subprocess.run(
                ["git", "status", "--porcelain"],
                cwd=root,
                check=True,
                capture_output=True,
                text=True,
                timeout=5,
            ).stdout.strip()
        )
    return {"commit": commit, "dirty": dirty}


def _package_versions() -> dict[str, str | None]:
    versions: dict[str, str | None] = {}
    for package in ("avaliacaollm", "inspect-ai", "pydantic", "pyyaml"):
        try:
            versions[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            versions[package] = None
    return versions


def _provider(model_id: str) -> str:
    return model_id.split("/", 1)[0].lower() if "/" in model_id else "unknown"


def _key_options(model_id: str) -> tuple[str, ...]:
    return {
        "openai": ("OPENAI_API_KEY",),
        "anthropic": ("ANTHROPIC_API_KEY",),
        "google": ("GOOGLE_API_KEY", "GEMINI_API_KEY"),
    }.get(_provider(model_id), ())


def _new_run_id(experiment_id: str) -> str:
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    return f"{experiment_id}-{timestamp}-{uuid.uuid4().hex[:8]}"


def _project_root(config_path: Path) -> Path:
    for candidate in (config_path.parent, *config_path.parents):
        if (candidate / "pyproject.toml").is_file():
            return candidate
    return config_path.parent


def _manifest_path(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(path.resolve())


def _local_file_hash(location: str | None) -> str | None:
    if not location:
        return None
    path = Path(location)
    return sha256_file(path) if path.is_file() else None


def prepare_experiment(
    config: ExperimentConfig,
    *,
    config_path: Path,
) -> dict[str, Any]:
    project_root = _project_root(config_path)
    dataset_path = resolve_project_path(config.dataset, config_path=config_path)
    cases = load_cases(dataset_path)
    prompt_entries = []
    for condition in config.conditions:
        prompt_path = resolve_project_path(condition.prompt, config_path=config_path)
        if not prompt_path.is_file():
            raise ValueError(f"prompt não encontrado: {prompt_path}")
        prompt_hash = sha256_file(prompt_path)
        prompt_entries.append(
            {
                "condition": condition.name,
                "path": _manifest_path(prompt_path, project_root),
                "sha256": prompt_hash,
                "bytes": prompt_path.stat().st_size,
                "canonical_zenodo_artifact": prompt_hash == CANONICAL_PROMPT_SHA256,
            }
        )

    grader_entry = None
    if config.grader.enabled:
        rubric_path = resolve_project_path(config.grader.rubric, config_path=config_path)
        if not rubric_path.is_file():
            raise ValueError(f"rubrica não encontrada: {rubric_path}")
        grader_entry = {
            "model": config.grader.model,
            "rubric_path": _manifest_path(rubric_path, project_root),
            "rubric_sha256": sha256_file(rubric_path),
            "temperature": config.grader.temperature,
            "calibration_reference": config.grader.calibration_reference,
        }

    effective_cases = min(len(cases), config.runtime.limit or len(cases))
    generation_calls = (
        effective_cases * config.runtime.epochs * len(config.conditions) * len(config.models)
    )
    grader_calls = generation_calls if config.grader.enabled else 0
    models = [model.id for model in config.models]
    if config.grader.enabled and config.grader.model:
        models.append(config.grader.model)
    requirement_groups = sorted({_key_options(model) for model in models if _key_options(model)})
    individual_keys = sorted({key for group in requirement_groups for key in group})
    key_checks = {key: bool(os.getenv(key)) for key in individual_keys}
    return {
        "config_path": _manifest_path(config_path, project_root),
        "config_sha256": config_sha256(config),
        "dataset": {
            "path": _manifest_path(dataset_path, project_root),
            "sha256": sha256_file(dataset_path),
            "bytes": dataset_path.stat().st_size,
            "cases": len(cases),
            "effective_cases": effective_cases,
            "categories": sorted({case.metadata.category for case in cases}),
        },
        "prompts": prompt_entries,
        "grader": grader_entry,
        "models": [model.model_dump(exclude_none=True) for model in config.models],
        "estimated_calls": {
            "generations": generation_calls,
            "grader_generations": grader_calls,
            "total": generation_calls + grader_calls,
            "note": "Estimativa de chamadas, não de preço; retries podem aumentar o total.",
        },
        "api_keys_present": key_checks,
        "api_key_requirements": [
            {"any_of": list(group), "present": any(key_checks[key] for key in group)}
            for group in requirement_groups
        ],
    }


def _make_dataset(config: ExperimentConfig, config_path: Path) -> MemoryDataset:
    dataset_path = resolve_project_path(config.dataset, config_path=config_path)
    samples = [
        Sample(
            id=case.id,
            input=case.input,
            target=case.target,
            metadata=case.metadata.model_dump(exclude_none=True),
        )
        for case in load_cases(dataset_path)
    ]
    return MemoryDataset(samples=samples, name=dataset_path.stem, location=config.dataset)


def _make_tasks(
    config: ExperimentConfig,
    *,
    config_path: Path,
    preparation: dict[str, Any],
    run_id: str,
) -> list[Task]:
    dataset = _make_dataset(config, config_path)
    conditions = list(config.conditions)
    if config.randomize_condition_order:
        random.Random(config.randomization_seed).shuffle(conditions)
    prompt_by_condition = {entry["condition"]: entry for entry in preparation["prompts"]}
    grader = None
    if config.grader.enabled and config.grader.model:
        grader = get_model(
            config.grader.model,
            config=GenerateConfig(
                temperature=config.grader.temperature,
                max_tokens=config.runtime.max_tokens,
                max_retries=config.runtime.max_retries,
                timeout=config.runtime.timeout_seconds,
                max_connections=config.runtime.max_connections,
            ),
        )
    tasks: list[Task] = []
    for condition in conditions:
        prompt = prompt_by_condition[condition.name]
        prompt_path = resolve_project_path(condition.prompt, config_path=config_path)
        scorers: list[Any] = [rigor_rules()]
        if grader is not None:
            rubric_path = resolve_project_path(config.grader.rubric, config_path=config_path)
            scorers.append(
                model_graded_qa(
                    instructions=rubric_path.read_text(encoding="utf-8"),
                    grade_pattern=r"GRADE:\s*([CPI])\b",
                    model=grader,
                    model_role="grader",
                )
            )
        tasks.append(
            Task(
                name=f"rigor_{condition.name}",
                dataset=dataset,
                solver=[
                    system_message(prompt_path.read_text(encoding="utf-8")),
                    generate(),
                ],
                scorer=scorers,
                metadata={
                    "manifest_schema_version": 1,
                    "experiment_id": config.experiment_id,
                    "run_id": run_id,
                    "condition": condition.name,
                    "prompt_path": prompt["path"],
                    "prompt_sha256": prompt["sha256"],
                    "dataset_sha256": preparation["dataset"]["sha256"],
                    "config_sha256": preparation["config_sha256"],
                    "prompt_doi": PROMPT_DOI if prompt["canonical_zenodo_artifact"] else None,
                    "study_phase": config.study.phase,
                    "synthetic": config.study.synthetic,
                    "grader_calibration_reference": config.grader.calibration_reference,
                },
            )
        )
    return tasks


def _records_for_failed_task(
    log: Any,
    *,
    config: ExperimentConfig,
    config_path: Path,
    scorer_name: str,
    run_dir: Path,
) -> list[ResultRecord]:
    """Materializa falhas de tarefa para evitar viés de sobrevivência."""

    metadata = log.eval.metadata or {}
    condition = metadata.get("condition")
    if not isinstance(condition, str) or not condition:
        raise ValueError("um log sem amostras também não registra a condição")
    cases = load_cases(resolve_project_path(config.dataset, config_path=config_path))
    if config.runtime.limit is not None:
        cases = cases[: config.runtime.limit]
    error_value = getattr(log.error, "message", None) or str(log.error or log.status)
    model = log.eval.model
    provider = _provider(model)
    return [
        ResultRecord(
            case_id=case.id,
            condition=condition,
            provider=provider,
            model=model,
            trial=epoch,
            score=0.0,
            passed=False,
            input=case.input,
            target=case.target,
            response="",
            status="provider_error",
            error=error_value,
            run_id=str(metadata.get("run_id") or log.eval.run_id),
            scorer=scorer_name,
            prompt_sha256=metadata.get("prompt_sha256"),
            dataset_sha256=metadata.get("dataset_sha256"),
            config_sha256=metadata.get("config_sha256"),
            metadata={
                **case.metadata.model_dump(exclude_none=True),
                "inspect_log": (
                    _manifest_path(Path(str(log.location)), run_dir) if log.location else ""
                ),
                "scorer": scorer_name,
                "scorer_kind": "execution_error",
                "valid_for_primary_outcome": True,
                "study_phase": metadata.get("study_phase"),
                "synthetic": bool(metadata.get("synthetic", False)),
                "task_level_failure": True,
            },
        )
        for epoch in range(1, config.runtime.epochs + 1)
        for case in cases
    ]


def run_experiment(
    config: ExperimentConfig,
    *,
    config_path: Path,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Valida ou executa a matriz completa e materializa um pacote reprodutível."""

    preparation = prepare_experiment(config, config_path=config_path)
    missing = [
        " or ".join(requirement["any_of"])
        for requirement in preparation["api_key_requirements"]
        if not requirement["present"]
    ]
    if missing and not dry_run:
        raise ValueError(f"chaves de API ausentes: {', '.join(missing)}")
    if dry_run:
        return {"status": "dry-run", **preparation, "missing_api_keys": missing}

    project_root = _project_root(config_path)
    run_id = _new_run_id(config.experiment_id)
    output_root = resolve_project_path(config.output_root, config_path=config_path)
    run_dir = output_root / run_id
    logs_dir = run_dir / "logs"
    logs_dir.mkdir(parents=True, exist_ok=False)
    manifest_path = run_dir / "manifest.json"
    manifest: dict[str, Any] = {
        "schema_version": 1,
        "run_id": run_id,
        "status": "running",
        "started_at_utc": _utc_now(),
        "preparation": preparation,
        "configuration": config.model_dump(mode="json", exclude_none=True),
        "environment": {
            "python": sys.version,
            "platform": platform.platform(),
            "packages": _package_versions(),
            "git": _git_state(project_root),
            "uv_lock_sha256": (
                sha256_file(project_root / "uv.lock")
                if (project_root / "uv.lock").is_file()
                else None
            ),
        },
        "logs": [],
    }
    write_json(manifest_path, manifest)

    try:
        tasks = _make_tasks(
            config,
            config_path=config_path,
            preparation=preparation,
            run_id=run_id,
        )
        manifest["execution_plan"] = {
            "condition_order": [(task.metadata or {}).get("condition") for task in tasks],
            "models": [model.id for model in config.models],
            "epochs": config.runtime.epochs,
            "randomized": config.randomize_condition_order,
            "randomization_seed": config.randomization_seed,
        }
        write_json(manifest_path, manifest)
        generate_config = GenerateConfig(
            max_retries=config.runtime.max_retries,
            timeout=config.runtime.timeout_seconds,
            max_connections=config.runtime.max_connections,
            max_tokens=config.runtime.max_tokens,
            temperature=config.runtime.temperature,
            top_p=config.runtime.top_p,
            seed=config.runtime.seed,
        )
        models = [get_model(model.id, config=generate_config) for model in config.models]
        success, logs = eval_set(
            tasks=tasks,
            model=models,
            log_dir=str(logs_dir),
            retry_attempts=config.runtime.task_retry_attempts,
            retry_immediate=False,
            display="none",
            ctl_server=False,
            epochs=config.runtime.epochs,
            limit=config.runtime.limit,
            fail_on_error=False,
            continue_on_fail=True,
            score_on_error=True,
            time_limit=config.runtime.time_limit_seconds,
            cost_limit=config.runtime.cost_limit_usd,
            max_tasks=max(1, len(config.models)),
            max_samples=config.runtime.max_connections,
            log_dir_allow_dirty=False,
        )
        full_logs = [read_eval_log(log.location) for log in logs]
        manifest["logs"] = [
            {
                "location": _manifest_path(Path(str(log.location)), run_dir),
                "sha256": _local_file_hash(str(log.location)),
                "status": log.status,
                "condition": (log.eval.metadata or {}).get("condition"),
                "requested_model": log.eval.model,
                "resolved_model": (log.samples[0].output.model if log.samples else None),
                "inspect_run_id": log.eval.run_id,
                "eval_set_id": log.eval.eval_set_id,
            }
            for log in full_logs
        ]
        records: list[ResultRecord] = []
        for log in full_logs:
            if log.samples:
                records.extend(
                    records_from_eval_log(
                        log,
                        scorer_name=config.analysis.scorer,
                        source=_manifest_path(Path(str(log.location)), run_dir),
                    )
                )
            else:
                records.extend(
                    _records_for_failed_task(
                        log,
                        config=config,
                        config_path=config_path,
                        scorer_name=config.analysis.scorer,
                        run_dir=run_dir,
                    )
                )
        results_path = run_dir / "results.jsonl"
        write_results(results_path, records)
        summary = compare_conditions(
            records,
            baseline=config.analysis.baseline,
            candidate=config.analysis.candidate,
            bootstrap_samples=config.analysis.bootstrap_samples,
            seed=config.analysis.seed,
        )
        summary_json_path = run_dir / "summary.json"
        summary_markdown_path = run_dir / "summary.md"
        write_json(summary_json_path, summary)
        summary_markdown_path.write_text(render_markdown(summary), encoding="utf-8")
        manifest["status"] = "success" if success else "completed_with_errors"
        manifest["completed_at_utc"] = _utc_now()
        manifest["artifacts"] = {
            "results": {
                "path": "results.jsonl",
                "sha256": sha256_file(results_path),
            },
            "summary_json": {
                "path": "summary.json",
                "sha256": sha256_file(summary_json_path),
            },
            "summary_markdown": {
                "path": "summary.md",
                "sha256": sha256_file(summary_markdown_path),
            },
        }
        write_json(manifest_path, manifest)
        return {
            "status": manifest["status"],
            "run_id": run_id,
            "run_dir": str(run_dir),
            "records": len(records),
            "logs": len(logs),
        }
    except Exception as error:
        manifest["status"] = "failed"
        manifest["completed_at_utc"] = _utc_now()
        manifest["error"] = {"type": type(error).__name__, "message": str(error)}
        write_json(manifest_path, manifest)
        raise
