
from src.exam_matching.decision import decide_match
from src.exam_matching.matcher import recognize_exam
from src.orchestration.dialogue_manager import DialogueManager

def main():
    print("\n=== MEDICAL CALL AGENT ===")
    print("Démonstration multi-tours - sans réservation\n")

    print("Agent : Bonjour, bienvenue dans notre")
    print("centre d'imagerie médicale.")
    print("Quel examen souhaitez-vous réaliser ?\n")
    dialogue = DialogueManager()
    patient_text = input("Patient : ").strip()

    if not patient_text:
        print("Agent : Je n'ai pas compris votre demande.")
        return

    result = decide_match(patient_text)

    if dialogue.check_emergency(patient_text):
        print("\nAgent : Votre situation pourrait")
        print("nécessiter une prise en charge urgente.")
        print("Veuillez contacter immédiatement")
        print("les services d'urgence si vous êtes")
        print("en danger ou présentez des symptômes graves.")
        print("Une orientation vers un agent humain")
        print("est nécessaire.")
        print("Aucun rendez-vous n'a été réservé.")
        print("État du dialogue :", dialogue.get_state().stage)
        return


    # Une seule clarification guidée pour cette démo
    if result["status"] != "matched":
        recognition = recognize_exam(patient_text)

        modality = recognition.get("modality")
        region = recognition.get("region")
        laterality = recognition.get("laterality")

        if (
    modality
    and region
    and not laterality
    and any(
        candidate["exam_id"] in {
            "EX001", "EX007",
            "EX016", "EX017", "EX018",
            "EX019", "EX020",
            "EX028", "EX029", "EX030",
            "EX031", "EX032",
        }
        for candidate in recognition["candidates"]
    )
):
            print("\nAgent : Pouvez-vous préciser le côté")
            print("si votre examen concerne une partie")
            print("droite ou gauche ?")
            print("Vous pouvez aussi reformuler l'examen complet.")

            clarification = input("\nPatient : ").strip()

            sides = {
                "droit": "droit",
                "droite": "droite",
                "gauche": "gauche",
            }

            normalized = clarification.lower()

            if normalized in sides:
                updated_text = patient_text + " " + normalized
            else:
                updated_text = clarification

            result = decide_match(updated_text)

    if result["status"] != "matched":
        print("\nAgent : Je ne peux pas identifier")
        print("l'examen avec suffisamment de précision.")
        print("Un agent humain pourra vous aider.")
        print("Aucun rendez-vous n'a été réservé.")
        return
    dialogue.set_exam(patient_text, result)
    exam = result["exam"]["exam_name"]
    laterality = result.get("laterality")

    description = exam

    if laterality and laterality != "Non applicable":
        description += f" ({laterality})"

    print(f"\nAgent : J'ai identifié : {description}.")
    print("Pouvez-vous confirmer cet examen ?")

    confirmation = input("\nPatient (oui/non) : ")
    confirmation = confirmation.strip().lower()

    
    if confirmation == "oui":
        if dialogue.confirm_exam():
            print("\nAgent : Votre choix d'examen est confirmé.")
            print("La gestion des créneaux sera ajoutée ensuite.")
        else:
            print("\nAgent : Confirmation impossible.")

    else:
        dialogue.reject_exam()
        print("\nAgent : L'examen n'a pas été confirmé.")

    print("Aucun rendez-vous n'a été réservé.")
    print("État du dialogue :", dialogue.get_state().stage)


if __name__ == "__main__":
    main()
