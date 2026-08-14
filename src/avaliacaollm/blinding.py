from __future__ import annotations

import hashlib
import hmac
import json
from collections.abc import Iterable
from typing import Literal, TypedDict

from avaliacaollm.schemas import ResultRecord

Presentation = Literal["first", "mirror"]


class PublicBlindRow(TypedDict):
    """Linha entregue aos revisores, sem nomes de condição."""

    pair_id: str
    presentation: Presentation
    case_id: str
    input: str
    criterion: str
    response_a: str
    response_b: str
    reviewer: None
    winner: None
    rationale: None


class PrivateBlindKeyRow(TypedDict):
    """Chave privada que permite decodificar uma apresentação cega."""

    pair_id: str
    presentation: Presentation
    provider: str
    model: str
    trial: int
    condition_a: str
    condition_b: str


CellKey = tuple[str, str, str, int]


def _canonical_payload(
    key: CellKey,
    *,
    baseline: str,
    candidate: str,
) -> str:
    case_id, provider, model, trial = key
    return json.dumps(
        {
            "baseline": baseline,
            "candidate": candidate,
            "case_id": case_id,
            "model": model,
            "provider": provider,
            "trial": trial,
        },
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def _pair_id(payload: str, secret: bytes) -> str:
    digest = hmac.new(secret, payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"pair_{digest[:24]}"


def _candidate_first(payload: str, secret: bytes) -> bool:
    assignment = hmac.new(secret, payload.encode("utf-8"), hashlib.sha256).digest()
    return bool(assignment[0] & 1)


def build_blinded_pairs(
    records: Iterable[ResultRecord],
    *,
    baseline: str,
    candidate: str,
    seed: int | None = None,
    secret: bytes | None = None,
) -> tuple[list[PublicBlindRow], list[PrivateBlindKeyRow]]:
    """Cria apresentações A/B cegas e espelhadas para revisão humana.

    A unidade de pareamento é uma tentativa completa identificada por
    ``case_id × provider × model × trial``. As tentativas não são concatenadas nem
    resumidas: cada uma gera um par próprio, preservando a resposta bruta e a
    variabilidade entre execuções para auditoria posterior. Para cada par, a função
    sorteia a ordem inicial com HMAC a partir de ``secret`` e emite uma
    segunda apresentação com A e B trocados, permitindo medir viés de posição.

    ``public_rows`` não contém os nomes das condições. ``private_key_rows`` deve ser
    armazenado separadamente e revela apenas o mapeamento necessário para decodificar
    cada apresentação. A ordem da entrada não altera o resultado. ``seed`` existe
    apenas para testes reproduzíveis e não oferece cegamento criptográfico; na coleta
    real, use um segredo aleatório e mantenha-o fora do pacote dos revisores.

    Raises:
        ValueError: Se as condições forem iguais, não houver registros selecionados,
            uma célula estiver duplicada ou um par estiver incompleto.
    """

    if baseline == candidate:
        raise ValueError("baseline e candidate devem identificar condições diferentes")
    if secret is not None and seed is not None:
        raise ValueError("informe secret ou seed, não ambos")
    if secret is None:
        if seed is None:
            raise ValueError("secret é obrigatório para cegamento real")
        secret = f"diagnostic-seed:{seed}".encode()

    selected = [record for record in records if record.condition in {baseline, candidate}]
    if not selected:
        raise ValueError("não há resultados para as condições selecionadas")

    paired: dict[CellKey, dict[str, ResultRecord]] = {}
    for record in selected:
        key = (record.case_id, record.provider, record.model, record.trial)
        cell = paired.setdefault(key, {})
        if record.condition in cell:
            raise ValueError(
                "resultado duplicado para "
                f"case_id={record.case_id!r}, provider={record.provider!r}, "
                f"model={record.model!r}, trial={record.trial}, "
                f"condition={record.condition!r}"
            )
        cell[record.condition] = record

    incomplete = [
        (key, tuple(sorted({baseline, candidate} - set(cell))))
        for key, cell in sorted(paired.items())
        if baseline not in cell or candidate not in cell
    ]
    if incomplete:
        key, missing = incomplete[0]
        case_id, provider, model, trial = key
        raise ValueError(
            "par incompleto para "
            f"case_id={case_id!r}, provider={provider!r}, model={model!r}, "
            f"trial={trial}; condição ausente: {', '.join(missing)}"
        )

    public_rows: list[PublicBlindRow] = []
    private_key_rows: list[PrivateBlindKeyRow] = []
    seen_pair_ids: set[str] = set()

    for key in sorted(paired):
        cell = paired[key]
        if cell[baseline].input != cell[candidate].input:
            raise ValueError(f"inputs incompatíveis para {key}")
        if cell[baseline].target != cell[candidate].target:
            raise ValueError(f"critérios incompatíveis para {key}")
        payload = _canonical_payload(key, baseline=baseline, candidate=candidate)
        pair_id = _pair_id(payload, secret)
        if pair_id in seen_pair_ids:
            raise ValueError(f"colisão inesperada de pair_id: {pair_id}")
        seen_pair_ids.add(pair_id)

        first_a, first_b = (
            (candidate, baseline) if _candidate_first(payload, secret) else (baseline, candidate)
        )
        presentations: tuple[tuple[Presentation, str, str], ...] = (
            ("first", first_a, first_b),
            ("mirror", first_b, first_a),
        )
        for presentation, condition_a, condition_b in presentations:
            public_rows.append(
                PublicBlindRow(
                    pair_id=pair_id,
                    presentation=presentation,
                    case_id=key[0],
                    input=cell[baseline].input,
                    criterion=cell[baseline].target,
                    response_a=cell[condition_a].response,
                    response_b=cell[condition_b].response,
                    reviewer=None,
                    winner=None,
                    rationale=None,
                )
            )
            private_key_rows.append(
                PrivateBlindKeyRow(
                    pair_id=pair_id,
                    presentation=presentation,
                    provider=key[1],
                    model=key[2],
                    trial=key[3],
                    condition_a=condition_a,
                    condition_b=condition_b,
                )
            )

    return public_rows, private_key_rows
