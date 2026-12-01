
from datetime import datetime, timedelta

from src.appointment.database import (
    get_connection,
    initialize_database,
)


def seed_slots():
    initialize_database()

    # Créneaux fictifs pour notre démonstration
    exam_schedules = {
        "EX011": [(9, 0), (11, 0), (14, 0)],
        "EX012": [(9, 30), (13, 0)],
        "EX004": [(10, 30), (15, 0)],
        "EX006": [(8, 30), (12, 0)],
    }

    # Dates futures pour éviter les créneaux expirés
    start_date = datetime.now().date() + timedelta(days=1)

    inserted = 0

    with get_connection() as connection:
        for day_offset in range(5):
            current_date = start_date + timedelta(
                days=day_offset
            )

            for exam_id, hours in exam_schedules.items():
                for hour, minute in hours:
                    start = datetime.combine(
                        current_date,
                        datetime.min.time(),
                    ).replace(
                        hour=hour,
                        minute=minute,
                    )

                    end = start + timedelta(minutes=30)

                    cursor = connection.execute(
                        """
                        INSERT OR IGNORE INTO slots (
                            exam_id,
                            start_time,
                            end_time,
                            status
                        )
                        VALUES (?, ?, ?, 'available')
                        """,
                        (
                            exam_id,
                            start.isoformat(timespec="minutes"),
                            end.isoformat(timespec="minutes"),
                        ),
                    )

                    inserted += cursor.rowcount

    print("\n=== CREATION DES CRENEAUX ===")
    print("Nouveaux créneaux insérés :", inserted)
    print("Créneaux déjà existants ignorés.")


if __name__ == "__main__":
    seed_slots()
