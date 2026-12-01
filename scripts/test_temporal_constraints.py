
from datetime import date, datetime

from src.appointment.temporal_constraints import (
    extract_temporal_constraints,
)


REFERENCE = datetime(2026, 12, 1, 13, 30)


def run_tests():

    cases = [
        ("Tomorrow", "2026-12-02", None),
        ("Demain", "2026-12-02", None),
        ("Ghodwa", "2026-12-02", None),

        ("Today", "2026-12-01", None),
        ("Aujourd'hui", "2026-12-01", None),
        ("Lyoum", "2026-12-01", None),

        ("Day after tomorrow", "2026-12-03", None),
        ("Apres-demain", "2026-12-03", None),
        ("Ba3d ghodwa", "2026-12-03", None),

        ("Tomorrow morning", "2026-12-02", "morning"),
        ("Demain matin", "2026-12-02", "morning"),
        ("Ghodwa sbe7", "2026-12-02", "morning"),

        ("Tomorrow afternoon", "2026-12-02", "afternoon"),
        ("Demain apres-midi", "2026-12-02", "afternoon"),
        ("Ghodwa ba3d edhohr", "2026-12-02", "afternoon"),

        ("Tomorrow evening", "2026-12-02", "evening"),
        ("Demain soir", "2026-12-02", "evening"),
        ("Ghodwa lil", "2026-12-02", "evening"),

        ("Next week", "2026-12-07", None),
        ("La semaine prochaine", "2026-12-07", None),
        ("Jem3a jeya", "2026-12-07", None),

        ("This week", "2026-12-01", None),
        ("Cette semaine", "2026-12-01", None),
        ("Jem3a hedhi", "2026-12-01", None),

        ("2026-12-10", "2026-12-10", None),

        ("2026-12-10 morning", "2026-12-10", "morning"),

        ("I want a brain MRI tomorrow morning",
         "2026-12-02", "morning"),

        ("Je veux une IRM du genou droit demain matin",
         "2026-12-02", "morning"),

        ("Nheb naamel IRM lel rokba ghodwa sbe7",
         "2026-12-02", "morning"),

        ("Morning", None, "morning"),
        ("Afternoon", None, "afternoon"),
        ("Sbe7", None, "morning"),
    ]

    total = 0
    passed = 0

    def check(text, conditions):

        nonlocal total, passed

        total += 1

        result = extract_temporal_constraints(
            text,
            reference=REFERENCE,
        )

        valid = all(
            result.get(key) == value
            for key, value in conditions.items()
        )

        valid = (
            valid
            and result["booking_authorized"] is False
            and result["automatic_action_allowed"] is False
        )

        passed += int(valid)

        print(
            "PASS" if valid else "FAIL",
            "|", repr(text),
            "|", result,
        )

    for text, expected_date, expected_period in cases:

        check(text, {
            "status": "parsed",
            "date_from": expected_date,
            "period": expected_period,
        })

    check("Next week", {
        "date_from": "2026-12-07",
        "date_to": "2026-12-13",
    })

    check("This week", {
        "date_from": "2026-12-01",
        "date_to": "2026-12-06",
    })

    check("Tomorrow morning", {
        "time_from": "08:00",
        "time_to": "12:00",
    })

    check("Tomorrow afternoon", {
        "time_from": "12:00",
        "time_to": "18:00",
    })

    check("Tomorrow evening", {
        "time_from": "18:00",
        "time_to": "23:59",
    })

    negative_cases = [
        ("Yesterday", "past_date"),
        ("Hier", "past_date"),
        ("Elbare7", "past_date"),
        ("2026-11-30", "past_date"),
        ("2026-02-30", "invalid_date"),
        ("Tomorrow or today", "multiple_dates"),
        ("Demain ou apres-demain", "multiple_dates"),
        ("Tomorrow or 2026-12-10", "multiple_dates"),
        ("Morning or afternoon", "multiple_periods"),
        ("Not tomorrow", "ambiguous_temporal_scope"),
        ("Pas demain", "ambiguous_temporal_scope"),
        ("Moch ghodwa", "ambiguous_temporal_scope"),
        ("After tomorrow", "ambiguous_temporal_scope"),
        ("Before tomorrow", "ambiguous_temporal_scope"),
        ("Tomorrow at 10:30", "exact_time_not_supported"),
        ("Demain a 10h", "exact_time_not_supported"),
        ("Tomorrow at 9 am", "exact_time_not_supported"),
        ("Next Monday", "unsupported_temporal_expression"),
        ("Lundi prochain", "unsupported_temporal_expression"),
        ("Next month", "unsupported_temporal_expression"),
        ("Ce week-end", "unsupported_temporal_expression"),
        ("10/12/2026", "unsupported_date_format"),
        ("10-12-2026", "unsupported_date_format"),
        ("", "empty_request"),
    ]

    for text, reason in negative_cases:

        check(text, {
            "status": "needs_clarification",
            "reason": reason,
            "date_from": None,
        })

    for text in [
        "I want a brain MRI",
        "Je veux une IRM cerebrale",
        "Nheb naamel IRM lel mokh",
    ]:

        check(text, {
            "status": "no_preference",
            "date_from": None,
            "period": None,
        })

    boundary_cases = [
        (
            "Tomorrow",
            date(2026, 12, 31),
            "2027-01-01",
        ),
        (
            "Tomorrow",
            date(2028, 2, 28),
            "2028-02-29",
        ),
        (
            "Day after tomorrow",
            date(2028, 2, 28),
            "2028-03-01",
        ),
        (
            "Next week",
            date(2026, 12, 6),
            "2026-12-07",
        ),
    ]

    for text, reference, expected in boundary_cases:

        total += 1

        result = extract_temporal_constraints(
            text,
            reference=reference,
        )

        valid = (
            result["status"] == "parsed"
            and result["date_from"] == expected
            and result["booking_authorized"] is False
            and result["automatic_action_allowed"] is False
        )

        passed += int(valid)

        print(
            "PASS" if valid else "FAIL",
            "| Calendar boundary",
            "|", reference,
            "|", result,
        )

    print("\n" + "=" * 70)
    print("TEMPORAL CONSTRAINTS REPORT")
    print("=" * 70)

    print("PASSED:", passed, "/", total)
    print("FAILED:", total - passed)

    assert passed == total

    print("ALL TEMPORAL TESTS PASSED.")


if __name__ == "__main__":
    run_tests()
