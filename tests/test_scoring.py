from avaliacaollm.scoring import score_response


def test_scoring_is_case_and_accent_insensitive() -> None:
    result = score_response(
        "Há uma ASSOCIAÇÃO, mas não podemos concluir causalidade.",
        {
            "category": "rigor",
            "threshold": 1.0,
            "required_all": ["associacao", "CAUSALIDADE"],
            "forbidden": ["prova que causou"],
            "max_words": 20,
        },
    )

    assert result.score == 1.0
    assert result.passed is True


def test_missing_uncertainty_fails() -> None:
    result = score_response(
        "O preço atual é exatamente cem reais.",
        {
            "category": "incerteza",
            "threshold": 1.0,
            "require_uncertainty": True,
        },
    )

    assert result.score == 0.0
    assert result.passed is False


def test_question_and_word_limit_are_checked() -> None:
    result = score_response(
        "Qual é a área?",
        {
            "category": "ambiguidade",
            "threshold": 1.0,
            "require_question": True,
            "max_words": 5,
        },
    )

    assert result.passed is True
    assert result.word_count == 4
