from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from typing import Literal, TypedDict, cast

from avaliacaollm.blinding import Presentation

Winner = Literal["A", "B", "tie"]
DecodedWinner = str | Literal["tie"]
RowKey = tuple[str, Presentation]


class PairwiseSummary(TypedDict):
    """Resumo descritivo das apresentações cegas anotadas."""

    total_presentations: int
    total_pairs: int
    candidate_wins: int
    baseline_wins: int
    ties: int
    candidate_win_rate_excluding_ties: float | None
    position_consistency_rate: float


def _required_string(
    row: Mapping[str, object],
    field: str,
    *,
    allow_empty: bool = False,
) -> str:
    value = row.get(field)
    if not isinstance(value, str) or (not allow_empty and not value.strip()):
        suffix = "uma string" if allow_empty else "uma string não vazia"
        raise ValueError(f"o campo {field!r} deve ser {suffix}")
    return value


def _row_key(row: Mapping[str, object]) -> RowKey:
    pair_id = _required_string(row, "pair_id")
    presentation_value = row.get("presentation")
    if presentation_value not in {"first", "mirror"}:
        raise ValueError("presentation deve ser 'first' ou 'mirror'")
    presentation = cast(Presentation, presentation_value)
    return pair_id, presentation


def summarize_pairwise_annotations(
    public_rows: Iterable[Mapping[str, object]],
    private_key_rows: Iterable[Mapping[str, object]],
    *,
    baseline: str,
    candidate: str,
) -> PairwiseSummary:
    """Decodifica e resume julgamentos A/B cegos, sem inferência estatística.

    Vitórias e empates são contados por apresentação, portanto cada par completo
    contribui duas observações: ``first`` e ``mirror``. A consistência posicional é
    calculada por par e vale um quando ambas as apresentações, após decodificadas,
    escolhem a mesma condição. Dois empates também são consistentes; um empate e uma
    vitória não são.

    A função exige correspondência exata entre as linhas públicas e a chave privada,
    uma única linha por ``pair_id × presentation`` e as duas apresentações em cada
    par. ``candidate_win_rate_excluding_ties`` é ``None`` quando todas as
    apresentações terminam empatadas.
    """

    if baseline == candidate:
        raise ValueError("baseline e candidate devem identificar condições diferentes")

    annotations: dict[RowKey, Winner] = {}
    for row in public_rows:
        key = _row_key(row)
        if key in annotations:
            raise ValueError(f"anotação duplicada para {key}")

        winner_value = row.get("winner")
        if winner_value not in {"A", "B", "tie"}:
            raise ValueError("winner deve ser 'A', 'B' ou 'tie'")
        _required_string(row, "reviewer")
        _required_string(row, "rationale", allow_empty=True)
        winner = cast(Winner, winner_value)
        annotations[key] = winner

    if not annotations:
        raise ValueError("não há anotações para resumir")

    key_mapping: dict[RowKey, tuple[str, str]] = {}
    for row in private_key_rows:
        key = _row_key(row)
        if key in key_mapping:
            raise ValueError(f"chave privada duplicada para {key}")

        condition_a = _required_string(row, "condition_a")
        condition_b = _required_string(row, "condition_b")
        if {condition_a, condition_b} != {baseline, candidate}:
            raise ValueError(f"a chave de {key} deve mapear exatamente baseline e candidate")
        key_mapping[key] = (condition_a, condition_b)

    annotation_keys = set(annotations)
    private_keys = set(key_mapping)
    if annotation_keys != private_keys:
        without_key = sorted(annotation_keys - private_keys)
        without_annotation = sorted(private_keys - annotation_keys)
        details = []
        if without_key:
            details.append(f"anotações sem chave: {without_key}")
        if without_annotation:
            details.append(f"chaves sem anotação: {without_annotation}")
        raise ValueError("linhas públicas e chave privada não correspondem; " + "; ".join(details))

    presentations_by_pair: dict[str, set[Presentation]] = defaultdict(set)
    for pair_id, presentation in annotation_keys:
        presentations_by_pair[pair_id].add(presentation)
    for pair_id, presentations in sorted(presentations_by_pair.items()):
        if presentations != {"first", "mirror"}:
            raise ValueError(f"o par {pair_id!r} deve conter as apresentações first e mirror")
        first_a, first_b = key_mapping[(pair_id, "first")]
        mirror_a, mirror_b = key_mapping[(pair_id, "mirror")]
        if (first_a, first_b) != (mirror_b, mirror_a):
            raise ValueError(f"a chave do par {pair_id!r} não espelha A e B")

    decoded_by_pair: dict[str, dict[Presentation, DecodedWinner]] = defaultdict(dict)
    candidate_wins = 0
    baseline_wins = 0
    ties = 0

    for key in sorted(annotation_keys):
        pair_id, presentation = key
        winner = annotations[key]
        condition_a, condition_b = key_mapping[key]
        if winner == "tie":
            decoded: DecodedWinner = "tie"
            ties += 1
        else:
            decoded = condition_a if winner == "A" else condition_b
            if decoded == candidate:
                candidate_wins += 1
            else:
                baseline_wins += 1
        decoded_by_pair[pair_id][presentation] = decoded

    consistent_pairs = sum(
        winners["first"] == winners["mirror"] for winners in decoded_by_pair.values()
    )
    decisive = candidate_wins + baseline_wins

    return PairwiseSummary(
        total_presentations=len(annotations),
        total_pairs=len(presentations_by_pair),
        candidate_wins=candidate_wins,
        baseline_wins=baseline_wins,
        ties=ties,
        candidate_win_rate_excluding_ties=(candidate_wins / decisive if decisive else None),
        position_consistency_rate=consistent_pairs / len(presentations_by_pair),
    )
