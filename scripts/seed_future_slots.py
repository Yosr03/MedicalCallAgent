
from pathlib import Path
from datetime import datetime, timedelta, time
from contextlib import closing
from hashlib import sha256
import sqlite3


DB_PATH = Path("data/appointments/appointments.db")

HORIZON_DAYS = 14

EXAM_SCHEDULES = {
    "EX002": ("08:00", "10:00", "14:00"),
    "EX004": ("08:30", "10:30", "14:30"),
    "EX006": ("09:00", "11:00", "15:00"),
    "EX011": ("09:30", "11:30", "15:30"),
    "EX012": ("10:00", "12:00", "16:00"),
}

DURATION_MINUTES = 30


def fingerprint():

    paths = [
        *Path("src").rglob("*.py"),
        *Path("models").rglob("*.joblib"),
        *Path("data/faq").glob("*.json"),
    ]

    return {
        str(p): sha256(p.read_bytes()).hexdigest()
        for p in paths
        if p.is_file()
    }


def seed_future_slots():

    assert DB_PATH.is_file(), "Database not found"

    protected = fingerprint()

    now = datetime.now()

    backup_dir = Path("backups") / (
        "sqlite_before_future_seed_"
        + now.strftime("%Y%m%d_%H%M%S_%f")
    )

    backup_dir.mkdir(
        parents=True,
        exist_ok=False,
    )

    backup_path = backup_dir / DB_PATH.name

    rows = []

    for offset in range(1, HORIZON_DAYS + 1):

        day = now.date() + timedelta(days=offset)

        if day.weekday() == 6:
            continue

        for exam_id, hours in EXAM_SCHEDULES.items():

            for hour in hours:

                start = datetime.combine(
                    day,
                    time.fromisoformat(hour),
                )

                end = start + timedelta(
                    minutes=DURATION_MINUTES
                )

                if day.weekday() == 5:
                    if end.time() > time(12, 0):
                        continue

                rows.append((
                    exam_id,
                    start.isoformat(timespec="minutes"),
                    end.isoformat(timespec="minutes"),
                    "available",
                ))

    print("=" * 70)
    print("FUTURE SIMULATED AGENDA")
    print("=" * 70)

    print("Current date:", now.date())
    print("Horizon:", HORIZON_DAYS, "days")
    print("Candidate slots:", len(rows))

    with closing(sqlite3.connect(DB_PATH)) as connection:

        connection.execute("PRAGMA foreign_keys = ON")

        assert connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0] == "ok"

        with closing(
            sqlite3.connect(backup_path)
        ) as backup:

            connection.backup(backup)

            assert backup.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0] == "ok"

        print("DATABASE BACKUP:", backup_path)

        try:

            connection.execute("BEGIN IMMEDIATE")

            old_slots = connection.execute("""
                SELECT *
                FROM slots
                ORDER BY slot_id
            """).fetchall()

            old_appointments = connection.execute("""
                SELECT *
                FROM appointments
                ORDER BY appointment_id
            """).fetchall()

            old_count = len(old_slots)

            print("INITIAL SLOTS:", old_count)
            print("INITIAL APPOINTMENTS:", len(old_appointments))

            connection.executemany("""
                INSERT INTO slots (
                    exam_id,
                    start_time,
                    end_time,
                    status
                )
                VALUES (?, ?, ?, ?)
                ON CONFLICT(exam_id, start_time)
                DO NOTHING
            """, rows)

            new_count = connection.execute("""
                SELECT COUNT(*) FROM slots
            """).fetchone()[0]

            current_slots = {
                row[0]: row
                for row in connection.execute(
                    "SELECT * FROM slots"
                ).fetchall()
            }

            assert all(
                current_slots.get(row[0]) == row
                for row in old_slots
            )

            current_appointments = connection.execute("""
                SELECT *
                FROM appointments
                ORDER BY appointment_id
            """).fetchall()

            assert current_appointments == old_appointments

            assert connection.execute(
                "PRAGMA foreign_key_check"
            ).fetchall() == []

            assert connection.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0] == "ok"

            for exam_id, start, end, status in rows:

                exists = connection.execute("""
                    SELECT COUNT(*)
                    FROM slots
                    WHERE exam_id = ?
                      AND start_time = ?
                """, (exam_id, start)).fetchone()[0]

                assert exists == 1

            print("\nEXISTING SLOTS:", old_count)
            print("NEW SLOTS:", new_count - old_count)
            print("TOTAL SLOTS:", new_count)

            print(
                "EXISTING APPOINTMENTS PRESERVED:",
                len(old_appointments)
            )

            print("\nFUTURE AVAILABLE SLOTS BY EXAM:")

            availability = connection.execute("""
                SELECT
                    exam_id,
                    COUNT(*),
                    MIN(start_time),
                    MAX(start_time)
                FROM slots
                WHERE status = 'available'
                  AND start_time > ?
                GROUP BY exam_id
                ORDER BY exam_id
            """, (
                now.isoformat(timespec="minutes"),
            )).fetchall()

            for row in availability:
                print(row)

            # Verify idempotence before committing.

            connection.executemany("""
                INSERT INTO slots (
                    exam_id,
                    start_time,
                    end_time,
                    status
                )
                VALUES (?, ?, ?, ?)
                ON CONFLICT(exam_id, start_time)
                DO NOTHING
            """, rows)

            repeated_count = connection.execute(
                "SELECT COUNT(*) FROM slots"
            ).fetchone()[0]

            assert repeated_count == new_count

            assert fingerprint() == protected

            connection.commit()

        except BaseException:

            connection.rollback()

            print("TRANSACTION ROLLED BACK.")
            raise

    print("\n" + "=" * 70)
    print("FINAL SEED REPORT")
    print("=" * 70)

    print("FUTURE SIMULATED SLOTS CREATED.")
    print("EXISTING SLOTS PRESERVED.")
    print("EXISTING APPOINTMENTS PRESERVED.")
    print("DATABASE INTEGRITY: OK")
    print("IDEMPOTENCE CHECK: OK")
    print("SOURCE FILES UNCHANGED.")
    print("MODELS UNCHANGED.")
    print("NO APPOINTMENT CREATED.")
    print("NO VOICE TEST PERFORMED.")


if __name__ == "__main__":
    seed_future_slots()
