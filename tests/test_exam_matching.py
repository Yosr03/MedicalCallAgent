
import pytest

from src.exam_matching.matcher import (
    detect_modality,
    detect_region,
    detect_laterality,
    recognize_exam,
)
from src.exam_matching.decision import decide_match


@pytest.mark.parametrize("phrase,expected", [
    ("IRM du genou", ["IRM"]),
    ("scanner des poumons", ["Scanner"]),
    ("radio du thorax", ["Radio"]),
])
def test_modality(phrase, expected):
    assert detect_modality(phrase) == expected


@pytest.mark.parametrize("phrase,expected", [
    ("scanner des poumons", ["Thorax"]),
    ("IRM du genou", ["Genou"]),
    ("echographie de la thyroide", ["Thyroïde"]),
])
def test_region(phrase, expected):
    assert detect_region(phrase) == expected


@pytest.mark.parametrize("phrase,expected", [
    ("IRM du genou droit", ["Droite"]),
    ("radio du genou gauche", ["Gauche"]),
    ("IRM du genou", []),
])
def test_laterality(phrase, expected):
    assert detect_laterality(phrase) == expected


@pytest.mark.parametrize("phrase,exam_id", [
    ("IRM du genou droit", "EX011"),
    ("scanner des poumons", "EX004"),
    ("radio du thorax", "EX006"),
    ("echographie de la thyroide", "EX009"),
])
def test_recognition(phrase, exam_id):
    result = recognize_exam(phrase)
    assert result["candidates"]
    assert result["candidates"][0]["exam_id"] == exam_id


@pytest.mark.parametrize("phrase,expected_status", [
    ("IRM du genou droit", "matched"),
    ("IRM du genou", "clarification"),
    ("IRM", "clarification"),
    ("scanner du genou", "clarification"),
    ("IRM du genou droit et gauche", "clarification"),
    ("IRM du cerveau droit", "clarification"),
    ("scanner du thorax gauche", "clarification"),
    ("radio du genou gauche", "matched"),
])
def test_decision(phrase, expected_status):
    result = decide_match(phrase)

    assert result["status"] == expected_status

    if result["status"] == "matched":
        assert result["requires_confirmation"] is True
        assert result["booking_authorized"] is False



@pytest.mark.parametrize(
    "phrase,expected_status,expected_id,expected_laterality",
    [
        ("Je souhaite une mammo",
         "clarification", None, None),

        ("Je souhaite une mammographie bilatérale",
         "matched", "EX010", "Bilatérale"),

        ("Je souhaite une mammographie du sein gauche",
         "matched", "EX015", "Gauche"),

        ("Je souhaite une mammographie du sein droit",
         "clarification", None, None),
    ]
)
def test_mammography_safety(
    phrase,
    expected_status,
    expected_id,
    expected_laterality
):
    result = decide_match(phrase)

    assert result["status"] == expected_status

    # Aucune réservation automatique
    assert result.get("booking_authorized") is False

    if expected_status == "matched":
        assert result["exam"]["exam_id"] == expected_id
        assert result["laterality"] == expected_laterality
        assert result["requires_confirmation"] is True
