
from src.exam_matching.confusable_checker import (
    find_confusable_exams,
    check_candidate_confusion
)


def test_confusable_irm_genou():
    results = find_confusable_exams("EX001")

    ids = [item["exam_id"] for item in results]

    assert "EX007" in ids


def test_confusable_scanner_thorax():
    results = find_confusable_exams("EX004")

    ids = [item["exam_id"] for item in results]

    assert "EX006" in ids


def test_confusable_pairs_detected():
    conflicts = check_candidate_confusion(
        ["EX004", "EX006"]
    )

    assert len(conflicts) == 1
    assert conflicts[0]["exam_id_1"] == "EX004"
    assert conflicts[0]["exam_id_2"] == "EX006"


def test_no_confusion_when_single_candidate():
    conflicts = check_candidate_confusion(
        ["EX004"]
    )

    assert conflicts == []


def test_no_confusion_for_unrelated_exams():
    conflicts = check_candidate_confusion(
        ["EX002", "EX009"]
    )

    assert conflicts == []
