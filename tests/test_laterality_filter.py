
from src.exam_matching.matcher import recognize_exam
from src.exam_matching.laterality_filter import filter_by_laterality


def test_laterality_filter():
    cases = [
        ("IRM du genou droit", "EX011"),
        ("IRM du genou gauche", "EX012"),
        ("radio du genou droit", "EX013"),
        ("radio du genou gauche", "EX014"),
        ("mammographie du sein gauche", "EX015"),
        ("mammographie bilatérale", "EX010"),
    ]

    for phrase, expected_id in cases:
        result = recognize_exam(phrase)

        filtered = filter_by_laterality(
            result["candidates"],
            result["laterality"]
        )

        ids = [exam["exam_id"] for exam in filtered]

        assert ids == [expected_id], (
            f"{phrase}: attendu {expected_id}, obtenu {ids}"
        )
