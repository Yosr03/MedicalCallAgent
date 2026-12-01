
from datetime import datetime

from src.appointment.database import get_connection


def get_available_slots(exam_id, limit=5):
    """
    Recherche les prochains créneaux disponibles
    pour un examen donné.
    """

    now = datetime.now().isoformat(timespec="minutes")

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT slot_id, exam_id, start_time, end_time
            FROM slots
            WHERE exam_id = ?
              AND status = 'available'
              AND start_time > ?
            ORDER BY start_time ASC
            LIMIT ?
            """,
            (exam_id, now, limit),
        ).fetchall()

    return [
        {
            "slot_id": row[0],
            "exam_id": row[1],
            "start_time": row[2],
            "end_time": row[3],
        }
        for row in rows
    ]



# Dynamic read-only availability search.

def search_dynamic_availability(
    exam_id,
    request,
    reference=None,
    limit=3,
    db_path=None,
):
    from pathlib import Path
    from datetime import datetime
    from contextlib import closing
    import sqlite3

    from src.appointment.temporal_constraints import (
        extract_temporal_constraints,
    )

    if reference is None:
        reference = datetime.now()

    if not isinstance(reference, datetime):
        raise TypeError("reference must be a datetime")

    if not isinstance(limit, int) or not 1 <= limit <= 20:
        raise ValueError("limit must be between 1 and 20")

    constraints = extract_temporal_constraints(
        request,
        reference=reference,
    )

    result = {
        "status": None,
        "reason": None,
        "exam_id": exam_id,
        "constraints": constraints,
        "slots": [],
        "total_matching": 0,
        "booking_authorized": False,
        "automatic_action_allowed": False,
    }

    if not isinstance(exam_id, str) or not exam_id.strip():

        result["status"] = "needs_clarification"
        result["reason"] = "exam_required"

        return result

    if constraints["status"] == "needs_clarification":

        result["status"] = "needs_clarification"
        result["reason"] = constraints["reason"]

        return result

    if db_path is None:

        db_path = Path(
            "data/appointments/appointments.db"
        )

    db_path = Path(db_path)

    if not db_path.is_file():

        result["status"] = "availability_unavailable"
        result["reason"] = "database_not_found"

        return result

    conditions = [
        "exam_id = ?",
        "status = 'available'",
        "datetime(start_time) > datetime(?)",
        "datetime(end_time) > datetime(start_time)",
    ]

    parameters = [
        exam_id,
        reference.isoformat(timespec="seconds"),
    ]

    if constraints["date_from"]:

        conditions.append(
            "date(start_time) >= date(?)"
        )

        parameters.append(
            constraints["date_from"]
        )

    if constraints["date_to"]:

        conditions.append(
            "date(start_time) <= date(?)"
        )

        parameters.append(
            constraints["date_to"]
        )

    if constraints["time_from"]:

        conditions.append(
            "time(start_time) >= time(?)"
        )

        parameters.append(
            constraints["time_from"]
        )

    if constraints["time_to"]:

        conditions.append(
            "time(start_time) < time(?)"
        )

        parameters.append(
            constraints["time_to"]
        )

    where = " AND ".join(conditions)

    query = (
        "SELECT slot_id, exam_id, start_time, end_time "
        "FROM slots WHERE " + where
        + " ORDER BY datetime(start_time), slot_id LIMIT ?"
    )

    count_query = (
        "SELECT COUNT(*) FROM slots WHERE " + where
    )

    try:

        uri = db_path.resolve().as_uri() + "?mode=ro"

        with closing(
            sqlite3.connect(uri, uri=True)
        ) as connection:

            connection.execute(
                "PRAGMA query_only = ON"
            )

            connection.row_factory = sqlite3.Row

            connection.execute("BEGIN")

            result["total_matching"] = (
                connection.execute(
                    count_query,
                    parameters,
                ).fetchone()[0]
            )

            rows = connection.execute(
                query,
                [*parameters, limit],
            ).fetchall()

            result["slots"] = [
                dict(row) for row in rows
            ]

    except sqlite3.Error:

        result["status"] = "availability_unavailable"
        result["reason"] = "database_error"
        result["slots"] = []
        result["total_matching"] = 0

        return result

    if result["slots"]:

        result["status"] = "slots_available"

    else:

        result["status"] = "no_slots_available"
        result["reason"] = "no_matching_future_slots"

    return result

