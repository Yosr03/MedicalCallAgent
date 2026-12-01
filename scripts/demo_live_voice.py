
from pathlib import Path
from datetime import datetime
import re
import unicodedata

import numpy as np
import sounddevice as sd
import soundfile as sf

from src.stt.whisper_engine import WhisperEngine
from src.tts.piper_engine import PiperEngine
from src.exam_matching.decision import decide_match
from src.orchestration.dialogue_manager import DialogueManager
from src.appointment.availability import get_available_slots
from src.appointment.slot_selection import select_slot
from src.appointment.booking import book_appointment
from src.orchestration.voice_retry import listen_with_retry

# WP3 : Qualification et FAQ
from src.ivr.qualification import qualify_request
from src.rag.faq_answer import FAQAnswerEngine
from src.ivr.qualification import normalize_text

AUDIO_DIR = Path("data/audio")
SAMPLE_RATE = 48000


def prepare_text_for_tts(text):
    """Améliore la prononciation des termes médicaux."""
    return text.replace("IRM", "I R M")


def normalize_confirmation(text):
    """Normalise une confirmation vocale."""
    text = text.lower().replace("’", "'")
    text = unicodedata.normalize("NFD", text)

    text = "".join(
        char for char in text
        if unicodedata.category(char) != "Mn"
    )

    text = re.sub(r"[^\w\s]", " ", text)
    return " ".join(text.split())


def find_microphone():
    devices = sd.query_devices()
    hostapis = sd.query_hostapis()

    preferred_names = [
        "BSX USB Audio",
        "Conexant ISST Audio",
    ]

    for preferred_name in preferred_names:
        for index, device in enumerate(devices):
            hostapi_name = hostapis[device["hostapi"]]["name"]

            if (
                "WASAPI" in hostapi_name
                and device["max_input_channels"] > 0
                and preferred_name.lower() in device["name"].lower()
            ):
                try:
                    sd.check_input_settings(
                        device=index,
                        samplerate=SAMPLE_RATE,
                        channels=1,
                        dtype="float32",
                    )
                except sd.PortAudioError:
                    continue

                print("Microphone sélectionné :", device["name"])
                print("Identifiant actuel :", index)
                return index

    raise RuntimeError(
        "Aucun microphone WASAPI compatible trouvé."
    )


def record_patient(filename, duration=None):
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    path = AUDIO_DIR / filename

    input("\nAppuyez sur Entrée pour commencer...")

    recorded_chunks = []

    def audio_callback(indata, frames, time_info, status):
        if status:
            print("Avertissement audio :", status)

        recorded_chunks.append(indata.copy())

    try:
        microphone_id = find_microphone()

        print("\nOuverture du microphone...")

        with sd.InputStream(
            device=microphone_id,
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="float32",
            blocksize=1024,
            callback=audio_callback,
        ):
            print("Microphone activé !")
            print("Parlez tranquillement.")
            print("Appuyez sur Entrée pour terminer.\n")
            input("Enregistrement en cours... ")

    except sd.PortAudioError as error:
        print("Erreur microphone :", error)
        return None

    if not recorded_chunks:
        print("Aucun audio enregistré.")
        return None

    audio = np.concatenate(recorded_chunks, axis=0)
    duration_seconds = len(audio) / SAMPLE_RATE

    if duration_seconds < 0.5:
        print("Enregistrement trop court.")
        return None

    peak = float(np.max(np.abs(audio)))

    if peak <= 0.001:
        print("Signal audio très faible.")
        return None

    audio = audio * (0.8 / peak)
    print("Audio normalisé automatiquement.")

    sf.write(str(path), audio, SAMPLE_RATE)

    print("Enregistrement terminé.")
    print(f"Durée réelle : {duration_seconds:.2f} secondes")
    print("Fichier :", path)

    return path


def format_slot_for_voice(slot):
    start = datetime.fromisoformat(slot["start_time"])

    months = [
        "janvier", "février", "mars", "avril",
        "mai", "juin", "juillet", "août",
        "septembre", "octobre", "novembre", "décembre",
    ]

    month = months[start.month - 1]

    if start.minute == 0:
        hour_text = f"{start.hour} heures"
    else:
        hour_text = f"{start.hour} heures {start.minute:02d}"

    return f"le {start.day} {month} à {hour_text}"


