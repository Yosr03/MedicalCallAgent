
from datetime import datetime

from src.appointment.availability import get_available_slots
from src.appointment.slot_selection import select_slot
from src.appointment.booking import book_appointment


def format_slot(slot):
    start = datetime.fromisoformat(slot["start_time"])
    return start.strftime("%d/%m/%Y à %H:%M")


def main():
    print("\n=== MEDICAL CALL AGENT - RESERVATION ===\n")
    print("Démonstration avec données fictives.\n")

    # Examen déjà identifié et confirmé
    exam_id = "EX011"
    exam_name = "IRM du genou droit"

    print("Examen confirmé :", exam_name)

    # Rechercher les disponibilités
    slots = get_available_slots(exam_id, limit=3)

    if not slots:
        print("Agent : Aucun créneau disponible.")
        print("Aucune réservation effectuée.")
        return

    print("\nAgent : Voici les créneaux disponibles :")

    for index, slot in enumerate(slots, start=1):
        print(f"{index}. {format_slot(slot)}")

    # Choix du patient
    patient_choice = input(
        "\nPatient : Quel créneau choisissez-vous ? "
    ).strip()

    selected_slot = select_slot(patient_choice, slots)

    if selected_slot is None:
        print("\nAgent : Je n'ai pas compris votre choix.")
        print("Aucune réservation effectuée.")
        return

    print(
        "\nAgent : Vous avez choisi le",
        format_slot(selected_slot),
    )

    # Confirmation obligatoire
    confirmation = input(
        "Agent : Confirmez-vous ce créneau ? (oui/non) : "
    ).strip().lower()

    if confirmation != "oui":
        print("\nAgent : Réservation annulée.")
        print("Aucune réservation effectuée.")
        return

    # Référence fictive pour la démonstration
    patient_reference = "PATIENT_DEMO_001"

    result = book_appointment(
        slot_id=selected_slot["slot_id"],
        exam_id=exam_id,
        patient_reference=patient_reference,
    )

    if result["status"] == "confirmed":
        print("\n=== RENDEZ-VOUS CONFIRME ===")
        print("Numéro :", result["appointment_id"])
        print("Examen :", exam_name)
        print("Date :", format_slot(selected_slot))
        print("Référence patient :", patient_reference)
    else:
        print("\nAgent : Ce créneau n'est plus disponible.")
        print("Aucune réservation effectuée.")


if __name__ == "__main__":
    main()
