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
def statistics():
    now = datetime.now().isoformat(timespec="minutes")
    today = date.today().isoformat()

    with closing(connect()) as connection:
        row = connection.execute("""
            SELECT
                COUNT(*) AS total_slots,
                COUNT(CASE
                    WHEN status = 'available'
                    AND start_time >= ?
                    THEN 1 END) AS available_slots,
                COUNT(CASE
                    WHEN status = 'booked'
                    THEN 1 END) AS booked_slots,
                COUNT(CASE
                    WHEN status = 'available'
                    AND start_time < ?
                    THEN 1 END) AS expired_slots,
                COUNT(CASE
                    WHEN start_time >= ?
                    THEN 1 END) AS future_slots,
                COUNT(CASE
                    WHEN status = 'booked'
                    AND start_time >= ?
                    THEN 1 END) AS future_booked_slots
            FROM slots
        """, (now, now, now, now)).fetchone()

        result = dict(row)

        result["total_appointments"] = connection.execute("""
            SELECT COUNT(*) FROM appointments
        """).fetchone()[0]

        result["today_appointments"] = connection.execute("""
            SELECT COUNT(*)
            FROM appointments a
            JOIN slots s ON a.slot_id = s.slot_id
            WHERE substr(s.start_time, 1, 10) = ?
            AND a.status = 'confirmed'
        """, (today,)).fetchone()[0]

    result["occupancy_rate"] = round(
        100 * result["future_booked_slots"]
        / max(result["future_slots"], 1),
        2
    )

    return result


@router.get("/appointments")
def appointments(
    day: date | None = None,
    exam_id: str | None = None
):
    query = """
        SELECT
            a.appointment_id,
            a.exam_id,
            a.status,
            s.start_time,
            s.end_time
        FROM appointments a
        JOIN slots s ON a.slot_id = s.slot_id
        WHERE 1 = 1
    """

    params = []

    if day:
        query += " AND substr(s.start_time, 1, 10) = ?"
        params.append(day.isoformat())

    if exam_id:
        query += " AND a.exam_id = ?"
        params.append(exam_id)

    query += " ORDER BY s.start_time ASC"

    with closing(connect()) as connection:
        rows = connection.execute(
            query, params
        ).fetchall()

    return enrich(rows)


@router.get("/slots")
def slots(
    day: date | None = None,
    exam_id: str | None = None,
    status: Literal["available", "booked"] | None = None,
    future_only: bool = True
):
    query = """
        SELECT slot_id, exam_id,
               start_time, end_time, status
        FROM slots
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
