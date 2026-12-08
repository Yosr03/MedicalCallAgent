import csv
import sqlite3

from pathlib import Path
from datetime import datetime, date
from contextlib import closing
from typing import Literal

from fastapi import APIRouter, HTTPException

router = APIRouter(
    prefix="/api/agenda",
    tags=["Agenda"]
)

DB_PATH = Path("data/appointments/appointments.db").resolve()
CATALOGUE = Path("data/exams/catalogue_examens.csv")


def connect():
    if not DB_PATH.exists():
        raise HTTPException(503, "Agenda unavailable")

    connection = sqlite3.connect(
        DB_PATH.as_uri() + "?mode=ro",
        uri=True
    )

    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA query_only = ON")

    return connection


def exam_names():
    with CATALOGUE.open(
        encoding="utf-8-sig",
        newline=""
    ) as file:
        sample = file.read(4096)
        file.seek(0)

        dialect = csv.Sniffer().sniff(
            sample,
            delimiters=",;"
        )

        return {
            row["exam_id"]: row["exam_name"]
            for row in csv.DictReader(file, dialect=dialect)
        }


def enrich(rows):
    names = exam_names()

    return [
        {
            **dict(row),
            "exam_name": names.get(
                row["exam_id"],
                row["exam_id"]
            )
        }
        for row in rows
    ]



@router.get("/statistics")
def statistics(
    year: int | None = None,
    month: int | None = None
):
    from datetime import timedelta
    from calendar import monthrange

    current = datetime.now()
    year = current.year if year is None else year
    month = current.month if month is None else month

    if not 2020 <= year <= 2100 or not 1 <= month <= 12:
        raise HTTPException(400, "Invalid month")

    first = date(year, month, 1)
    last = date(year, month, monthrange(year, month)[1])
    end = last + timedelta(days=1)

    first_key = first.isoformat()
    end_key = end.isoformat()
    now = current.isoformat(timespec="seconds")
    today = current.date().isoformat()

    with closing(connect()) as connection:

        connection.execute("BEGIN")

        row = connection.execute("""
            WITH physical_slots AS (
                SELECT
                    r.resource_id,
                    datetime(s.start_time) AS slot_start,
                    MAX(CASE WHEN s.status = 'available'
                        THEN 1 ELSE 0 END) AS is_available,
                    MAX(CASE WHEN s.status = 'booked'
                        THEN 1 ELSE 0 END) AS is_booked
                FROM effective_slots s
                JOIN exam_resources r
                    ON r.exam_id = s.exam_id
                WHERE s.start_time >= ?
                  AND s.start_time < ?
                GROUP BY r.resource_id, datetime(s.start_time)
            )
            SELECT
                COUNT(*) AS total_slots,
                COUNT(CASE WHEN is_available = 1
                    AND is_booked = 0
                    AND slot_start > datetime(?)
                    THEN 1 END) AS available_slots,
                COUNT(CASE WHEN is_booked = 1
                    THEN 1 END) AS booked_slots,
                COUNT(CASE WHEN is_available = 1
                    AND is_booked = 0
                    AND slot_start <= datetime(?)
                    THEN 1 END) AS expired_slots,
                COUNT(CASE WHEN slot_start > datetime(?)
                    AND (is_available = 1 OR is_booked = 1)
                    THEN 1 END) AS future_slots,
                COUNT(CASE WHEN is_booked = 1
                    AND slot_start > datetime(?)
                    THEN 1 END) AS future_booked_slots
            FROM physical_slots
        """, (
            first_key, end_key,
            now, now, now, now
        )).fetchone()

        result = dict(row)

        result["total_appointments"] = connection.execute("""
            SELECT COUNT(*)
            FROM appointments a
            JOIN slots s ON s.slot_id = a.slot_id
            WHERE a.status = 'confirmed'
              AND s.start_time >= ?
              AND s.start_time < ?
        """, (first_key, end_key)).fetchone()[0]

        result["today_appointments"] = connection.execute("""
            SELECT COUNT(*)
            FROM appointments a
            JOIN slots s ON s.slot_id = a.slot_id
            WHERE a.status = 'confirmed'
              AND date(s.start_time) = ?
        """, (today,)).fetchone()[0]

    result["occupancy_rate"] = round(
        100 * result["future_booked_slots"]
        / max(result["future_slots"], 1),
        2
    )

    result["year"] = year
    result["month"] = month

    return result


