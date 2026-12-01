
from pathlib import Path

from src.stt.whisper_engine import WhisperEngine
from src.exam_matching.decision import decide_match
from src.orchestration.dialogue_manager import DialogueManager
from src.tts.piper_engine import PiperEngine

AUDIO_PATH = Path("data/audio/test_patient_normalized.wav")


def main():
    print("\n=== MEDICAL CALL AGENT - VOIX ===\n")

    if not AUDIO_PATH.exists():
        print("Erreur : fichier audio introuvable.")
        return

    # 1. Charger Whisper
    engine = WhisperEngine(model_size="tiny")

    # 2. Transcrire l'audio
    result_stt = engine.transcribe(
        str(AUDIO_PATH),
        language="fr"
    )

    patient_text = result_stt["text"]

    print("\nTexte reconnu :", patient_text)
    print(
        "Temps STT :",
        result_stt["transcription_seconds"],
        "secondes"
    )

    if not patient_text.strip():
        print("\nAgent : Je n'ai pas compris votre demande.")
        print("Aucun rendez-vous n'a été réservé.")
        return

    # 3. Initialiser le dialogue
    dialogue = DialogueManager()

    # 4. Vérifier les signaux d'urgence
    if dialogue.check_emergency(patient_text):
        print("\nAgent : Une situation potentiellement")
        print("urgente a été détectée.")
        print("Veuillez contacter les services d'urgence")
        print("si vous êtes en danger ou présentez")
        print("des symptômes graves.")
        print("Une prise en charge humaine est nécessaire.")
        print("Aucun rendez-vous n'a été réservé.")
        return

    # 5. Reconnaître l'examen
    result_exam = decide_match(patient_text)

    if result_exam["status"] != "matched":
        print("\nAgent : Je ne peux pas identifier")
        print("votre examen avec suffisamment de précision.")
        print("Veuillez reformuler votre demande.")
        print("Aucun rendez-vous n'a été réservé.")
        return

    # 6. Enregistrer l'examen dans le dialogue
    if not dialogue.set_exam(patient_text, result_exam):
        print("\nAgent : Identification non validée.")
        return

    exam = result_exam["exam"]

    print("\n=== EXAMEN IDENTIFIE ===")
    print("ID :", exam["exam_id"])
    print("Nom :", exam["exam_name"])
    print("Latéralité :", result_exam.get("laterality"))

    print("\nAgent : Pouvez-vous confirmer cet examen ?")
        # Générer la question de confirmation à l'oral
    tts = PiperEngine()

    exam_name_for_speech = exam["exam_name"].replace(
    "IRM", "I R M"
    )

    message = (
    f"J'ai identifié : {exam_name_for_speech}. "
    "Pouvez-vous confirmer cet examen ?"
    
    )
    
    audio_response = tts.synthesize(
        message,
        "data/audio/agent_confirmation.wav"
    )

    print("Réponse vocale :", audio_response["audio_path"])
    print(
        "Temps TTS :",
        audio_response["synthesis_seconds"],
        "secondes"
    )
    print("Aucun rendez-vous n'a été réservé.")
    print("État du dialogue :", dialogue.get_state().stage)

    # 7. Transcrire la confirmation vocale
    confirmation_path = Path(
        "data/audio/confirmation_patient.wav"
    )

    if not confirmation_path.exists():
        print("\nAudio de confirmation introuvable.")
        return

    confirmation_stt = engine.transcribe(
        str(confirmation_path),
        language="fr"
    )

    confirmation_text = confirmation_stt["text"].lower().strip()

    print("\nConfirmation reconnue :", confirmation_text)

    # 8. Interpréter la réponse
    
    # 8. Interpréter la confirmation de manière stricte
    import re
    import unicodedata

    def normalize_confirmation(text):
        text = text.lower().replace("’", "'")
        text = unicodedata.normalize("NFD", text)
        text = "".join(
            char for char in text
            if unicodedata.category(char) != "Mn"
        )
        text = re.sub(r"[^\w\s]", " ", text)
        return " ".join(text.split())

    confirmation = normalize_confirmation(confirmation_text)

    positive_responses = {
        "oui",
        "oui je confirme",
        "je confirme",
        "c est bien ca",
        "exactement",
    }

    negative_responses = {
        "non",
        "non je ne confirme pas",
        "je ne confirme pas",
        "annuler",
        "j annule",
    }

    if confirmation in negative_responses:
        dialogue.reject_exam()
        print("\nAgent : L'examen n'a pas été confirmé.")

    elif confirmation in positive_responses:
        if dialogue.confirm_exam():
            print("\nAgent : Votre examen est confirmé.")
        else:
            print("\nAgent : Confirmation impossible.")

    else:
        print("\nAgent : Votre réponse est ambiguë.")
        print("Une nouvelle confirmation est nécessaire.")

    print("État final :", dialogue.get_state().stage)
    print("Aucun rendez-vous n'a été réservé.")



if __name__ == "__main__":
    main()
