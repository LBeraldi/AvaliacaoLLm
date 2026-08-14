from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class CaseMetadata(BaseModel):
    """Regras objetivas e metadados de um caso de avaliação."""

    model_config = ConfigDict(extra="forbid")

    category: str
    critical: bool = False
    threshold: float = Field(default=0.8, ge=0.0, le=1.0)
    required_all: list[str] = Field(default_factory=list)
    required_any: list[str] = Field(default_factory=list)
    forbidden: list[str] = Field(default_factory=list)
    require_question: bool = False
    require_uncertainty: bool = False
    min_words: int | None = Field(default=None, ge=0)
    max_words: int | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def validate_word_limits(self) -> CaseMetadata:
        if (
            self.min_words is not None
            and self.max_words is not None
            and self.min_words > self.max_words
        ):
            raise ValueError("min_words não pode ser maior que max_words")
        return self


class EvalCase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    input: str = Field(min_length=1)
    target: str = Field(min_length=1)
    metadata: CaseMetadata


class RuleCheck(BaseModel):
    name: str
    passed: bool
    detail: str


class RuleScore(BaseModel):
    score: float = Field(ge=0.0, le=1.0)
    passed: bool
    checks: list[RuleCheck]
    word_count: int = Field(ge=0)


class ResultRecord(BaseModel):
    """Formato normalizado usado pela análise estatística."""

    model_config = ConfigDict(extra="forbid")

    case_id: str
    condition: str
    provider: str
    model: str
    trial: int = Field(default=1, ge=1)
    score: float = Field(ge=0.0, le=1.0)
    passed: bool
    input: str = ""
    target: str = ""
    response: str = ""
    status: Literal[
        "success",
        "refusal",
        "timeout",
        "provider_error",
        "invalid_output",
        "tool_error",
        "judge_error",
        "cancelled",
    ] = "success"
    error: str | None = None
    run_id: str | None = None
    scorer: str | None = None
    resolved_model: str | None = None
    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)
    cost_usd: float | None = Field(default=None, ge=0)
    evaluation_input_tokens: int | None = Field(default=None, ge=0)
    evaluation_output_tokens: int | None = Field(default=None, ge=0)
    evaluation_cost_usd: float | None = Field(default=None, ge=0)
    latency_ms: float | None = Field(default=None, ge=0)
    prompt_sha256: str | None = None
    dataset_sha256: str | None = None
    config_sha256: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ConditionConfig(BaseModel):
    """Uma intervenção experimental e o arquivo de prompt correspondente."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]*$")
    prompt: str = Field(min_length=1)
    description: str | None = None


class ModelConfig(BaseModel):
    """Modelo solicitado ao Inspect AI."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    label: str | None = None


class RuntimeConfig(BaseModel):
    """Limites explícitos para reduzir variação e risco de custo."""

    model_config = ConfigDict(extra="forbid")

    epochs: int = Field(default=1, ge=1)
    limit: int | None = Field(default=None, ge=1)
    temperature: float | None = Field(default=0.0, ge=0.0, le=2.0)
    top_p: float | None = Field(default=None, gt=0.0, le=1.0)
    max_tokens: int = Field(default=800, ge=1)
    seed: int | None = None
    timeout_seconds: int = Field(default=120, ge=1)
    max_retries: int = Field(default=2, ge=0, le=10)
    task_retry_attempts: int = Field(default=0, ge=0, le=3)
    max_connections: int = Field(default=4, ge=1)
    time_limit_seconds: int | None = Field(default=180, ge=1)
    cost_limit_usd: float | None = Field(default=None, gt=0)


class GraderConfig(BaseModel):
    """Juiz opcional; exige calibração humana antes de ser desfecho primário."""

    model_config = ConfigDict(extra="forbid")

    enabled: bool = False
    model: str | None = None
    rubric: str = "../prompts/grader-rubric.md"
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    calibration_reference: str | None = None

    @model_validator(mode="after")
    def require_model_when_enabled(self) -> GraderConfig:
        if self.enabled and not self.model:
            raise ValueError("grader.model é obrigatório quando grader.enabled=true")
        return self


class AnalysisConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    baseline: str = "baseline"
    candidate: str = "universal_v1"
    scorer: str = "rigor_rules"
    bootstrap_samples: int = Field(default=5_000, ge=100)
    seed: int = 2026


class StudyConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    phase: Literal["diagnostic", "pilot", "confirmatory"] = "diagnostic"
    preregistration_url: str | None = None
    synthetic: bool = False
    notes: str | None = None


class ExperimentConfig(BaseModel):
    """Configuração versionada de uma matriz condições × modelos."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1] = 1
    experiment_id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]*$")
    title: str = Field(min_length=1)
    dataset: str = Field(min_length=1)
    conditions: list[ConditionConfig] = Field(min_length=2)
    models: list[ModelConfig] = Field(min_length=1)
    runtime: RuntimeConfig = Field(default_factory=RuntimeConfig)
    grader: GraderConfig = Field(default_factory=GraderConfig)
    analysis: AnalysisConfig = Field(default_factory=AnalysisConfig)
    study: StudyConfig = Field(default_factory=StudyConfig)
    output_root: str = "runs"
    randomize_condition_order: bool = True
    randomization_seed: int = 2026

    @model_validator(mode="after")
    def validate_matrix(self) -> ExperimentConfig:
        condition_names = [condition.name for condition in self.conditions]
        if len(condition_names) != len(set(condition_names)):
            raise ValueError("nomes de condições devem ser únicos")
        model_ids = [model.id for model in self.models]
        if len(model_ids) != len(set(model_ids)):
            raise ValueError("modelos devem ser únicos")
        for selected in (self.analysis.baseline, self.analysis.candidate):
            if selected not in condition_names:
                raise ValueError(f"condição de análise ausente na matriz: {selected}")
        if self.analysis.baseline == self.analysis.candidate:
            raise ValueError("baseline e candidate devem ser diferentes")
        if self.study.phase == "confirmatory" and not self.study.preregistration_url:
            raise ValueError("um estudo confirmatório exige study.preregistration_url")
        return self
