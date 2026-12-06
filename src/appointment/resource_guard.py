
import csv
import sqlite3
from pathlib import Path
from contextlib import closing

RESOURCES = {
    "irm": "IRM-01",
    "scanner": "CT-01",
    "radio": "RADIO-01",
    "radiographie": "RADIO-01",
    "\u00e9chographie": "ECHO-01",
    "echographie": "ECHO-01",
    "mammographie": "MAMMO-01",
}

def install_resource_guard(db_path):
    catalogue = Path("data/exams/catalogue_examens.csv")

    with catalogue.open(
        encoding="utf-8-sig", newline=""
    ) as f:
        dialect = csv.Sniffer().sniff(
            f.read(4096), delimiters=",;"
        )
        f.seek(0)
        rows = list(csv.DictReader(f, dialect=dialect))

    mapping = [
        (
            row["exam_id"],
            RESOURCES[row["modality"].strip().casefold()]
        )
        for row in rows
    ]

    with closing(sqlite3.connect(db_path)) as conn:
        conn.execute("PRAGMA foreign_keys = ON")

        with conn:
            conn.execute("BEGIN IMMEDIATE")

            conn.execute("""
                CREATE TABLE IF NOT EXISTS exam_resources (
                    exam_id TEXT PRIMARY KEY,
                    resource_id TEXT NOT NULL
                )
            """)

            conn.executemany("""
                INSERT INTO exam_resources
                VALUES (?, ?)
                ON CONFLICT(exam_id) DO UPDATE SET
                    resource_id = excluded.resource_id
            """, mapping)

            missing = conn.execute("""
                SELECT DISTINCT s.exam_id
                FROM slots s
                LEFT JOIN exam_resources r
                  ON r.exam_id = s.exam_id
                WHERE r.exam_id IS NULL
            """).fetchall()

            assert not missing, missing

            conflicts = conn.execute("""
                SELECT a.slot_id, b.slot_id
                FROM slots a
                JOIN slots b ON a.slot_id < b.slot_id
                JOIN exam_resources ra
                  ON ra.exam_id = a.exam_id
                JOIN exam_resources rb
                  ON rb.exam_id = b.exam_id
                WHERE ra.resource_id = rb.resource_id
                  AND a.status = 'booked'
                  AND b.status = 'booked'
                  AND datetime(a.start_time) < datetime(b.end_time)
                  AND datetime(b.start_time) < datetime(a.end_time)
            """).fetchall()

            assert not conflicts, conflicts

            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_slots_resource_search
                ON slots(status, exam_id, start_time, end_time)
            """)

            conn.execute("DROP VIEW IF EXISTS effective_slots")

            conn.execute("""
                CREATE VIEW effective_slots AS
                SELECT
                    s.slot_id,
                    s.exam_id,
                    s.start_time,
                    s.end_time,
                    r.resource_id,
                    CASE
                        WHEN s.status = 'booked'
                            THEN 'booked'
                        WHEN r.resource_id IS NULL
                            THEN 'blocked'
                        WHEN EXISTS (
                            SELECT 1
                            FROM slots b
                            JOIN exam_resources br
                              ON br.exam_id = b.exam_id
                            WHERE b.status = 'booked'
                              AND b.slot_id != s.slot_id
                              AND br.resource_id = r.resource_id
                              AND datetime(b.start_time)
                                  < datetime(s.end_time)
                              AND datetime(s.start_time)
                                  < datetime(b.end_time)
                        ) THEN 'resource_busy'
                        ELSE s.status
                    END AS status
                FROM slots s
                LEFT JOIN exam_resources r
                  ON r.exam_id = s.exam_id
            """)

            for operation in ["INSERT", "UPDATE"]:
                trigger = "guard_resource_" + operation.lower()

                conn.execute(
                    f"DROP TRIGGER IF EXISTS {trigger}"
                )

                conn.execute(f"""
                    CREATE TRIGGER {trigger}
                    BEFORE {operation} ON slots
                    WHEN NEW.status = 'booked'
                    BEGIN
                        SELECT RAISE(ABORT, 'unknown_resource')
                        WHERE NOT EXISTS (
                            SELECT 1 FROM exam_resources
                            WHERE exam_id = NEW.exam_id
                        );

                        SELECT RAISE(ABORT, 'invalid_slot_time')
                        WHERE datetime(NEW.start_time) IS NULL
                           OR datetime(NEW.end_time) IS NULL
                           OR datetime(NEW.end_time)
                              <= datetime(NEW.start_time);

                        SELECT RAISE(ABORT, 'resource_conflict')
                        WHERE EXISTS (
                            SELECT 1
                            FROM slots b
                            JOIN exam_resources br
                              ON br.exam_id = b.exam_id
                            JOIN exam_resources nr
                              ON nr.exam_id = NEW.exam_id
                            WHERE b.status = 'booked'
                              AND b.slot_id != NEW.slot_id
                              AND br.resource_id = nr.resource_id
                              AND datetime(b.start_time)
                                  < datetime(NEW.end_time)
                              AND datetime(NEW.start_time)
                                  < datetime(b.end_time)
                        );
                    END
                """)

            assert conn.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0] == "ok"

            assert conn.execute(
                "PRAGMA foreign_key_check"
            ).fetchall() == []

    return len(mapping)
