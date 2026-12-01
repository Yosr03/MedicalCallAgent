from datetime import datetime

from src.exam_matching.decision import decide_match
from src.exam_matching.catalogue_cache import get_catalogue
from src.appointment.database import initialize_database
from src.appointment.availability import get_available_slots
from src.appointment.slot_selection import select_slot
from src.appointment.booking import book_appointment


def confirmed(prompt):
    return input(prompt).strip().casefold() == "oui"


def main():
    print("\n=== MEDICAL CALL AGENT ===")
    print("Demonstration complete - base SQLite locale")
    print("Agent : Bonjour ! Quel examen souhaitez-vous ?")

    patient_text = input("\nPatient : ")
    result = decide_match(patient_text)

    if result["status"] != "matched":
        print("\nAgent : Examen a clarifier.")
        print("Motif :", result.get("reason"))
        return

    exam = result["exam"]
    exam_id = exam["exam_id"]
    exam_name = exam["exam_name"]

    catalogue = get_catalogue()
    rows = catalogue[catalogue["exam_id"] == exam_id]

    if rows.empty:
        print("\nAgent : Examen absent du catalogue actif.")
        return

    available = str(
        rows.iloc[0]["available"]
    ).strip().lower() in ("true", "1")

    if not available:
        print("\nAgent : Cet examen n'est pas disponible.")
        print("Veuillez contacter le centre.")
        return

    print("\nAgent : Examen identifie :", exam_name)

    if not confirmed("Confirmez-vous cet examen ? (oui/non) : "):
        print("Agent : Examen non confirme. Arret.")
        return

    initialize_database()
    slots = get_available_slots(exam_id)

    if not slots:
        print("\nAgent : Aucun creneau disponible.")
        return

    print("\nAgent : Voici les creneaux disponibles :")

    for i, slot in enumerate(slots, start=1):
        print(
            f"{i}. {slot['start_time']} "
            f"- {slot['end_time']}"
        )

    choice = input("\nPatient (numero du creneau) : ")
    selected = select_slot(choice, slots)

    if selected is None:
        print("Agent : Choix invalide. Aucune reservation.")
        return

    print("\nAgent : Vous avez choisi :")
    print(selected["start_time"], "-", selected["end_time"])

    reference = input(
        "\nReference fictive du patient : "
    ).strip()

    if not reference:
        print("Agent : Reference manquante. Arret.")
        return

    print("\nAgent : Recapitulatif")
    print("Examen :", exam_name)
    print("Creneau :", selected["start_time"])
    print("Reference :", reference)

    if not confirmed(
        "\nConfirmez-vous definitivement "
        "ce rendez-vous ? (oui/non) : "
    ):
        print("Agent : Reservation annulee.")
        return

    if datetime.fromisoformat(
        selected["start_time"]
    ) <= datetime.now():
        print("Agent : Creneau expire. Reservation annulee.")
        return

    booking = book_appointment(
        selected["slot_id"],
        exam_id,
        reference
    )

    if booking["status"] == "confirmed":
        print("\nAgent : Rendez-vous confirme !")
        print("Numero :", booking["appointment_id"])
    else:
        print("\nAgent : Reservation impossible.")
        print("Motif :", booking.get("reason"))


if __name__ == "__main__":
    main()
