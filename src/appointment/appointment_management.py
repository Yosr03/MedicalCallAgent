
import sqlite3
from datetime import datetime
from contextlib import closing

def migrate_appointments(db_path):

    with closing(sqlite3.connect(db_path)) as conn:

        conn.execute("PRAGMA foreign_keys = ON")

        with conn:

            conn.execute("BEGIN IMMEDIATE")

            installed = conn.execute("""
                SELECT name FROM sqlite_master
                WHERE type = 'index'
                  AND name = 'unique_confirmed_slot'
            """).fetchone()

            if installed:
                return

            old = conn.execute("""
                SELECT appointment_id, slot_id, exam_id,
                       patient_reference, patient_name,
                       patient_age, status, created_at
                FROM appointments
                ORDER BY appointment_id
            """).fetchall()

            conn.execute("""
                CREATE TABLE appointments_new (
                    appointment_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    slot_id INTEGER NOT NULL,
                    exam_id TEXT NOT NULL,
                    patient_reference TEXT NOT NULL,
                    patient_name TEXT,
                    patient_age INTEGER CHECK(
                        patient_age BETWEEN 0 AND 120
                    ),
                    status TEXT NOT NULL DEFAULT 'confirmed',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(slot_id) REFERENCES slots(slot_id)
                )
            """)

            conn.execute("""
                INSERT INTO appointments_new (
                    appointment_id,
                    slot_id,
                    exam_id,
                    patient_reference,
                    patient_name,
                    patient_age,
                    status,
                    created_at
                )
                SELECT
                    appointment_id,
                    slot_id,
                    exam_id,
                    patient_reference,
                    patient_name,
                    patient_age,
                    status,
                    created_at
                FROM appointments
            """)

            conn.execute("DROP TABLE appointments")

            conn.execute("""
                ALTER TABLE appointments_new
                RENAME TO appointments
            """)

            conn.execute("""
                CREATE UNIQUE INDEX unique_confirmed_slot
                ON appointments(slot_id)
                WHERE status = 'confirmed'
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS appointment_history (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    appointment_id INTEGER NOT NULL,
                    action TEXT NOT NULL,
                    old_slot_id INTEGER NOT NULL,
                    new_slot_id INTEGER,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(appointment_id)
                        REFERENCES appointments(appointment_id)
                )
            """)

            assert conn.execute("""
                SELECT appointment_id, slot_id, exam_id,
                       patient_reference, patient_name,
                       patient_age, status, created_at
                FROM appointments
                ORDER BY appointment_id
            """).fetchall() == old

            assert conn.execute(
                "PRAGMA foreign_key_check"
            ).fetchall() == []


def manage_appointment(
    db_path,
    patient_reference,
    action,
    confirmed=False,
    new_slot_id=None,
    expected_appointment_id=None,
    expected_old_slot_id=None
):

    if confirmed is not True:
        return {"status": "confirmation_required"}

    if action not in {"cancel", "reschedule"}:
        return {"status": "invalid_action"}

    if not isinstance(patient_reference, str):
        return {"status": "invalid_reference"}

    now = datetime.now().isoformat(timespec="seconds")

    with closing(sqlite3.connect(db_path)) as conn:

        conn.execute("PRAGMA foreign_keys = ON")
        conn.row_factory = sqlite3.Row

        try:

            conn.execute("BEGIN IMMEDIATE")

            rows = conn.execute("""
                SELECT a.*, s.start_time
                FROM appointments a
                JOIN slots s ON s.slot_id = a.slot_id
                WHERE a.patient_reference = ?
                  AND a.status = 'confirmed'
                  AND s.status = 'booked'
                  AND datetime(s.start_time) > datetime(?)
            """, (
                patient_reference.strip(), now
            )).fetchall()

            if len(rows) != 1:
                conn.rollback()
                return {"status": "appointment_not_identified"}

            appointment = rows[0]
            old_slot = appointment["slot_id"]
            appointment_id = appointment["appointment_id"]

            if (
                expected_appointment_id is not None
                and appointment_id != expected_appointment_id
            ) or (
                expected_old_slot_id is not None
                and old_slot != expected_old_slot_id
            ):
                conn.rollback()
                return {"status": "appointment_changed"}


            if action == "reschedule":

                if new_slot_id == old_slot:
                    conn.rollback()
                    return {"status": "same_slot"}

                target = conn.execute("""
                    SELECT slot_id FROM slots
                    WHERE slot_id = ?
                      AND exam_id = ?
                      AND status = 'available'
                      AND datetime(start_time) > datetime(?)
                """, (
                    new_slot_id,
                    appointment["exam_id"],
                    now
                )).fetchone()

                if target is None:
                    conn.rollback()
                    return {"status": "slot_unavailable"}

            released = conn.execute("""
                UPDATE slots SET status = 'available'
                WHERE slot_id = ? AND status = 'booked'
            """, (old_slot,))

            if released.rowcount != 1:
                raise sqlite3.IntegrityError("Release failed")

            if action == "cancel":

                conn.execute("""
                    UPDATE appointments
                    SET status = 'cancelled'
                    WHERE appointment_id = ?
                """, (appointment_id,))

                status = "appointment_cancelled"
                new_slot_id = None

            else:

                reserved = conn.execute("""
                    UPDATE slots SET status = 'booked'
                    WHERE slot_id = ?
                      AND status = 'available'
                """, (new_slot_id,))

                if reserved.rowcount != 1:
                    raise sqlite3.IntegrityError(
                        "Reservation failed"
                    )

                conn.execute("""
                    UPDATE appointments SET slot_id = ?
                    WHERE appointment_id = ?
                """, (new_slot_id, appointment_id))

                status = "appointment_rescheduled"

            conn.execute("""
                INSERT INTO appointment_history (
                    appointment_id, action,
                    old_slot_id, new_slot_id
                )
                VALUES (?, ?, ?, ?)
            """, (
                appointment_id, action,
                old_slot, new_slot_id
            ))

            conn.commit()

            return {
                "status": status,
                "appointment_id": appointment_id,
                "old_slot_id": old_slot,
                "new_slot_id": new_slot_id
            }

        except sqlite3.Error:

            conn.rollback()

            return {
                "status": "operation_rejected",
                "reason": "transaction_rolled_back"
            }
