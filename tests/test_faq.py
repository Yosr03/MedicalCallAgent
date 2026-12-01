
import pytest

from src.rag.faq_answer import FAQAnswerEngine


@pytest.fixture(scope="module")
def engine():
    return FAQAnswerEngine()


@pytest.mark.parametrize(
    "question,expected_source",
    [
        ("Quels sont les horaires du centre ?", "FAQ001"),
        ("Où est situé votre centre ?", "FAQ002"),
        ("Quels papiers dois-je apporter ?", "FAQ005"),
    ],
)
def test_faq_known_questions(engine, question, expected_source):
    result = engine.answer(question)

    assert result["status"] == "answered"
    assert result["source"] == expected_source
    assert result["answer"]


@pytest.mark.parametrize(
    "question",
    [
        "Quel est le prix de mon examen ?",
        "Combien coûte une IRM ?",
        "Est-ce que mon examen est remboursé ?",
    ],
)
def test_faq_unsupported_questions(engine, question):
    result = engine.answer(question)

    assert result["status"] == "human_transfer"
    assert result["source"] is None


def test_faq_empty_question(engine):
    result = engine.answer("")

    assert result["status"] == "human_transfer"


def test_faq_result_has_source_and_score(engine):
    result = engine.answer("Quels sont les horaires du centre ?")

    assert result["source"] == "FAQ001"
    assert 0 <= result["score"] <= 1
