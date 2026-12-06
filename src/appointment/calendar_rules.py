
import sqlite3
from contextlib import closing

FIXED_HOLIDAYS = {
    "01-01": "Nouvel An",
    "03-20": "Fete de l'independance",
    "04-09": "Journee des martyrs",
    "05-01": "Fete du Travail",
    "07-25": "Fete de la Republique",
    "08-13": "Fete de la Femme",
    "10-15": "Fete de l'evacuation",
    "12-17": "Fete de la Revolution",
}

def install_calendar_rules(db_path):

    with closing(sqlite3.connect(db_path)) as conn:

        with conn:
            conn.execute("BEGIN IMMEDIATE")

            conn.execute("""
                CREATE TABLE IF NOT EXISTS fixed_holidays (
                    month_day TEXT PRIMARY KEY,
                    label TEXT NOT NULL
                )
            """)

            conn.executemany("""
                INSERT INTO fixed_holidays
                VALUES (?, ?)
                ON CONFLICT(month_day) DO UPDATE
                SET label = excluded.label
            """, FIXED_HOLIDAYS.items())

            conn.execute("""
                CREATE TABLE IF NOT EXISTS calendar_exceptions (
                    exception_id INTEGER PRIMARY KEY,
                    start_time TEXT NOT NULL,
                    end_time TEXT NOT NULL,
                    label TEXT NOT NULL,
                    kind TEXT NOT NULL CHECK(
                        kind IN (
                            'holiday',
                            'maintenance',
                            'closure',
                            'ramadan'
                        )
                    ),
                    resource_id TEXT,
                    CHECK(
                        datetime(start_time) IS NOT NULL
                        AND datetime(end_time) IS NOT NULL
                        AND datetime(end_time) > datetime(start_time)
                    )
                )
            """)

            def closed_condition(alias):
                return f"""
                    (
                        datetime({alias}.start_time) IS NULL

                        OR datetime({alias}.end_time) IS NULL

                        OR datetime({alias}.end_time)
                           <= datetime({alias}.start_time)

                        OR date({alias}.start_time)
                           != date({alias}.end_time)

                        OR strftime('%w', {alias}.start_time) = '0'

                        OR time({alias}.start_time) < '08:00:00'

                        OR time({alias}.end_time) >
                            CASE
                                WHEN strftime(
                                    '%w', {alias}.start_time
                                ) = '6'
                                THEN '12:00:00'
                                ELSE '17:00:00'
                            END


                         OR (
                             strftime('%w', {alias}.start_time)
                                 BETWEEN '1' AND '5'
                             AND time({alias}.start_time) < '14:00:00'
                             AND time({alias}.end_time) > '12:00:00'
                         )

                         OR (
                             ROUND(
                                 (
                                     julianday({alias}.end_time)
                                     - julianday({alias}.start_time)
                                 ) * 1440
                             ) != CASE (
                                 SELECT resource_id
                                 FROM exam_resources
                                 WHERE exam_id = {alias}.exam_id
                             )
                                 WHEN 'IRM-01' THEN 60
                                 WHEN 'CT-01' THEN 45
                                 WHEN 'RADIO-01' THEN 30
                                 WHEN 'ECHO-01' THEN 45
                                 WHEN 'MAMMO-01' THEN 30
                             END
                         )

                        OR EXISTS (
                            SELECT 1 FROM fixed_holidays h
                            WHERE h.month_day = strftime(
                                '%m-%d', {alias}.start_time
                            )
                        )

                        OR EXISTS (
                            SELECT 1
                            FROM calendar_exceptions e
                            WHERE (
                                e.resource_id IS NULL
                                OR e.resource_id = (
                                    SELECT resource_id
                                    FROM exam_resources
                                    WHERE exam_id = {alias}.exam_id
                                )
                            )
                            AND datetime(e.start_time)
                                < datetime({alias}.end_time)
                            AND datetime({alias}.start_time)
                                < datetime(e.end_time)
                        )
                    )
                """

            old_view = conn.execute("""
                SELECT sql FROM sqlite_master
                WHERE type = 'view'
                  AND name = 'effective_slots'
            """).fetchone()[0]

            if "resource_slots" not in old_view:

                resource_view = old_view.replace(
                    "CREATE VIEW effective_slots",
                    "CREATE VIEW resource_slots",
                    1
                )

                assert resource_view != old_view

                conn.execute(
                    "DROP VIEW IF EXISTS resource_slots"
                )
                conn.execute(resource_view)

            conn.execute(
                "DROP VIEW IF EXISTS effective_slots"
            )

            conn.execute(f"""
                CREATE VIEW effective_slots AS
                SELECT
                    s.slot_id,
                    s.exam_id,
                    s.start_time,
                    s.end_time,
                    s.resource_id,
                    CASE
                        WHEN s.status = 'booked'
                            THEN 'booked'
                        WHEN {closed_condition('s')}
                            THEN 'blocked'
                        ELSE s.status
                    END AS status
                FROM resource_slots s
            """)

            for operation in ["INSERT", "UPDATE"]:

                name = "guard_calendar_" + operation.lower()

                conn.execute(
                    f"DROP TRIGGER IF EXISTS {name}"
                )

                conn.execute(f"""
                    CREATE TRIGGER {name}
                    BEFORE {operation} ON slots
                    WHEN NEW.status = 'booked'
                    BEGIN
                        SELECT RAISE(
                            ABORT, 'calendar_closed'
                        )
                        WHERE {closed_condition('NEW')};
                    END
                """)

            assert conn.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0] == "ok"

            assert conn.execute(
                "PRAGMA foreign_key_check"
            ).fetchall() == []
