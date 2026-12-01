from pprint import pprint

from src.exam_matching.decision import decide_match
from src.orchestration.dialogue_manager import DialogueManager

tests = [
    "IRM cérébrale",
    "scanner thoracique",
    "échographie abdominale",
    "I want to book a brain MRI appointment",
    "I need an ultrasound",
]

print("=== TEST COMPATIBILITE EXAM MATCHING / DIALOGUE ===")

for sentence in tests:
    print("\n" + "=" * 60)
    print("PATIENT :", sentence)

    try:
        result = decide_match(sentence)

        print("\nRESULTAT DECIDE_MATCH :")
        pprint(result)

        if not isinstance(result, dict):
            print("FORMAT INATTENDU : resultat non dictionnaire")
            continue

        manager = DialogueManager()

        accepted = manager.set_exam(sentence, result)

        print("\nACCEPTE PAR DIALOGUE MANAGER :", accepted)
        print("ETAT :", manager.state.stage)
        print("EXAMEN :", manager.state.exam)
        print("LATERALITE :", manager.state.laterality)
        print("CONFIRME :", manager.state.confirmed)

        assert manager.state.confirmed is False

        if accepted:
            assert manager.state.stage == "waiting_confirmation"
            assert bool(manager.state.exam)
        else:
            assert manager.state.stage == "waiting_request"

    except Exception as error:
        print("ERREUR :", type(error).__name__, str(error))
        raise

print("\n=== INSPECTION TERMINEE ===")
