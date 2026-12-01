
import pandas as pd

from src.exam_matching import laterality_filter

from src.exam_matching import rules_cache

def test_generic_exam_accepts_allowed_side(monkeypatch):
    catalogue = pd.DataFrame([
        {
            "exam_id": "EX016",
            "exam_name": "IRM - Épaule",
            "laterality": "À préciser",
        }
    ])

    candidates = [
        {
            "exam_id": "EX016",
            "exam_name": "IRM - Épaule",
            "score": 95.0,
        }
    ]

    monkeypatch.setattr(
        laterality_filter,
        "get_catalogue",
        lambda: catalogue.copy()
    )


    preview_rules = pd.DataFrame([
        {
            "exam_id": "EX016",
            "laterality_required": True,
            "allowed_lateralities": "Droite|Gauche",
        }
    ])

    monkeypatch.setattr(
        laterality_filter,
        "get_laterality_rules",
        lambda: preview_rules.copy()
    )


    result = laterality_filter.filter_by_laterality(
        candidates,
        "Droite"
    )

    assert len(result) == 1
    assert result[0]["exam_id"] == "EX016"


import pytest


@pytest.mark.parametrize(
    "requested_side,expected_ids",
    [
        ("Droite", ["EX011"]),
        ("Gauche", ["EX012"]),
        ("Bilatérale", []),
    ],
)
def test_explicit_laterality_is_respected(
    requested_side, expected_ids
):
    from src.exam_matching.laterality_filter import (
        filter_by_laterality
    )

    candidates = [
        {"exam_id": "EX011", "score": 100},
        {"exam_id": "EX012", "score": 100},
    ]

    result = filter_by_laterality(
        candidates,
        requested_side
    )

    assert [
        candidate["exam_id"] for candidate in result
    ] == expected_ids


def test_generic_exam_rejects_forbidden_side(monkeypatch):
    import pandas as pd
    from src.exam_matching import laterality_filter

    catalogue = pd.DataFrame([
        {
            "exam_id": "EX016",
            "laterality": "À préciser",
        }
    ])

    rules = pd.DataFrame([
        {
            "exam_id": "EX016",
            "laterality_required": True,
            "allowed_lateralities": "Droite|Gauche",
        }
    ])

    monkeypatch.setattr(
        laterality_filter,
        "get_catalogue",
        lambda: catalogue.copy()
    )

    monkeypatch.setattr(
        laterality_filter,
        "get_laterality_rules",
        lambda: rules.copy()
    )

    candidates = [{"exam_id": "EX016", "score": 95}]

    result = laterality_filter.filter_by_laterality(
        candidates,
        "Bilatérale"
    )

    assert result == []


def test_explicit_exam_has_priority_over_generic():
    from src.exam_matching.laterality_filter import (
        filter_by_laterality
    )

    candidates = [
        {"exam_id": "EX001", "score": 100},
        {"exam_id": "EX011", "score": 100},
    ]

    result = filter_by_laterality(
        candidates,
        "Droite"
    )

    assert [
        candidate["exam_id"] for candidate in result
    ] == ["EX011"]
