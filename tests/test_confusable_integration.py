
from unittest.mock import patch

from src.exam_matching.decision import decide_match


def test_confusable_candidates_require_clarification():
    # Simulation de deux examens confusables
    fake_recognition = {
        "status": "candidates_only",
        "modality": "IRM",
        "region": "Genou",
        "laterality": "Droite",
        "candidates": [
            {
                "exam_id": "EX011",
                "exam_name": "IRM du genou droit",
                "score": 100.0,
            },
            {
                "exam_id": "EX012",
                "exam_name": "IRM du genou gauche",
                "score": 95.0,
            },
        ],
    }

    with patch(
        "src.exam_matching.decision.recognize_exam",
        return_value=fake_recognition
    ), patch(
        "src.exam_matching.decision.filter_by_laterality",
        side_effect=lambda candidates, laterality: candidates
    ):
        result = decide_match("IRM du genou droit")

    assert result["status"] == "clarification"
    assert result["reason"] == (
        "Plusieurs examens confusables possibles"
    )
    assert result["booking_authorized"] is False


def test_clear_exam_remains_matched():
    result = decide_match("Je veux une IRM du genou droit")

    assert result["status"] == "matched"
    assert result["exam"]["exam_id"] == "EX011"
    assert result["requires_confirmation"] is True
    assert result["booking_authorized"] is False
