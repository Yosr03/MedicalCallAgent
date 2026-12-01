
from datetime import datetime

from src.appointment.database import get_connection


def book_appointment(slot_id, exam_id, patient_reference):
    """
    Réserve un créneau fictif après confirmation explicite.
    Ne doit être appelée qu'après validation du patient.
    """

    if not patient_reference or not patient_reference.strip():
        return {
            "status": "rejected",
            "reason": "missing_patient_reference",
        }

    with get_connection() as connection:
        try:
            connection.execute("BEGIN IMMEDIATE")

            # Réserver uniquement si le créneau est disponible
            # et correspond bien à l'examen demandé.
            cursor = connection.execute(
                """
                UPDATE slots
                SET status = 'booked'
                WHERE slot_id = ?
                  AND exam_id = ?
                  AND status = 'available'
                  AND start_time > ?
                """,
                (
                    slot_id,
                    exam_id,
                    datetime.now().isoformat(timespec="minutes"),
                ),
            )

            if cursor.rowcount != 1:
                connection.rollback()
                return {
                    "status": "rejected",
                    "reason": "slot_unavailable",
                }

            cursor = connection.execute(
                """
                INSERT INTO appointments (
                    slot_id,
                    exam_id,
                    patient_reference,
                    status
                )
                VALUES (?, ?, ?, 'confirmed')
                """,
                (
                    slot_id,
                    exam_id,
                    patient_reference.strip(),
                ),
            )

            appointment_id = cursor.lastrowid

            connection.commit()

            return {
                "status": "confirmed",
                "appointment_id": appointment_id,
                "slot_id": slot_id,
                "exam_id": exam_id,
            }

        except Exception:
            connection.rollback()
            raise
