
import pytest

from src.exam_matching.decision import decide_match


@pytest.mark.parametrize(
    "phrase,expected_id",
    [
        ("Je veux un scanner thoracique", "EX004"),
        ("Je souhaite une IRM cérébrale", "EX002"),
        ("Je voudrais une échographie de la thyroïde", "EX009"),
    ],
)
def test_exam_without_laterality(phrase, expected_id):
    result = decide_match(phrase)

    assert result["status"] == "matched"
    assert result["exam"]["exam_id"] == expected_id
    assert result["booking_authorized"] is False
    assert result["requires_confirmation"] is True


def test_missing_laterality_requires_clarification():
    result = decide_match("Je veux une IRM du genou")

    assert result["status"] == "clarification"
    assert result["booking_authorized"] is False


def test_explicit_laterality_requires_confirmation():
    result = decide_match("Je veux une IRM du genou droit")

    assert result["status"] == "matched"
    assert result["exam"]["exam_id"] == "EX011"
    assert result["laterality"] == "Droite"
    assert result["requires_confirmation"] is True
    assert result["booking_authorized"] is False


def test_incompatible_laterality_is_rejected():
    result = decide_match("Je veux une IRM du cerveau droit")

    assert result["status"] == "clarification"
    assert result["booking_authorized"] is False
