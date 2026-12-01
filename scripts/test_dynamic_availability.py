
from pathlib import Path
from datetime import datetime
from tempfile import TemporaryDirectory
from contextlib import closing
from hashlib import sha256
from time import perf_counter
import sqlite3

from src.appointment.availability import (
    search_dynamic_availability,
)


REFERENCE = datetime(2026, 12, 1, 13, 30)

passed = 0
latencies = []


def run_tests():

    global passed

    with TemporaryDirectory() as directory:

        db = Path(directory) / "test_agenda.db"

        with closing(sqlite3.connect(db)) as connection:

            connection.execute("""
                CREATE TABLE slots (
                    slot_id INTEGER PRIMARY KEY,
                    exam_id TEXT NOT NULL,
                    start_time TEXT NOT NULL,
                    end_time TEXT NOT NULL,
                    status TEXT NOT NULL
                )
            """)

            rows = [
                (1, "EX002", "2026-11-30T08:00",
                 "2026-11-30T08:30", "available"),

                (2, "EX002", "2026-12-01T10:00",
                 "2026-12-01T10:30", "available"),

                (3, "EX002", "2026-12-01T14:00",
                 "2026-12-01T14:30", "available"),

                (4, "EX002", "2026-12-02T08:00",
                 "2026-12-02T08:30", "available"),

                (5, "EX002", "2026-12-02T10:00",
                 "2026-12-02T10:30", "booked"),

                (6, "EX002", "2026-12-02T11:30",
                 "2026-12-02T12:00", "available"),

                (7, "EX002", "2026-12-02T12:00",
                 "2026-12-02T12:30", "available"),

                (8, "EX002", "2026-12-02T14:00",
                 "2026-12-02T14:30", "available"),

                (9, "EX002", "2026-12-03T09:00",
                 "2026-12-03T09:30", "available"),

                (10, "EX011", "2026-12-02T09:30",
                 "2026-12-02T10:00", "available"),

                (11, "EX002", "2026-12-07T08:00",
                 "2026-12-07T08:30", "available"),

                (12, "EX002", "2026-12-01T13:30",
                 "2026-12-01T14:00", "available"),

                (13, "EX002", "2026-12-02T09:00",
                 "2026-12-02T08:30", "available"),

                (14, "EX002", "invalid",
                 "invalid", "available"),
            ]

            connection.executemany(
                "INSERT INTO slots VALUES (?, ?, ?, ?, ?)",
                rows,
            )

            connection.commit()

        before = sha256(db.read_bytes()).hexdigest()

        def check(
            name,
            exam,
            request,
            expected_status,
            expected_ids,
            limit=20,
            reason=None,
            total=None,
            database=db,
        ):

            global passed

            start = perf_counter()

            result = search_dynamic_availability(
                exam_id=exam,
                request=request,
                reference=REFERENCE,
                limit=limit,
                db_path=database,
            )

            latency = (
                perf_counter() - start
            ) * 1000

            latencies.append(latency)

            ids = [
                slot["slot_id"]
                for slot in result["slots"]
            ]

            assert result["status"] == expected_status, (
                name, result
            )

            assert ids == expected_ids, (
                name, ids, expected_ids
            )

            assert result["booking_authorized"] is False

            assert result["automatic_action_allowed"] is False

            if reason is not None:

                assert result["reason"] == reason

            if total is not None:

                assert result["total_matching"] == total

            passed += 1

            print(
                "PASS:", name,
                "| Slots:", ids,
                "| Latency ms:", round(latency, 3),
            )

        check(
            "All future slots",
            "EX002", "Brain MRI",
            "slots_available",
            [3, 4, 6, 7, 8, 9, 11],
        )

        check(
            "Limit and chronological ordering",
            "EX002", "Brain MRI",
            "slots_available",
            [3, 4, 6],
            limit=3,
            total=7,
        )

        check(
            "Today excludes past and current time",
            "EX002", "Today",
            "slots_available", [3],
        )

        check(
            "Tomorrow EN",
            "EX002", "Tomorrow",
            "slots_available", [4, 6, 7, 8],
        )

        check(
            "Tomorrow FR",
            "EX002", "Demain",
            "slots_available", [4, 6, 7, 8],
        )

        check(
            "Tomorrow TN",
            "EX002", "Ghodwa",
            "slots_available", [4, 6, 7, 8],
        )

        for text in [
            "Tomorrow morning",
            "Demain matin",
            "Ghodwa sbe7",
        ]:

            check(
                text,
                "EX002", text,
                "slots_available", [4, 6],
            )

        for text in [
            "Tomorrow afternoon",
            "Demain apres-midi",
            "Ghodwa ba3d edhohr",
        ]:

            check(
                text,
                "EX002", text,
                "slots_available", [7, 8],
            )

        check(
            "Evening unavailable",
            "EX002", "Tomorrow evening",
            "no_slots_available", [],
        )

        check(
            "Day after tomorrow",
            "EX002", "Day after tomorrow",
            "slots_available", [9],
        )

        check(
            "Next week",
            "EX002", "Next week",
            "slots_available", [11],
        )

        check(
            "This week",
            "EX002", "This week",
            "slots_available", [3, 4, 6, 7, 8, 9],
        )

        check(
            "Explicit ISO date",
            "EX002", "2026-12-03",
            "slots_available", [9],
        )

        check(
            "Exam isolation",
            "EX011", "Tomorrow",
            "slots_available", [10],
        )

        check(
            "Period without date",
            "EX002", "Morning",
            "slots_available", [4, 6, 9, 11],
        )

        check(
            "No alternative date invented",
            "EX002", "2026-12-05",
            "no_slots_available", [],
        )

        check(
            "No slots for exam",
            "EX999", "Tomorrow",
            "no_slots_available", [],
        )

        check(
            "Missing exam",
            None, "Tomorrow",
            "needs_clarification", [],
            reason="exam_required",
        )

        check(
            "Past date",
            "EX002", "Yesterday",
            "needs_clarification", [],
            reason="past_date",
        )

        check(
            "Ambiguous dates",
            "EX002", "Today or tomorrow",
            "needs_clarification", [],
            reason="multiple_dates",
        )

        check(
            "Negated date",
            "EX002", "Not tomorrow",
            "needs_clarification", [],
            reason="ambiguous_temporal_scope",
        )

        check(
            "Ambiguous periods",
            "EX002", "Morning or afternoon",
            "needs_clarification", [],
            reason="multiple_periods",
        )

        check(
            "Unsupported exact time",
            "EX002", "Tomorrow at 10:30",
            "needs_clarification", [],
            reason="exact_time_not_supported",
        )

        check(
            "SQL injection isolation",
            "EX002' OR 1=1 --", "Tomorrow",
            "no_slots_available", [],
        )

        check(
            "Missing database",
            "EX002", "Tomorrow",
            "availability_unavailable", [],
            reason="database_not_found",
            database=Path(directory) / "missing.db",
        )

        broken = Path(directory) / "broken.db"

        broken.write_text(
            "Not a SQLite database",
            encoding="utf-8",
        )

        check(
            "Invalid database",
            "EX002", "Tomorrow",
            "availability_unavailable", [],
            reason="database_error",
            database=broken,
        )

        assert sha256(db.read_bytes()).hexdigest() == before

        print("TEMPORARY DATABASE UNCHANGED.")

    print("\n" + "=" * 70)
    print("SIMULATED PROJECT AGENDA")
    print("=" * 70)

    real_db = Path(
        "data/appointments/appointments.db"
    )

    before = sha256(
        real_db.read_bytes()
    ).hexdigest()

    for exam in [
        "EX002", "EX004", "EX006",
        "EX011", "EX012",
    ]:

        for request in [
            "Tomorrow morning",
            "Demain apres-midi",
            "Ghodwa sbe7",
        ]:

            result = search_dynamic_availability(
                exam_id=exam,
                request=request,
                reference=REFERENCE,
                limit=3,
                db_path=real_db,
            )

            assert result["status"] == "slots_available"

            assert result["booking_authorized"] is False

            assert result["automatic_action_allowed"] is False

            assert all(
                slot["exam_id"] == exam
                for slot in result["slots"]
            )

            assert all(
                slot["start_time"].startswith("2026-12-02")
                for slot in result["slots"]
            )

            lower = result["constraints"]["time_from"]
            upper = result["constraints"]["time_to"]

            assert all(
                lower <= slot["start_time"][11:16] < upper
                for slot in result["slots"]
            )

            assert len(result["slots"]) <= 3

            passed += 1

            print(
                "PASS:", exam,
                "|", request,
                "|", result["slots"],
            )

    assert sha256(
        real_db.read_bytes()
    ).hexdigest() == before

    print("\n" + "=" * 70)
    print("DYNAMIC AVAILABILITY REPORT")
    print("=" * 70)

    print("PASSED:", passed, "/ 45")
    print("FAILED:", 45 - passed)

    assert passed == 45

    print(
        "MEAN TEMPORARY QUERY LATENCY MS:",
        round(sum(latencies) / len(latencies), 3),
    )

    print(
        "MAX TEMPORARY QUERY LATENCY MS:",
        round(max(latencies), 3),
    )

    print("PROJECT DATABASE UNCHANGED.")
    print("ALL AVAILABILITY TESTS PASSED.")


if __name__ == "__main__":
    run_tests()
