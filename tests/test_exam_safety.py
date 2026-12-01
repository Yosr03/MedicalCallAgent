
import pytest

from src.exam_matching.decision import decide_match


@pytest.mark.parametrize("phrase", [
    "Je ne veux pas une IRM du genou droit",
    "Je veux une IRM du genou droit ou gauche",
    "Je crois que c'est une radio du genou droit",
    "Je veux une IRM du genou droit et une radio du thorax",
    "Je voulais une IRM du genou gauche, finalement droit",
    "Je souhaite une mammographie, mais je ne sais pas laquelle",
    "Je veux une radio du genou droit, pas gauche",
])
def test_ambiguous_exam_requires_clarification(phrase):
    result = decide_match(phrase)

    assert result["status"] == "clarification"
    assert result["exam"] is None
    assert result["booking_authorized"] is False


@pytest.mark.parametrize("phrase,expected_id", [
    ("Je veux une IRM du genou droit", "EX011"),
    ("Je veux une IRM du genou gauche", "EX012"),
    ("Je veux une radio du genou droit", "EX013"),
    ("Je veux une radio du genou gauche", "EX014"),
    ("Je souhaite une mammographie bilatérale", "EX010"),
    ("Je souhaite une mammographie du sein gauche", "EX015"),
])
def test_clear_exam_requires_confirmation(phrase, expected_id):
    result = decide_match(phrase)

    assert result["status"] == "matched"
    assert result["exam"]["exam_id"] == expected_id
    assert result["requires_confirmation"] is True
    assert result["booking_authorized"] is False
