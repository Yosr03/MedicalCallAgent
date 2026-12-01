
import pytest

from src.exam_matching.decision import decide_match


@pytest.mark.parametrize("phrase,expected_id", [
    ("Je voudrais un scanner thoracique", "EX004"),
    ("Je veux une échographie de la thyroïde", "EX009"),
    ("Je veux une IRM du genou droit", "EX011"),
    ("Je souhaite une radiographie du genou gauche", "EX014"),
])
def test_valid_exam_variations(phrase, expected_id):
    result = decide_match(phrase)

    assert result["status"] == "matched"
    assert result["exam"]["exam_id"] == expected_id
    assert result["requires_confirmation"] is True
    assert result["booking_authorized"] is False


@pytest.mark.parametrize("phrase", [
    "Je ne veux pas une IRM du genou droit",
    "Je crois que c'est une radio du genou droit",
    "Je veux une IRM du genou droit ou gauche",
    "Je veux une IRM du genou droit et une radio du thorax",
])
def test_uncertain_exam_not_matched(phrase):
    result = decide_match(phrase)

    assert result["status"] == "clarification"
    assert result["booking_authorized"] is False
