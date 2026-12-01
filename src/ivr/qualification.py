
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