@router.get("/appointments")
def appointments(
    day: date | None = None,
    exam_id: str | None = None
):
    query = """
        SELECT
            a.appointment_id,
            a.patient_name,
            a.patient_age,
            a.exam_id,
            a.status,
            CASE
                WHEN a.status = 'cancelled' THEN 'cancelled'
                WHEN a.status = 'confirmed'
                  AND datetime(s.end_time) <= datetime('now', 'localtime')
                  THEN 'completed'
                WHEN a.status = 'confirmed' AND EXISTS (
                    SELECT 1 FROM appointment_history h
                    WHERE h.appointment_id = a.appointment_id
                      AND h.action = 'reschedule'
                ) THEN 'modified_confirmed'
                ELSE a.status
            END AS display_status,
            s.start_time,
            s.end_time
        FROM appointments a
        JOIN slots s ON a.slot_id = s.slot_id
        WHERE (
            (a.status = 'confirmed' AND s.status = 'booked')
            OR a.status = 'cancelled'
        )
    """

    params = []

    if day:
        query += " AND substr(s.start_time, 1, 10) = ?"
        params.append(day.isoformat())

    if exam_id:
        query += " AND a.exam_id = ?"
        params.append(exam_id)

    query += " ORDER BY         CASE WHEN datetime(s.end_time) <= datetime('now', 'localtime')              THEN 1 ELSE 0 END ASC,         a.created_at DESC, a.appointment_id DESC"

    with closing(connect()) as connection:
        rows = connection.execute(
            query, params
        ).fetchall()

    return enrich(rows)


@router.get("/slots")
def slots(
    day: date | None = None,
    exam_id: str | None = None,
    status: Literal["available", "booked", "blocked", "resource_busy"] | None = None,
    future_only: bool = True
):
    query = """
        SELECT slot_id, exam_id,
               start_time, end_time, status
        FROM effective_slots
        WHERE 1 = 1
    """

    params = []

    if day:
        query += " AND substr(start_time, 1, 10) = ?"
        params.append(day.isoformat())

    if exam_id:
        query += " AND exam_id = ?"
        params.append(exam_id)

    if status:
        query += " AND status = ?"
        params.append(status)

    if future_only:
        query += " AND start_time >= ?"
        params.append(
            datetime.now().isoformat(timespec="minutes")
        )

    query += " ORDER BY start_time ASC"

    with closing(connect()) as connection:
        rows = connection.execute(
            query, params
        ).fetchall()

    return enrich(rows)


@router.get("/calendar")
def calendar_month(year: int, month: int):

    from calendar import monthrange
    from datetime import timedelta

    if not 2020 <= year <= 2100 or not 1 <= month <= 12:
        raise HTTPException(400, "Invalid month")

    first = date(year, month, 1)
    last = date(year, month, monthrange(year, month)[1])
    end = last + timedelta(days=1)

    now = datetime.now()
    today = now.date()

    with closing(connect()) as conn:

        conn.execute("BEGIN")

        rows = conn.execute("""
            SELECT
                date(start_time) AS day,
                COUNT(*) AS total,
                SUM(CASE WHEN status = 'available'
                    AND datetime(start_time) > datetime(?)
                    THEN 1 ELSE 0 END) AS available,
                SUM(CASE WHEN status = 'booked'
                    THEN 1 ELSE 0 END) AS booked,
                SUM(CASE WHEN status = 'resource_busy'
                    THEN 1 ELSE 0 END) AS resource_busy,
                SUM(CASE WHEN status = 'blocked'
                    THEN 1 ELSE 0 END) AS blocked
            FROM effective_slots
            WHERE start_time >= ? AND start_time < ?
            GROUP BY date(start_time)
        """, (
            now.isoformat(timespec="seconds"),
            first.isoformat(),
            end.isoformat()
        )).fetchall()

        counts = {
            row["day"]: dict(row)
            for row in rows
        }

        holidays = dict(conn.execute("""
            SELECT month_day, label
            FROM fixed_holidays
        """).fetchall())

        exceptions = conn.execute("""
            SELECT start_time, end_time,
                   label, kind, resource_id
            FROM calendar_exceptions
            WHERE datetime(start_time) < datetime(?)
              AND datetime(end_time) > datetime(?)
        """, (
            end.isoformat(),
            first.isoformat()
        )).fetchall()

    days = []

    for offset in range((last - first).days + 1):

        day = first + timedelta(days=offset)
        key = day.isoformat()

        values = counts.get(key, {
            "total": 0,
            "available": 0,
            "booked": 0,
            "resource_busy": 0,
            "blocked": 0
        })

        day_start = datetime.combine(
            day, datetime.min.time()
        )
        day_end = day_start + timedelta(days=1)

        special = [
            dict(e) for e in exceptions
            if datetime.fromisoformat(e["start_time"]) < day_end
            and datetime.fromisoformat(e["end_time"]) > day_start
        ]

        holiday = holidays.get(day.strftime("%m-%d"))

        if not holiday:
            holiday = next((
                e["label"] for e in special
                if e["kind"] == "holiday"
                and e["resource_id"] is None
                and datetime.fromisoformat(e["start_time"]) <= day_start
                and datetime.fromisoformat(e["end_time"]) >= day_end
            ), None)

        if holiday:
            state = "holiday"
        elif day < today:
            state = "past"
        elif day.weekday() == 6:
            state = "closed"
        elif special:
            state = "exception"
        elif values["available"] and values["booked"]:
            state = "mixed"
        elif values["available"]:
            state = "available"
        elif values["booked"]:
            state = "full"
        elif values["blocked"]:
            state = "closed"
        else:
            state = "unplanned"

        days.append({
            **values,
            "day": key,
            "state": state,
            "holiday": holiday,
            "exceptions": special
        })

    return {
        "year": year,
        "month": month,
        "days": days
    }
