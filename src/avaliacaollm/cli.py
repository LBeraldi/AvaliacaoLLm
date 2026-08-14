from __future__ import annotations

import argparse
import importlib.metadata
import json
import os
import secrets
import sys
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from avaliacaollm.blinding import build_blinded_pairs
from avaliacaollm.config import load_experiment_config
from avaliacaollm.dataset import load_cases, sha256_file
from avaliacaollm.inspect_export import export_inspect_logs
from avaliacaollm.results import load_results, write_json, write_results
from avaliacaollm.runner import run_experiment
from avaliacaollm.statistics import compare_conditions, render_markdown


def _validate(args: argparse.Namespace) -> int:
    cases = load_cases(args.dataset)
    payload = {
        "dataset": str(Path(args.dataset).resolve()),
        "cases": len(cases),
        "categories": sorted({case.metadata.category for case in cases}),
        "sha256": sha256_file(args.dataset),
        "prompts": [
            {"path": str(Path(path).resolve()), "sha256": sha256_file(path)} for path in args.prompt
        ],
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def _analyze(args: argparse.Namespace) -> int:
    records = load_results(args.results)
    summary = compare_conditions(
        records,
        baseline=args.baseline,
        candidate=args.candidate,
        bootstrap_samples=args.bootstrap_samples,
        seed=args.seed,
    )
    markdown = render_markdown(summary)
    print(markdown)
    if args.json_output:
        write_json(args.json_output, summary)
    if args.markdown_output:
        output = Path(args.markdown_output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(markdown, encoding="utf-8")
    return 0


def _doctor(_: argparse.Namespace) -> int:
    packages = ["inspect-ai", "pydantic", "pyyaml", "openai", "anthropic", "google-genai"]
    package_status = {}
    for package in packages:
        try:
            package_status[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            package_status[package] = None
    key_status = {
        "OPENAI_API_KEY": bool(os.getenv("OPENAI_API_KEY")),
        "ANTHROPIC_API_KEY": bool(os.getenv("ANTHROPIC_API_KEY")),
        "GOOGLE_API_KEY": bool(os.getenv("GOOGLE_API_KEY")),
        "GEMINI_API_KEY": bool(os.getenv("GEMINI_API_KEY")),
    }
    print(
        json.dumps(
            {
                "python": sys.version.split()[0],
                "packages": package_status,
                "api_keys_present": key_status,
                "note": "Somente a presença das chaves é exibida; valores nunca são lidos.",
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def _export_inspect(args: argparse.Namespace) -> int:
    records = export_inspect_logs(
        args.log,
        condition=args.condition,
        scorer_name=args.scorer,
    )
    write_results(args.output, records, append=args.append)
    print(
        json.dumps(
            {
                "records_exported": len(records),
                "condition_override": args.condition,
                "output": str(Path(args.output).resolve()),
                "append": args.append,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def _run(args: argparse.Namespace) -> int:
    config, config_path = load_experiment_config(args.config)
    result = run_experiment(config, config_path=config_path, dry_run=args.dry_run)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def _write_jsonl(path: str | Path, rows: Iterable[Mapping[str, Any]]) -> None:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="\n") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def _blind_pairs(args: argparse.Namespace) -> int:
    secret = None if args.seed is not None else secrets.token_bytes(32)
    public_rows, private_rows = build_blinded_pairs(
        load_results(args.results),
        baseline=args.baseline,
        candidate=args.candidate,
        seed=args.seed,
        secret=secret,
    )
    first_rows = [row for row in public_rows if row["presentation"] == "first"]
    mirror_rows = [row for row in public_rows if row["presentation"] == "mirror"]
    _write_jsonl(args.output, first_rows)
    _write_jsonl(args.mirror_output, mirror_rows)
    _write_jsonl(args.key_output, private_rows)
    print(
        json.dumps(
            {
                "pairs": len(public_rows) // 2,
                "presentations": len(public_rows),
                "reviewer_batch_a": str(Path(args.output).resolve()),
                "reviewer_batch_b": str(Path(args.mirror_output).resolve()),
                "private_key_output": str(Path(args.key_output).resolve()),
                "assignment": "secret-HMAC" if secret is not None else "deterministic-seed",
                "warning": "Use revisores separados por lote e mantenha a chave privada isolada.",
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="avalia-llm",
        description="Execução e análise reproduzível de avaliações de LLMs.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    run = subparsers.add_parser("run", help="Valida ou executa a matriz experimental completa")
    run.add_argument("--config", "-c", required=True, help="Arquivo YAML/JSON do experimento")
    run.add_argument("--dry-run", action="store_true", help="Valida e estima chamadas sem APIs")
    run.set_defaults(handler=_run)

    validate = subparsers.add_parser("validate", help="Valida dataset e calcula hashes")
    validate.add_argument("--dataset", default="data/development.jsonl")
    validate.add_argument(
        "--prompt",
        action="append",
        default=[],
        help="Prompt a incluir no manifesto; pode ser repetido.",
    )
    validate.set_defaults(handler=_validate)

    analyze = subparsers.add_parser("analyze", help="Compara duas condições pareadas")
    analyze.add_argument("--results", required=True)
    analyze.add_argument("--baseline", default="baseline")
    analyze.add_argument("--candidate", default="universal_v1")
    analyze.add_argument("--bootstrap-samples", type=int, default=5_000)
    analyze.add_argument("--seed", type=int, default=2026)
    analyze.add_argument("--json-output")
    analyze.add_argument("--markdown-output")
    analyze.set_defaults(handler=_analyze)

    doctor = subparsers.add_parser("doctor", help="Verifica dependências e chaves de API")
    doctor.set_defaults(handler=_doctor)

    export = subparsers.add_parser(
        "export-inspect",
        help="Converte logs do Inspect para o JSONL normalizado",
    )
    export.add_argument("--log", action="append", required=True, help="Arquivo ou diretório")
    export.add_argument(
        "--condition",
        help="Override para logs antigos; runs novos registram a condição no próprio log.",
    )
    export.add_argument("--scorer", default="rigor_rules")
    export.add_argument("--output", required=True)
    export.add_argument("--append", action="store_true")
    export.set_defaults(handler=_export_inspect)

    blind = subparsers.add_parser(
        "blind-pairs", help="Gera apresentações A/B e B/A cegas para revisão independente"
    )
    blind.add_argument("--results", required=True)
    blind.add_argument("--baseline", default="baseline")
    blind.add_argument("--candidate", default="universal_v1")
    blind.add_argument(
        "--seed",
        type=int,
        help="Somente para testes reproduzíveis; omitido usa segredo aleatório.",
    )
    blind.add_argument("--output", required=True, help="JSONL público para o lote A")
    blind.add_argument("--mirror-output", required=True, help="JSONL espelhado para o lote B")
    blind.add_argument("--key-output", required=True, help="JSONL privado para decodificação")
    blind.set_defaults(handler=_blind_pairs)
    return parser


def main(argv: list[str] | None = None) -> None:
    load_dotenv(override=False)
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        exit_code = args.handler(args)
    except (OSError, ValueError) as error:
        parser.error(str(error))
        return
    raise SystemExit(exit_code)
