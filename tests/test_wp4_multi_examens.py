import pytest

from src.exam_matching.decision import decide_match


@pytest.mark.parametrize("phrase", [
    "Je veux une IRM du genou droit et une IRM cerebrale",
    "Je veux une radio du thorax et une radio du genou droit",
    "Je veux une IRM du genou droit et une IRM du genou gauche",
    "Je ne veux pas une IRM du genou droit, je veux une radio du thorax",
    "Je veux une IRM du genou droit, mais aussi une IRM du cerveau",
])
def test_multiple_exam_requests_require_clarification(phrase):
    result = decide_match(phrase)

    assert result["status"] == "clarification"
    assert result.get("booking_authorized") is not True
