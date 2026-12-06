
import sqlite3
from pathlib import Path

DB_PATH = Path("data/appointments/appointments.db")


def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database():
    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS slots (
                slot_id INTEGER PRIMARY KEY AUTOINCREMENT,
                exam_id TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'available'
                    CHECK(status IN ('available', 'booked')),
                UNIQUE(exam_id, start_time)
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS appointments (
                appointment_id INTEGER PRIMARY KEY AUTOINCREMENT,
                slot_id INTEGER NOT NULL UNIQUE,
                exam_id TEXT NOT NULL,
                patient_reference TEXT NOT NULL,
                patient_name TEXT,
                patient_age INTEGER CHECK(patient_age BETWEEN 0 AND 120),
                status TEXT NOT NULL DEFAULT 'confirmed',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(slot_id) REFERENCES slots(slot_id)
            )
        """)

    print("Base SQLite initialisée :", DB_PATH)


if __name__ == "__main__":
    initialize_database()
