
import re
import unicodedata


def normalize_text(text):
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(
        c for c in text
        if not unicodedata.combining(c)
    )
    return re.sub(r"\s+", " ", text).strip()


def qualify_request(patient_text):
    """
    Classe la demande du patient en quatre branches.

    Retourne :
    - new_appointment
    - existing_appointment
    - general_information
    - human_transfer
    """

    text = normalize_text(patient_text)
    stt_corrections = {
        "oreilles du centre": "horaires du centre",
        "horaires du sointre": "horaires du centre",
    }

    for incorrect, correct in stt_corrections.items():
        text = text.replace(incorrect, correct)

    if not text:
        return "human_transfer"

    # 1. Demande explicite d'un agent humain
    human_patterns = [
        "parler a un humain",
        "parler a une personne",
        "parler a un conseiller",
        "parler a un agent",
        "operateur",
        "reclamation",
    ]

    if any(pattern in text for pattern in human_patterns):
        return "human_transfer"

    # 2. Gestion d'un rendez-vous existant
    existing_patterns = [
        "annuler mon rendez-vous",
        "annuler mon rdv",
        "modifier mon rendez-vous",
        "modifier mon rdv",
        "deplacer mon rendez-vous",
        "reporter mon rendez-vous",
        "changer la date de mon rendez-vous",
        "j'ai deja un rendez-vous",
        "j ai deja un rendez-vous",
        "confirmer mon rendez-vous",
    ]

    if any(pattern in text for pattern in existing_patterns):
        return "existing_appointment"

    # 3. Questions d'information générale
        # 3. Questions d'information générale
    information_patterns = [
        "horaire",
        "heure d ouverture",
        "heure de fermeture",
        "a quelle heure",
        "quand ouvrez",
        "quand fermez",
        "vous ouvrez",
        "vous fermez",
        "ouverture",
        "fermeture",
        "ou se trouve",
        "ou etes-vous",
        "adresse",
        "localisation",
        "comment vous contacter",
        "numero de telephone",
        "ouvert le samedi",
        "ouvert le dimanche",
        "ouverts le samedi",
        "ouverts le dimanche",
        "quels documents",
        "quels papiers",
        "faut il apporter",
        "comment prendre rendez-vous",
        "quels examens",
        "quelles sont les oreilles du centre",
    ]

    if any(pattern in text for pattern in information_patterns):
        return "general_information"

    # 4. Nouvelle réservation
    new_patterns = [
        "prendre rendez-vous",
        "prendre un rendez-vous",
        "prendre un rdv",
        "reserver un rendez-vous",
        "reserver un creneau",
        "je voudrais une irm",
        "je voudrais un irm",
        "je voudrais un scanner",
        "je voudrais une radio",
        "je voudrais une echographie",
        "je voudrais une mammographie",
        "irm du",
        "irm de",
        "scanner du",
        "scanner de",
        "radiographie du",
        "radiographie de",
        "echographie du",
        "echographie de",
    ]

    if any(pattern in text for pattern in new_patterns):
        return "new_appointment"

        # 5. Reconnaissance des informations générales
    # même lorsque Whisper fait une erreur de transcription
    general_keywords = [
        "horaire",
        "horaires",
        "heure d ouverture",
        "ouverture",
        "adresse",
        "localisation",
        "situe",
        "documents",
        "papiers",
    ]

    if any(keyword in text for keyword in general_keywords):
        return "general_information"

    # Demande non comprise : transfert humain
    return "human_transfer"


IVR_MESSAGES = {
    "fr": (
        "Bonjour, bienvenue dans notre centre d'imagerie medicale. "
        "Pour un nouveau rendez-vous, dites 1. "
        "Pour un rendez-vous existant, dites 2. "
        "Pour une information generale, dites 3. "
        "Pour parler a un agent humain, dites 4. "
        "En cas d'urgence, signalez-le immediatement."
    ),
    "en": (
        "Hello, welcome to our medical imaging centre. "
        "For a new appointment, say 1. "
        "For an existing appointment, say 2. "
        "For general information, say 3. "
        "To speak to a human agent, say 4. "
        "Please tell us immediately if this is an emergency."
    ),
    "arabizi": (
        "Aslema, marhba bik fi centre imagerie medicale. "
        "Rendez-vous jdid, 9oul 1. "
        "Rendez-vous deja mawjoud, 9oul 2. "
        "Information, 9oul 3. "
        "Bech tahki maa agent, 9oul 4. "
        "Ken fama urgence, 9olna taw."
    )
}

IVR_CHOICES = {
    "new_appointment": {
        "1", "un", "one", "wahed",
        "nouveau rendez-vous", "nouveau rdv",
        "new appointment", "rendez-vous jdid"
    },
    "existing_appointment": {
        "2", "deux", "two", "thnin",
        "rendez-vous existant", "rdv existant",
        "existing appointment", "rendez-vous deja mawjoud"
    },
    "general_information": {
        "3", "trois", "three", "thletha",
        "information", "information generale",
        "general information"
    },
    "human_transfer": {
        "4", "quatre", "four", "arb3a",
        "autre", "other", "agent humain",
        "human agent"
    }
}


def get_ivr_message(language="fr"):
    return IVR_MESSAGES.get(language, IVR_MESSAGES["fr"])


def qualify_ivr_choice(text):

    from src.safety.multilingual_emergency import (
        detect_multilingual_emergency
    )
    from src.orchestration.confirmation_interruptions import (
        detect_confirmation_interruption
    )

    def output(branch, reason):
        return {
            "branch": branch,
            "reason": reason,
            "llm_calls": 0,
            "booking_authorized": False,
            "automatic_action_allowed": False
        }

    if not isinstance(text, str) or not text.strip():
        return output("human_transfer", "empty_choice")

    if detect_multilingual_emergency(text)["emergency_detected"]:
        return output("human_transfer", "emergency")

    if detect_confirmation_interruption(text)["action"] == "human_handoff":
        return output("human_transfer", "explicit_human_request")

    normalized = normalize_text(text).rstrip(".!?").strip()

    for branch, choices in IVR_CHOICES.items():
        if normalized in choices:
            return output(branch, "explicit_ivr_choice")

    return output("human_transfer", "unrecognized_choice")
