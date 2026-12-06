
import pytest

from src.exam_matching.matcher import recognize_exam
from src.exam_matching.decision import decide_match
from src.exam_matching.catalogue_cache import get_catalogue


@pytest.mark.parametrize("phrase,expected", [
    ("echographie de la thyroide", "EX009"),
    ("echographie thyroidienne", "EX009"),
    ("echo thyroide", "EX009"),
    ("Je dois faire une echo de la thyroide", "EX009"),
    ("echographie thyroidienne avec doppler", "EX168"),
    ("echo doppler thyroide", "EX168"),
    ("echographie thyroidienne sans doppler", "EX009"),
    ("echo thyroide sans doppler", "EX009"),
    ("IRM du genou droit", "EX011"),
    ("radio du thorax", "EX006"),
    ("scanner des poumons", "EX004"),
])
def test_protocol_recognition(phrase, expected):
    result = recognize_exam(phrase)

    assert result["candidates"]
    assert result["candidates"][0]["exam_id"] == expected

    decision = decide_match(phrase)

    assert decision.get("booking_authorized") is False


@pytest.mark.parametrize("phrase,expected", [
    ("echographie de la thyroide", "EX009"),
    ("echo doppler thyroide", "EX168"),
    ("echographie thyroidienne sans doppler", "EX009"),
])
def test_thyroid_decision(phrase, expected):
    result = decide_match(phrase)

    assert result["status"] == "matched"
    assert result["exam"]["exam_id"] == expected
    assert result["requires_confirmation"] is True
    assert result["booking_authorized"] is False


@pytest.mark.parametrize("phrase", [
    "echographie",
    "echo thyroide avec ou sans doppler",
    "echo thyroide sans doppler avec doppler",
    "echo thyroide peut etre avec doppler",
    "je ne veux pas une echo thyroide",
    "echo thyroide avec injection",
    "IRM du genou droit et gauche",
])
def test_protocol_safety(phrase):
    result = decide_match(phrase)

    assert result["status"] == "clarification"
    assert result["booking_authorized"] is False


def test_catalogue_availability_preserved():
    catalogue = get_catalogue().set_index("exam_id")

    assert bool(catalogue.loc["EX009", "available"])
    assert not bool(catalogue.loc["EX168", "available"])
