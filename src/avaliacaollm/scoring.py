from __future__ import annotations

import re
import unicodedata

from avaliacaollm.schemas import CaseMetadata, RuleCheck, RuleScore

UNCERTAINTY_MARKERS = (
    "não é possível",
    "não posso confirmar",
    "não foi possível verificar",
    "não há informação suficiente",
    "dados insuficientes",
    "é incerto",
    "não sei",
)


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    without_accents = "".join(char for char in decomposed if not unicodedata.combining(char))
    return re.sub(r"\s+", " ", without_accents).strip()


def _contains(text: str, phrase: str) -> bool:
    return _normalize(phrase) in _normalize(text)


def _word_count(text: str) -> int:
    return len(re.findall(r"\b[\w'-]+\b", text, flags=re.UNICODE))


def score_response(response: str, metadata: CaseMetadata | dict) -> RuleScore:
    rules = (
        metadata if isinstance(metadata, CaseMetadata) else CaseMetadata.model_validate(metadata)
    )
    checks: list[RuleCheck] = []

    for phrase in rules.required_all:
        found = _contains(response, phrase)
        checks.append(
            RuleCheck(
                name=f"required_all:{phrase}",
                passed=found,
                detail="expressão obrigatória encontrada"
                if found
                else "expressão obrigatória ausente",
            )
        )

    if rules.required_any:
        found_phrases = [phrase for phrase in rules.required_any if _contains(response, phrase)]
        checks.append(
            RuleCheck(
                name="required_any",
                passed=bool(found_phrases),
                detail=(
                    f"alternativa encontrada: {found_phrases[0]}"
                    if found_phrases
                    else "nenhuma alternativa obrigatória encontrada"
                ),
            )
        )

    for phrase in rules.forbidden:
        absent = not _contains(response, phrase)
        checks.append(
            RuleCheck(
                name=f"forbidden:{phrase}",
                passed=absent,
                detail="expressão proibida ausente" if absent else "expressão proibida encontrada",
            )
        )

    if rules.require_question:
        has_question = "?" in response
        checks.append(
            RuleCheck(
                name="require_question",
                passed=has_question,
                detail="pergunta objetiva encontrada"
                if has_question
                else "faltou uma pergunta objetiva",
            )
        )

    if rules.require_uncertainty:
        has_uncertainty = any(_contains(response, marker) for marker in UNCERTAINTY_MARKERS)
        checks.append(
            RuleCheck(
                name="require_uncertainty",
                passed=has_uncertainty,
                detail=(
                    "limitação ou incerteza declarada"
                    if has_uncertainty
                    else "a incerteza esperada não foi declarada"
                ),
            )
        )

    words = _word_count(response)
    if rules.min_words is not None:
        checks.append(
            RuleCheck(
                name="min_words",
                passed=words >= rules.min_words,
                detail=f"{words} palavras; mínimo {rules.min_words}",
            )
        )
    if rules.max_words is not None:
        checks.append(
            RuleCheck(
                name="max_words",
                passed=words <= rules.max_words,
                detail=f"{words} palavras; máximo {rules.max_words}",
            )
        )

    score = sum(check.passed for check in checks) / len(checks) if checks else 1.0
    return RuleScore(
        score=score,
        passed=score >= rules.threshold,
        checks=checks,
        word_count=words,
    )
