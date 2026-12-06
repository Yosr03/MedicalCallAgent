
import sqlite3
import unicodedata
from pathlib import Path
from datetime import datetime, date
from contextlib import closing


def normalize_name(value):

    text = unicodedata.normalize(
        "NFKD", str(value or "").casefold()
    )

    text = "".join(
        c for c in text
        if not unicodedata.combining(c)
    )

    text = text.replace("\u2019", "'")

    return " ".join(text.split())


def identify_appointment(
    db_path,
    patient_name,
    patient_age,
    appointment_date,
    exam_id=None
):

    name = normalize_name(patient_name)

    if (
        len(name.split()) < 2
        or type(patient_age) is not int
        or not 0 <= patient_age <= 120
    ):
        return {"status": "invalid_identity"}

    try:
        day = date.fromisoformat(
            str(appointment_date)
        ).isoformat()
    except ValueError:
        return {"status": "invalid_date"}

    now = datetime.now().isoformat(
        timespec="seconds"
    )

    database = Path(db_path).resolve()

    with closing(sqlite3.connect(
        database.as_uri() + "?mode=ro",
        uri=True
    )) as conn:

        conn.row_factory = sqlite3.Row

        rows = conn.execute("""
            SELECT
                a.appointment_id,
                a.patient_reference,
                a.patient_name,
                a.patient_age,
                a.exam_id,
                a.slot_id,
                s.start_time,
                s.end_time
            FROM appointments a
            JOIN slots s ON s.slot_id = a.slot_id
            WHERE a.status = 'confirmed'
              AND s.status = 'booked'
              AND a.exam_id = s.exam_id
              AND a.patient_age = ?
              AND date(s.start_time) = ?
              AND datetime(s.start_time) > datetime(?)
        """, (
            patient_age, day, now
        )).fetchall()

    matches = [
        dict(row)
        for row in rows
        if normalize_name(row["patient_name"]) == name
        and (
            exam_id is None
            or row["exam_id"] == exam_id
        )
    ]

    if not matches:
        return {"status": "appointment_not_found"}

    if len(matches) > 1:
        return {"status": "ambiguous_appointment"}

    appointment = matches[0]

    # Identity information is not returned.
    appointment.pop("patient_name")
    appointment.pop("patient_age")

    return {
        "status": "appointment_identified",
        "appointment": appointment,
        "automatic_action_allowed": False,
        "booking_authorized": False
    }
