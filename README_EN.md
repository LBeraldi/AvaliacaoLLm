# AvaliacaoLLM

*[Leia em português](README.md)*

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.21980030.svg)](https://doi.org/10.5281/zenodo.21980030)

Functional MVP to measure, compare, and improve LLM responses with a reproducible,
multi-provider protocol suitable for academic research.

The project runs the same battery of cases under different conditions — by default, a minimal
instruction and the **Universal Prompt for Rigor and Efficiency v1.0.0** — and preserves
responses, failures, usage, hashes, logs, and environment in an auditable run package.

> The software measures what the protocol defines; it does not by itself prove that a prompt
> improves "any AI". The included dataset is synthetic and the lexical scorer is only a
> diagnostic proxy.

## What already works

- `conditions × models` matrix in a single command, via Inspect AI.
- OpenAI, Anthropic, Google, and any Inspect-compatible adapter.
- Dry-run with validation, hashes, required keys, and call estimation.
- Explicit limits for tokens, time, concurrency, retries, and cost.
- Manifest with configuration, Git, Python, packages, `uv.lock`, models, and artifacts.
- Responses and errors normalized to JSONL; raw logs remain in `.eval`.
- Attempts aggregated within `case × model × condition`, with per-case bootstrap.
- Results per model, usage, latency, cost, and veto for critical regressions.
- Blind A/B with HMAC assignment and two mirrored batches for distinct reviewers.
- Optional LLM judge, versioned rubric, and calibration lock.
- Zenodo prompt preserved byte-for-byte, with verifiable license and provenance.

## Stack

- Python 3.11+
- [Inspect AI](https://inspect.aisi.org.uk/) for execution, providers, and logs
- Pydantic for schemas and validation
- YAML for versionable configuration
- `uv` for environment and lockfile
- Pytest, Ruff, and Pyright for quality

This layer avoids coupling the study directly to a single provider's SDK. Available identifiers
and features still depend on the account and adapter used.

## Quick start — no API, no cost

In PowerShell, from the project root:

```powershell
python -m pip install --user uv
python -m uv sync --frozen --all-extras

python -m uv run avalia-llm doctor
python -m uv run avalia-llm run --config experiments/demo.yaml --dry-run
python -m uv run avalia-llm run --config experiments/demo.yaml
```

The demo uses `mockllm/model`. It validates the full pipeline but does not produce empirical
evidence.

Each run creates:

```text
runs/<run_id>/
├── manifest.json
├── logs/*.eval
├── results.jsonl
├── summary.json
└── summary.md
```

`runs/` is in `.gitignore`, since responses and logs may contain sensitive data.

## Running a real pilot

1. Copy the configuration and replace the placeholders with the models available in your
   account:

```powershell
Copy-Item experiments/pilot.example.yaml experiments/pilot.yaml
```

2. Copy `.env.example` to `.env` and fill in only the providers you use:

```dotenv
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
GOOGLE_API_KEY=
# or GEMINI_API_KEY=
```

3. Do a dry-run before any paid call:

```powershell
python -m uv run avalia-llm run --config experiments/pilot.yaml --dry-run
```

4. Check models, number of calls, hashes, `cost_limit_usd`, and other limits; then run:

```powershell
python -m uv run avalia-llm run --config experiments/pilot.yaml
```

Common Inspect prefixes:

```text
openai/<snapshot-or-model>
anthropic/<snapshot-or-model>
google/<snapshot-or-model>
```

Prefer immutable snapshots. A seed does not guarantee API determinism and may not be accepted by
every provider; keep `runtime.seed: null` when comparing heterogeneous adapters.

## Experiment configuration

Files under `experiments/` define:

- dataset and conditions;
- models and labels;
- number of attempts and generation parameters;
- operational limits;
- scorer, bootstrap, and analytical seed;
- study phase and preregistration;
- artifact directory.

Relative paths are resolved against the YAML file itself, not against the directory the command
was invoked from. The schema rejects unknown fields and inconsistent matrices.

## Scorers

### Structural proxy

`rigor_rules` looks for expressions, questions, uncertainty markers, and word limits defined in
the cases. This helps test the software and diagnose format, but can produce false positives and
negatives. The pipeline automatically flags:

```json
{"scorer_kind":"structural_proxy","valid_for_primary_outcome":false}
```

Therefore, a positive interval from this scorer cannot be turned into a conclusion of "more
rigor", "less hallucination", or "better quality".

### Optional LLM judge

Example configuration:

```yaml
grader:
  enabled: true
  model: google/<judge-model>
  rubric: ../prompts/grader-rubric.md
  temperature: 0.0
  calibration_reference: docs/calibration-v1.md

analysis:
  scorer: model_graded_qa
```

The rubric requires `GRADE: C`, `GRADE: P`, or `GRADE: I`. For a primary outcome, calibrate the
judge against independent human evaluations and record the reference; ideally use a different
model family from the one that generated the response. The calibration flag in the YAML is
provenance, not automatic evidence of validity.

## Blind A/B evaluation

After generating real results, create two mirrored batches and a private key:

```powershell
python -m uv run avalia-llm blind-pairs `
  --results runs/<run_id>/results.jsonl `
  --output runs/<run_id>/review/batch-a.jsonl `
  --mirror-output runs/<run_id>/review/batch-b.jsonl `
  --key-output runs/<run_id>/private/blinding-key.jsonl
```

- Deliver each batch to different reviewers.
- Do not share the key before annotations are frozen.
- Fill in `reviewer`, `winner` (`A`, `B`, or `tie`), and `rationale`.
- The question and criterion travel with the responses; condition, provider, and model stay
  hidden.

Mirroring allows measuring position instability. It does not replace reviewer training, double
annotation, agreement, and adjudication.

## Analysis of normalized results

To recompute the report without repeating calls:

```powershell
python -m uv run avalia-llm analyze `
  --results runs/<run_id>/results.jsonl `
  --baseline baseline `
  --candidate universal_v1 `
  --json-output runs/<run_id>/summary-reproduced.json `
  --markdown-output runs/<run_id>/summary-reproduced.md
```

The comparator:

1. aggregates attempts within each `case × model × condition`;
2. computes the difference for each paired cell;
3. aggregates models within the case;
4. bootstraps using `case_id` as the cluster;
5. rejects incompatible provenance;
6. applies a veto if any critical cell regresses;
7. blocks confirmatory decisions with synthetic data, missing pairs, imbalance, incomplete
   provenance, or a scorer invalid for the primary outcome.

Per-category analyses are labeled exploratory. For a confirmatory paper, follow the preregistered
method; a mixed/hierarchical model may be more appropriate than the MVP's summary.

## Recommended academic workflow

1. Use `data/development.jsonl` only for debugging and piloting.
2. Create confirmatory cases without deriving them from the prompt's own wording.
3. Do expert review, a datasheet, and a power analysis.
4. Fill in and register `docs/PREREGISTRATION_TEMPLATE.md`.
5. Freeze dataset, rubric, config, code, and lockfile by hash.
6. Run pre-specified snapshots, preserving errors and timeouts.
7. Do a blind, double, calibrated evaluation.
8. Report quality and efficiency separately, including the cost of the prompt's extra tokens.
9. Publish deviations, null results, limitations, and conflicts of interest.
10. Mint a DOI of your own for the study/software; the prompt's DOI identifies only the
    intervention.

Main documents (in Portuguese):

- [Method](docs/METHOD.md)
- [Preregistration template](docs/PREREGISTRATION_TEMPLATE.md)
- [Data dictionary](docs/DATA_DICTIONARY.md)
- [Reproducibility](docs/REPRODUCIBILITY.md)
- [Development dataset datasheet](data/README.md)
- [Prompt provenance](provenance/prompt-universal-v1.0.0.json)

## Canonical prompt and DOI

`prompts/universal-v1.0.0.md` is a byte-for-byte copy of the published version's `PROMPT.md`:

```text
Version DOI: 10.5281/zenodo.21876589
Concept DOI: 10.5281/zenodo.21876588
SHA-256: 9378b68ba2cf4b83cc4e92c41dffe7d3795171bc35c77a1b6b0f39cf008e97a8
```

Verification in PowerShell:

```powershell
(Get-FileHash prompts/universal-v1.0.0.md -Algorithm SHA256).Hash.ToLowerInvariant()
```

Citation:

> Lustosa Sobrinho, R. (2026). *Universal Prompt for Rigor and Efficiency (Prompt Universal de
> Rigor e Eficiência)* (Version v1.0.0) [Computer software]. Zenodo.
> <https://doi.org/10.5281/zenodo.21876589>

The prompt remains under CC BY 4.0; the AvaliacaoLLM code is under MIT. See `NOTICE.md`,
`LICENSES/`, and `CITATION.cff`.

### How to cite AvaliacaoLLM

```text
DOI for this version (v0.1.1): 10.5281/zenodo.21980031
Concept DOI (always the latest version): 10.5281/zenodo.21980030
```

> Lustosa Sobrinho, R. (2026). *AvaliacaoLLM: avaliação mensurável e reproduzível de respostas de
> LLMs* (Version v0.1.1) [Computer software]. Zenodo. <https://doi.org/10.5281/zenodo.21980031>

Cite the software and the Universal Prompt separately — they are distinct artifacts with
different DOIs, and the prompt's DOI identifies only the intervention, not the measurement
instrument.

## Code verification

```powershell
python -m uv run pytest
python -m uv run ruff check .
python -m uv run ruff format --check .
python -m uv run pyright
```

## Limitations

- Results via API do not automatically represent ChatGPT, Claude.ai, or Gemini, which may use
  additional instructions, memory, tools, and policies.
- Parameters with the same name are not necessarily equivalent across providers.
- Aliases and external models can change; preserve the date, resolved snapshot, and logs.
- LLM judges may favor position, length, style, or their own model family.
- Provider responses and terms of use need to be reviewed before any public deposit.
- The runner shuffles tasks but does not by itself implement every possible temporal design.
