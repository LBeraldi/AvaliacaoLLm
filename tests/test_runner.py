import json
from pathlib import Path

from avaliacaollm.config import load_experiment_config
from avaliacaollm.results import load_results
from avaliacaollm.runner import prepare_experiment, run_experiment

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEMO_CONFIG = PROJECT_ROOT / "experiments" / "demo.yaml"


def test_demo_config_prepares_and_supports_dry_run() -> None:
    config, config_path = load_experiment_config(DEMO_CONFIG)

    preparation = prepare_experiment(config, config_path=config_path)
    dry_run = run_experiment(config, config_path=config_path, dry_run=True)

    assert config_path == DEMO_CONFIG.resolve()
    assert config.experiment_id == "demo_local"
    assert config.study.synthetic is True
    assert preparation["dataset"]["cases"] == 19
    assert preparation["dataset"]["effective_cases"] == 3
    assert len(preparation["dataset"]["sha256"]) == 64
    assert {entry["condition"] for entry in preparation["prompts"]} == {
        "baseline",
        "universal_v1",
    }
    assert all(len(entry["sha256"]) == 64 for entry in preparation["prompts"])
    assert preparation["estimated_calls"] == {
        "generations": 12,
        "grader_generations": 0,
        "total": 12,
        "note": "Estimativa de chamadas, não de preço; retries podem aumentar o total.",
    }

    assert dry_run["status"] == "dry-run"
    assert dry_run["missing_api_keys"] == []
    assert dry_run["config_sha256"] == preparation["config_sha256"]
    assert dry_run["dataset"] == preparation["dataset"]


def test_run_experiment_completes_mock_matrix(tmp_path: Path) -> None:
    config, config_path = load_experiment_config(DEMO_CONFIG)
    config.output_root = str(tmp_path / "runs")
    config.runtime.limit = 1
    config.runtime.epochs = 1
    config.runtime.max_retries = 0
    config.runtime.task_retry_attempts = 0
    config.analysis.bootstrap_samples = 100

    outcome = run_experiment(config, config_path=config_path)

    assert outcome["status"] == "success"
    assert outcome["logs"] == 2
    assert outcome["records"] == 2

    run_dir = Path(outcome["run_dir"])
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    records = load_results(run_dir / "results.jsonl")

    assert manifest["status"] == "success"
    assert manifest["run_id"] == outcome["run_id"]
    assert len(manifest["logs"]) == 2
    assert {entry["condition"] for entry in manifest["logs"]} == {
        "baseline",
        "universal_v1",
    }
    assert all(entry["status"] == "success" for entry in manifest["logs"])
    assert len(manifest["preparation"]["config_sha256"]) == 64
    assert len(manifest["preparation"]["dataset"]["sha256"]) == 64
    assert all(len(entry["sha256"]) == 64 for entry in manifest["preparation"]["prompts"])

    assert len(records) == 2
    assert {record.condition for record in records} == {"baseline", "universal_v1"}
    assert all(record.run_id == outcome["run_id"] for record in records)
    assert all(record.metadata["synthetic"] is True for record in records)
    assert all(record.status == "success" for record in records)
    assert all(record.prompt_sha256 and len(record.prompt_sha256) == 64 for record in records)
    assert all(record.dataset_sha256 and len(record.dataset_sha256) == 64 for record in records)
    assert all(record.config_sha256 and len(record.config_sha256) == 64 for record in records)

    assert summary["interpretation"]["synthetic_data"] is True
    assert summary["interpretation"]["inference_allowed"] is False
    assert summary["paired_comparison"]["n_paired_cells"] == 1
    assert summary["conditions"]["baseline"]["n"] == 1
    assert summary["conditions"]["universal_v1"]["n"] == 1
