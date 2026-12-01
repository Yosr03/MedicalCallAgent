
from src.exam_matching.decision import decide_match


def main():
    print("\n=== MEDICAL CALL AGENT ===")
    print("Démonstration textuelle - sans réservation\n")

    print("Agent : Bonjour, bienvenue dans notre")
    print("centre d'imagerie médicale.")
    print("Comment puis-je vous aider ?\n")

    patient_text = input("Patient : ")

    result = decide_match(patient_text)

    if result["status"] != "matched":
        print("\nAgent : Je n'ai pas pu identifier")
        print("votre examen avec suffisamment de précision.")
        print("Pouvez-vous reformuler votre demande ?")
        return

    exam = result["exam"]["exam_name"]
    laterality = result.get("laterality")

    description = exam

    if laterality and laterality != "Non applicable":
        description += f" ({laterality})"

    print(f"\nAgent : J'ai identifié : {description}.")
    print("Pouvez-vous confirmer qu'il s'agit")
    print("bien de l'examen demandé ?")

    confirmation = input("\nPatient (oui/non) : ")
    confirmation = confirmation.strip().lower()

    if confirmation in ["oui", "yes", "نعم"]:
        print("\nAgent : Merci, votre examen est confirmé.")
        print("La recherche de disponibilités")
        print("sera ajoutée prochainement.")
        print("Aucun rendez-vous n'a été réservé.")

    elif confirmation in ["non", "no", "لا"]:
        print("\nAgent : D'accord.")
        print("Nous devons clarifier l'examen demandé.")
        print("Aucun rendez-vous n'a été réservé.")

    else:
        print("\nAgent : Je n'ai pas compris")
        print("votre confirmation.")
        print("Aucun rendez-vous n'a été réservé.")


if __name__ == "__main__":
    main()
