
import csv
import sqlite3

from pathlib import Path
from datetime import datetime, timedelta, time
from contextlib import closing

HORIZON_DAYS = 90

DURATION_MINUTES = {
    "IRM-01": 60,
    "CT-01": 45,
    "RADIO-01": 30,
    "ECHO-01": 45,
    "MAMMO-01": 30,
}

def generate_agenda(db_path, horizon=HORIZON_DAYS, reference=None):

    if not isinstance(horizon, int) or not 1 <= horizon <= 365:
        raise ValueError("Invalid horizon")

    now = reference or datetime.now()

    catalogue = Path("data/exams/catalogue_examens.csv")

    with catalogue.open(
        encoding="utf-8-sig", newline=""
    ) as f:

        dialect = csv.Sniffer().sniff(
            f.read(4096), delimiters=",;"
        )
        f.seek(0)

        exams = list(csv.DictReader(f, dialect=dialect))

    assert exams and "available" in exams[0]

    enabled = {
        row["exam_id"]
        for row in exams
        if row["available"].strip().casefold()
        in {"true", "1", "yes", "oui"}
    }

    assert enabled, "No enabled exams"

    with closing(sqlite3.connect(db_path)) as conn:

        conn.execute("PRAGMA foreign_keys = ON")

        with conn:

            conn.execute("BEGIN IMMEDIATE")

            old_appointments = conn.execute("""
                SELECT * FROM appointments
                ORDER BY appointment_id
            """).fetchall()

            resources = dict(conn.execute("""
                SELECT exam_id, resource_id
                FROM exam_resources
            """).fetchall())

            assert enabled.issubset(resources)

            holidays = {
                row[0] for row in conn.execute("""
                    SELECT month_day FROM fixed_holidays
                """)
            }

            exceptions = conn.execute("""
                SELECT start_time, end_time, resource_id
                FROM calendar_exceptions
            """).fetchall()

            exceptions = [
                (
                    datetime.fromisoformat(start),
                    datetime.fromisoformat(end),
                    resource
                )
                for start, end, resource in exceptions
            ]

            before = conn.execute("""
                SELECT COUNT(*) FROM slots
            """).fetchone()[0]


            conn.execute("""
                DELETE FROM slots
                WHERE status = 'available'
                  AND datetime(start_time) > datetime(?)
                  AND slot_id NOT IN (
                      SELECT slot_id FROM appointments
                  )
                  AND NOT EXISTS (
                      SELECT 1
                      FROM appointment_history h
                      WHERE h.old_slot_id = slots.slot_id
                         OR h.new_slot_id = slots.slot_id
                  )
            """, (now.isoformat(),))

            before = conn.execute(
                "SELECT COUNT(*) FROM slots"
            ).fetchone()[0]

            rows = []

            for offset in range(horizon):

                day = now.date() + timedelta(days=offset)

                if day.weekday() == 6:
                    continue

                if day.strftime("%m-%d") in holidays:
                    continue


                sessions = [(8, 12)]

                if day.weekday() < 5:
                    sessions.append((14, 17))

                for exam_id in sorted(enabled):

                    resource = resources[exam_id]

                    duration = timedelta(
                        minutes=DURATION_MINUTES[resource]
                    )

                    for hour_from, hour_to in sessions:

                        start = datetime.combine(
                            day, time(hour_from)
                        )

                        closing_time = datetime.combine(
                            day, time(hour_to)
                        )

                        while start + duration <= closing_time:

                            end = start + duration

                            blocked = any(
                                (r is None or r == resource)
                                and a < end
                                and start < b
                                for a, b, r in exceptions
                            )

                            if start > now and not blocked:

                                rows.append((
                                    exam_id,
                                    start.isoformat(timespec="minutes"),
                                    end.isoformat(timespec="minutes"),
                                    "available"
                                ))

                            start += duration

            conn.executemany("""
                INSERT INTO slots (
                    exam_id, start_time, end_time, status
                )
                VALUES (?, ?, ?, ?)
                ON CONFLICT(exam_id, start_time)
                DO NOTHING
            """, rows)

            after = conn.execute("""
                SELECT COUNT(*) FROM slots
            """).fetchone()[0]

            assert conn.execute("""
                SELECT * FROM appointments
                ORDER BY appointment_id
            """).fetchall() == old_appointments

            assert conn.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0] == "ok"

            assert conn.execute(
                "PRAGMA foreign_key_check"
            ).fetchall() == []

    return {
        "enabled_exams": len(enabled),
        "horizon_days": horizon,
        "new_slots": after - before,
        "total_slots": after,
        "appointments_preserved": len(old_appointments)
    }

if __name__ == "__main__":
    print(generate_agenda(
        Path("data/appointments/appointments.db")
    ))