def is_explicit_human_request(text):
    """Détecte une demande explicite de transfert humain."""
    normalized = normalize_confirmation(text)

    patterns = [
        "parler a un humain",
        "parler a une personne",
        "parler a un agent",
        "parler a un conseiller",
        "operateur",
        "reclamation",
    ]

    return any(pattern in normalized for pattern in patterns)


def main():
    print("\n=== MEDICAL CALL AGENT - LIVE VOICE ===\n")

    AUDIO_DIR.mkdir(parents=True, exist_ok=True)

    stt = WhisperEngine(model_size="small")
    tts = PiperEngine()
    dialogue = DialogueManager()

    # =====================================================
    # WP3 - ETAPE 1 : ACCUEIL VOCAL
    # =====================================================

    # WP3 - Accueil vocal
    tts.speak(
    "Bonjour, bienvenue dans notre centre "
    "d'imagerie médicale. "
    "Comment puis-je vous aider ?",
    AUDIO_DIR / "live_welcome.wav",
    )

    # =====================================================
    # WP3 - ETAPE 2 : QUALIFICATION DE LA DEMANDE
    # =====================================================

    qualification_emergency = False

    def valid_initial_request(text):
        nonlocal qualification_emergency

        if dialogue.check_emergency(text):
            qualification_emergency = True
            return True

        return bool(text and text.strip())

    initial_text = listen_with_retry(
        stt=stt,
        tts=tts,
        record_function=record_patient,
        validator=valid_initial_request,
        filename_prefix="live_qualification",
        retry_message=(
            "Je n'ai pas compris votre demande. "
            "Pouvez-vous préciser la raison de votre appel ?"
        ),
        max_attempts=2,
    )

    if qualification_emergency:
        tts.speak(
            "Votre demande nécessite une prise en charge "
            "humaine. Si vous présentez des symptômes graves, "
            "contactez les services d'urgence.",
            AUDIO_DIR / "live_qualification_emergency.wav",
        )
        print("Aucun rendez-vous n'a été réservé.")
        return

    if initial_text is None:
        tts.speak(
            "Je ne parviens pas à comprendre votre demande. "
            "Je vais vous orienter vers le secrétariat.",
            AUDIO_DIR / "live_qualification_failed.wav",
        )
        return

    branch = qualify_request(initial_text)

    # Préserver les formulations de réservation déjà
    # reconnues par notre système d'identification.
    if branch == "human_transfer":
        if not is_explicit_human_request(initial_text):
            result = decide_match(initial_text)

            if result["status"] == "matched":
                branch = "new_appointment"

    print("\nDemande reconnue :", initial_text)
    print("Branche WP3 :", branch)

    # =====================================================
    # BRANCHE 2 : RENDEZ-VOUS EXISTANT
    # =====================================================

    if branch == "existing_appointment":
        tts.speak(
            "Vous souhaitez gérer un rendez-vous existant. "
            "Je vais vous orienter vers le secrétariat.",
            AUDIO_DIR / "live_existing_appointment.wav",
        )

        print("Transfert humain simulé : RDV existant.")
        return

    # =====================================================
    # BRANCHE 3 : INFORMATION GENERALE - FAQ
    # =====================================================

    
    if branch == "general_information":
        faq = FAQAnswerEngine()
        current_text = initial_text
        max_faq_turns = 5

        for turn in range(1, max_faq_turns + 1):
            print(f"\n=== FAQ - TOUR {turn}/{max_faq_turns} ===")

            result = faq.answer(current_text)

            print("Statut :", result["status"])
            print("Source :", result["source"])
            print("Score :", result["score"])
            print("Réponse :", result["answer"])

            # Transfert humain si la FAQ ne peut pas répondre
            if result["status"] == "human_transfer":
                tts.speak(
                    result["answer"],
                    AUDIO_DIR / "live_faq_transfer.wav",
                )
                print("Transfert humain simulé : FAQ.")
                return

            # Réponse à la question
            tts.speak(
                result["answer"],
                AUDIO_DIR / f"live_faq_answer_{turn}.wav",
            )

            # Limite de tours pour éviter une conversation infinie
            if turn == max_faq_turns:
                tts.speak(
                    "Pour toute autre question, vous pouvez "
                    "contacter notre secrétariat. Au revoir.",
                    AUDIO_DIR / "live_faq_end.wav",
                )
                return

            # Demander si le patient a une autre question
            tts.speak(
                "Puis-je vous aider pour autre chose ?",
                AUDIO_DIR / "live_faq_followup.wav",
            )

            next_text = listen_with_retry(
                stt=stt,
                tts=tts,
                record_function=record_patient,
                validator=lambda text: bool(text and text.strip()),
                filename_prefix="live_faq_followup",
                retry_message=(
                    "Je n'ai pas bien compris votre question. "
                    "Pouvez-vous la répéter, s'il vous plaît ?"
                ),
            )

            if not next_text:
                tts.speak(
                    "Je n'ai pas compris votre réponse. "
                    "Je vais vous orienter vers le secrétariat.",
                    AUDIO_DIR / "live_faq_no_response.wav",
                )
                print("Transfert humain simulé : réponse incomprise.")
                return

            normalized_next = normalize_text(next_text)

            # Fin de conversation
            goodbye_patterns = [
                "non merci",
                "non c est bon",
                "c est tout",
                "merci au revoir",
                "au revoir",
                "bonne journee",
            ]

            if any(p in normalized_next for p in goodbye_patterns):
                tts.speak(
                    "Je vous en prie. Au revoir et bonne journée.",
                    AUDIO_DIR / "live_faq_goodbye.wav",
                )
                return

            # Demande explicite d'un humain
            if any(
                p in normalized_next
                for p in [
                    "parler a un humain",
                    "parler a un agent",
                    "parler a une personne",
                    "secretaire",
                ]
            ):
                tts.speak(
                    "Je vais vous orienter vers le secrétariat.",
                    AUDIO_DIR / "live_faq_human.wav",
                )
                print("Transfert humain simulé : demandé par le patient.")
                return

            # Vérifier les autres intentions WP3
            next_branch = qualify_request(next_text)

            if next_branch == "existing_appointment":
                tts.speak(
                    "Pour gérer un rendez-vous existant, "
                    "je vais vous orienter vers le secrétariat.",
                    AUDIO_DIR / "live_faq_existing.wav",
                )
                return

            if next_branch == "new_appointment":
                tts.speak(
                    "Pour prendre un nouveau rendez-vous, "
                    "veuillez relancer le service de réservation.",
                    AUDIO_DIR / "live_faq_new.wav",
                )
                return

            # Continuer avec la nouvelle question FAQ
            current_text = next_text

        return


    # =====================================================
    # BRANCHE 4 : AUTRE DEMANDE
    # =====================================================

    if branch == "human_transfer":
        tts.speak(
            "Votre demande nécessite l'intervention "
            "du secrétariat. Je vais vous orienter "
            "vers un agent humain.",
            AUDIO_DIR / "live_human_transfer.wav",
        )

        print("Transfert humain simulé.")
        return

    # =====================================================
    # BRANCHE 1 : NOUVEAU RENDEZ-VOUS
    # PARCOURS EXISTANT CONSERVE
    # =====================================================

    print("\n=== NOUVEAU RENDEZ-VOUS ===")

    # 1. Demande d'examen avec deux tentatives maximum
    emergency_detected = False

    def valid_exam_request(text):
        nonlocal emergency_detected

        if dialogue.check_emergency(text):
            emergency_detected = True
            return True

        return decide_match(text)["status"] == "matched"

    # Réutiliser la première phrase si elle contient
    # déjà un examen reconnu.
    if valid_exam_request(initial_text):
        patient_text = initial_text

    else:
        tts.speak(
            "Quel examen souhaitez-vous réaliser ? "
            "Précisez si possible le type d'examen, "
            "la partie du corps et le côté.",
            AUDIO_DIR / "live_ask_exam.wav",
        )

        patient_text = listen_with_retry(
            stt=stt,
            tts=tts,
            record_function=record_patient,
            validator=valid_exam_request,
            filename_prefix="live_request",
            retry_message=(
                "Je n'ai pas bien compris le nom de votre examen. "
                "Pouvez-vous répéter en précisant le type "
                "d'examen, la partie du corps et le côté ?"
            ),
            max_attempts=2,
        )

    # 2. Sécurité : ne jamais poursuivre une urgence
    if emergency_detected:
        tts.speak(
            "Votre situation pourrait nécessiter "
            "une prise en charge urgente. "
            "Si vous présentez des symptômes graves, "
            "contactez immédiatement les services d'urgence. "
            "Une prise en charge humaine est nécessaire.",
            AUDIO_DIR / "live_emergency.wav",
        )

        print("État :", dialogue.get_state().stage)
        print("Aucun rendez-vous n'a été réservé.")
        return

    if patient_text is None:
        tts.speak(
            "Je ne parviens pas à identifier votre examen. "
            "Un agent humain pourra vous aider. "
            "Aucun rendez-vous n'a été réservé.",
            AUDIO_DIR / "live_exam_retry_failed.wav",
        )
        return

    # 3. Identifier et enregistrer l'examen
    result_exam = decide_match(patient_text)

    if result_exam["status"] != "matched":
        print("Identification impossible.")
        return

    if not dialogue.set_exam(patient_text, result_exam):
        print("Identification refusée.")
        return

    exam = result_exam["exam"]
    exam_name = prepare_text_for_tts(exam["exam_name"])

    print("\nExamen identifié :", exam["exam_name"])

    # 4. Confirmation explicite de l'examen
    confirmation_question = (
        f"J'ai identifié : {exam_name}. "
        "Est-ce bien l'examen que vous souhaitez réaliser ? "
        "Répondez par oui ou par non."
    )

    tts.speak(
        confirmation_question,
        AUDIO_DIR / "live_confirmation_question.wav",
    )

    positive = {
    "oui",
    "oui je confirme",
    "je confirme",
    "c est bien ca",
    "exactement",
    "oui c est ca",
    "oui c est bien ca",
    }

    negative = {
        "non",
        "non je ne confirme pas",
        "je ne confirme pas",
        "annuler",
        "j annule",
    }

    # 5. Confirmation vocale avec deux tentatives
    def valid_confirmation(text):
        if dialogue.check_emergency(text):
            return True

        normalized = normalize_confirmation(text)
        return normalized in positive or normalized in negative

    confirmation_text = listen_with_retry(
        stt=stt,
        tts=tts,
        record_function=record_patient,
        validator=valid_confirmation,
        filename_prefix="live_confirmation",
        retry_message=(
            "Je n'ai pas bien compris votre réponse. "
            "Veuillez répondre uniquement par oui ou par non."
        ),
        max_attempts=2,
    )

    if dialogue.get_state().stage == "human_transfer_required":
        tts.speak(
            "Votre situation nécessite une prise en charge "
            "humaine. Si vous présentez des symptômes graves, "
            "contactez immédiatement les services d'urgence. "
            "Aucun rendez-vous n'a été réservé.",
            AUDIO_DIR / "live_confirmation_emergency.wav",
        )
        return

    if confirmation_text is None:
        tts.speak(
            "Je ne parviens pas à confirmer votre examen. "
            "Un agent humain pourra vous aider. "
            "Aucun rendez-vous n'a été réservé.",
            AUDIO_DIR / "live_confirmation_failed.wav",
        )
        return

    confirmation = normalize_confirmation(confirmation_text)

    print("\nConfirmation reconnue :", confirmation)

    if confirmation in negative:
        dialogue.reject_exam()

        tts.speak(
            "D'accord. L'examen n'a pas été confirmé.",
            AUDIO_DIR / "live_rejected.wav",
        )

        print("Aucun rendez-vous n'a été réservé.")
        return

    if confirmation not in positive:
        print("Confirmation non valide.")
        print("Aucun rendez-vous n'a été réservé.")
        return

    # 6. Rechercher les créneaux disponibles
    tts.speak(
        "Votre examen est confirmé. "
        "Je vais rechercher les prochains "
        "créneaux disponibles.",
        AUDIO_DIR / "live_confirmed.wav",
    )

    slots = get_available_slots(
        exam["exam_id"],
        limit=3,
    )

    if not slots:
        tts.speak(
            "Je suis désolé, aucun créneau "
            "n'est disponible actuellement "
            "pour cet examen.",
            AUDIO_DIR / "live_no_slots.wav",
        )

        print("Aucun rendez-vous n'a été réservé.")
        return

    print("\n=== CRENEAUX DISPONIBLES ===")

    spoken_slots = []

    for index, slot in enumerate(slots, start=1):
        print(index, slot["start_time"])

        spoken_slots.append(
            f"Créneau numéro {index}, "
            f"{format_slot_for_voice(slot)}."
        )

    message = (
        "Voici les prochains créneaux disponibles. "
        + " ".join(spoken_slots)
        + " Quel créneau préférez-vous ?"
    )

    tts.speak(
        message,
        AUDIO_DIR / "live_available_slots.wav",
    )

    # 7. Choix vocal avec deux tentatives maximum
    def valid_slot_choice(text):
        if dialogue.check_emergency(text):
            return True

        return select_slot(text, slots) is not None

    patient_choice = listen_with_retry(
        stt=stt,
        tts=tts,
        record_function=record_patient,
        validator=valid_slot_choice,
        filename_prefix="live_slot_choice",
        retry_message=(
            "Je n'ai pas compris votre choix. "
            "Veuillez répéter uniquement le numéro "
            "du créneau, par exemple : le deuxième."
        ),
        max_attempts=2,
    )

    if dialogue.get_state().stage == "human_transfer_required":
        tts.speak(
            "Votre demande nécessite une prise en charge "
            "humaine. Si vous présentez des symptômes graves, "
            "contactez immédiatement les services d'urgence. "
            "Aucun rendez-vous n'a été réservé.",
            AUDIO_DIR / "live_slot_emergency.wav",
        )
        return

    if patient_choice is None:
        tts.speak(
            "Je ne parviens pas à identifier votre choix. "
            "Un agent humain pourra vous aider. "
            "Aucun rendez-vous n'a été réservé.",
            AUDIO_DIR / "live_slot_retry_failed.wav",
        )
        return

    # 8. Identifier le créneau choisi
    selected_slot = select_slot(patient_choice, slots)

    if selected_slot is None:
        print("Choix non valide.")
        print("Aucun rendez-vous n'a été réservé.")
        return

    # 9. Répéter le choix au patient
    tts.speak(
        "Vous avez choisi "
        + format_slot_for_voice(selected_slot)
        + ". Est-ce bien ce créneau ?",
        AUDIO_DIR / "live_selected_slot.wav",
    )

    # 10. Confirmation finale avec deux tentatives
    def valid_final_confirmation(text):
        if dialogue.check_emergency(text):
            return True

        normalized = normalize_confirmation(text)

        return (
            normalized in positive
            or normalized in negative
        )

    final_text = listen_with_retry(
        stt=stt,
        tts=tts,
        record_function=record_patient,
        validator=valid_final_confirmation,
        filename_prefix="live_booking_confirmation",
        retry_message=(
            "Je n'ai pas compris votre confirmation. "
            "Voulez-vous réellement réserver ce créneau ? "
            "Répondez uniquement par oui ou par non."
        ),
        max_attempts=2,
    )

    if dialogue.get_state().stage == "human_transfer_required":
        tts.speak(
            "Votre demande nécessite une prise en charge "
            "humaine. Si vous présentez des symptômes graves, "
            "contactez immédiatement les services d'urgence. "
            "Aucun rendez-vous n'a été réservé.",
            AUDIO_DIR / "live_booking_emergency.wav",
        )
        return

    if final_text is None:
        tts.speak(
            "Je ne peux pas confirmer votre réservation. "
            "Aucun rendez-vous n'a été enregistré. "
            "Un agent humain pourra vous aider.",
            AUDIO_DIR / "live_booking_retry_failed.wav",
        )
        return

    final_confirmation = normalize_confirmation(final_text)

    print("\nConfirmation finale reconnue :", final_confirmation)

    # 11. Vérifier la réponse finale
    if final_confirmation in negative:
        tts.speak(
            "D'accord, votre demande de réservation "
            "est annulée. Aucun rendez-vous "
            "n'a été enregistré.",
            AUDIO_DIR / "live_booking_cancelled.wav",
        )
        return

    if final_confirmation not in positive:
        print("Confirmation finale non valide.")
        print("Aucun rendez-vous n'a été réservé.")
        return

    # 12. Réserver dans SQLite
    # Référence fictive : démonstration uniquement.
    result_booking = book_appointment(
        slot_id=selected_slot["slot_id"],
        exam_id=exam["exam_id"],
        patient_reference="PATIENT_VOCAL_DEMO_001",
    )

    if result_booking["status"] == "confirmed":
        print("\n=== RENDEZ-VOUS CONFIRME ===")
        print("Numéro :", result_booking["appointment_id"])
        print("Examen :", exam["exam_name"])
        print("Date :", selected_slot["start_time"])

        tts.speak(
            "Votre rendez-vous est confirmé "
            "pour " + format_slot_for_voice(selected_slot)
            + ". Merci et à bientôt.",
            AUDIO_DIR / "live_booking_success.wav",
        )

    else:
        tts.speak(
            "Je suis désolé, ce créneau n'est "
            "plus disponible. Aucun rendez-vous "
            "n'a été réservé.",
            AUDIO_DIR / "live_booking_failed.wav",
        )

        print(
            "Réservation refusée :",
            result_booking["reason"],
        )


if __name__ == "__main__":
    main()
