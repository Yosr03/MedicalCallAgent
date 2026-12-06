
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
        "Pour prendre rendez-vous, dites nouveau rendez-vous. "
        "Pour modifier un rendez-vous, dites modifier mon rendez-vous. "
        "Pour une information generale, dites information generale. "
        "Pour parler a une personne, dites agent humain. "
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
        "informations", "informations generales",
        "general informations",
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


def _qualify_ivr_choice_original(text):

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

    # STEP110_TUNISIAN_IVR
    # Safety checks above continue to use the original text.
    qualification_text = text

    if re.search(r"[\u0600-\u06ff]", text):
        from src.multilingual.arabizi_medical_normalizer import (
            normalize_arabic_tunisian
        )

        candidate = normalize_arabic_tunisian(text)

        if isinstance(candidate, str):
            normalized_candidate = candidate

        elif isinstance(candidate, dict):
            normalized_candidate = None

            if candidate.get("status") == "normalized":
                normalized_candidate = (
                    candidate.get("normalized_text")
                    or candidate.get("text")
                    or candidate.get("arabizi_text")
                )

        else:
            normalized_candidate = None

        if (
            isinstance(normalized_candidate, str)
            and normalized_candidate.strip()
            and not re.search(
                r"[\u0600-\u06ff]",
                normalized_candidate
            )
        ):
            qualification_text = normalized_candidate

    normalized = normalize_text(qualification_text)
    normalized = re.sub(r"[^a-z0-9\s-]", " ", normalized)
    normalized = re.sub(r"\s+", " ", normalized).strip()

    normalized = re.sub(
        r"^(?:je choisis |je voudrais |option |numero |choix |number )+",
        "",
        normalized
    ).strip()


    normalized = re.sub(
        r"^(?:(?:bonjour|bonsoir|salut|allo|s il vous plait|je voudrais|j aimerais|je souhaite)\s+)+",
        "",
        normalized
    ).strip()

    normalized = re.sub(
        r"\s+(?:s il vous plait|merci)$",
        "",
        normalized
    ).strip()

    if re.fullmatch(
        r"(?:savoir )?(?:quand vous (?:etes ouvert(?:s|es)?|ouvrez|fermez)|a quelle heure vous (?:ouvrez|fermez))",
        normalized
    ):
        return output("general_information", "explicit_ivr_choice")

    for branch, choices in IVR_CHOICES.items():
        if normalized in choices:
            return output(branch, "explicit_ivr_choice")


    natural_choices = {
        "new_appointment": {
            "je souhaite prendre un rendez-vous",
            "je souhaite prendre un nouveau rendez-vous",
            "je veux prendre un rendez-vous",
            "prendre un rendez-vous",
            "prendre rendez-vous",
            "prendre un nouveau rendez-vous"
        },
        "existing_appointment": {
            "je souhaite modifier mon rendez-vous",
            "je vais modifier mon rendez-vous",
            "je veux modifier mon rendez-vous",
            "modifier mon rendez-vous",
            "annuler mon rendez-vous",
            "reporter mon rendez-vous"
        },
        "general_information": {
            "obtenir des informations",
            "prendre des informations",
            "avoir des informations",
            "je souhaite obtenir des informations",
            "je souhaite prendre des informations",
            "je souhaite avoir des informations",
            "je veux des informations",
            "j aimerais obtenir des informations",
            "des informations"
        },
        "human_transfer": {
            "je souhaite parler a un agent humain",
            "je souhaite parler un agent humain",
            "parler a un agent humain",
            "parler a un humain"
        }
    }

    for branch, choices in natural_choices.items():
        if normalized in choices:
            return output(branch, "explicit_ivr_choice")


    direct_faq_patterns = [
        r"^(?:quels|quelles) sont vos horaires(?: d ouverture)?$",
        r"^(?:quels|quelles) sont vos disponibilites d ouverture$",
        r"^a quelle heure (?:ouvrez|fermez) vous$",
        r"^(?:quel est|quelle est) votre adresse$",
        r"^vous pouvez obtenir des informations$",
        r"^je souhaite des informations$"
    ]

    if any(
        re.fullmatch(pattern, normalized)
        for pattern in direct_faq_patterns
    ):
        return output(
            "general_information",
            "explicit_ivr_choice"
        )


    # Natural requests: qualification only, never authorization.
    natural = normalized.replace("-", " ")
    natural = re.sub(r"\s+", " ", natural).strip()

    # Do not infer a positive booking intention from negation.
    negative = bool(re.search(
        r"\b(?:ne|n|pas|jamais|not|don t|never)\b",
        natural
    ))

    if negative:
        return output("human_transfer", "unrecognized_choice")

    admin = bool(re.search(
        r"\b(?:annuler|modifier|deplacer|reporter|"
        r"reprogrammer|cancel|reschedule)\b",
        natural
    ))

    appointment = bool(re.search(
        r"\b(?:rendez vous|rdv|appointment)\b",
        natural
    ))

    if admin and appointment:
        return output(
            "existing_appointment",
            "natural_detailed_request"
        )

    information = bool(re.search(
        r"\b(?:horaires?|adresse|disponibilites?|"
        r"creneaux disponibles|places disponibles|"
        r"documents|papiers|parking|"
        r"opening hours|availability|available slots|address)\b",
        natural
    ))

    booking = bool(re.search(
        r"\b(?:prendre|reserver|fixer|obtenir|"
        r"book|schedule|make)\s+"
        r"(?:(?:un|une|nouveau|nouvel|a|an|new|my)\s+)*"
        r"(?:rendez vous|rdv|appointment|creneau)\b",
        natural
    ))

    exam = bool(re.search(
        r"\b(?:irm|scanner|radio|radiographie|"
        r"echographie|mammographie|mri|"
        r"ct scan|x ray|ultrasound|mammogram)\b",
        natural
    ))

    procedural_question = bool(re.search(
        r"^(?:comment|how to|how do i)\b",
        natural
    ))

    if procedural_question and (booking or appointment):
        return output(
            "general_information",
            "natural_detailed_request"
        )

    if booking and exam and not admin:
        return output(
            "new_appointment",
            "natural_detailed_request"
        )

    if information and not booking:
        return output(
            "general_information",
            "natural_detailed_request"
        )

    exam_request = bool(re.match(
        r"^(?:(?:je veux|je dois|je souhaite|"
        r"j aimerais|faire|passer|avoir|"
        r"i want|i need|to book)\s+)*"
        r"(?:(?:un|une|a|an)\s+)?"
        r"(?:irm|scanner|radio|radiographie|"
        r"echographie|mammographie|mri|"
        r"ct scan|x ray|ultrasound|mammogram)\b",
        natural
    ))

    if exam_request and not admin:
        return output(
            "new_appointment",
            "natural_detailed_request"
        )

    if booking and not admin:
        return output(
            "new_appointment",
            "natural_detailed_request"
        )


    # Multilingual qualification.
    # Routing only: no medical or booking authorization.

    multi = normalized.replace("-", " ")
    multi = re.sub(r"[^\w\s]", " ", multi)
    multi = " ".join(multi.split())

    negative_multi = bool(re.search(
        r"\b(?:not|never|dont|don t|"
        r"ma nhebch|manhebch|"
        r"ma n7ebbech|man7ebch|"
        r"mouch|mech)\b",
        multi
    ))

    if negative_multi:
        return output("human_transfer", "unrecognized_choice")

    english_exam = bool(re.search(
        r"\b(?:mri|ct scan|ct|x ray|"
        r"ultrasound|mammogram|radiography)\b",
        multi
    ))

    english_booking = bool(re.search(
        r"\b(?:book|schedule|arrange|"
        r"would like|want|need)\b",
        multi
    ))

    tunisian_exam = bool(re.search(
        r"\b(?:irm|scanner|radio|"
        r"echographie|echo|mammographie)\b",
        multi
    ))

    tunisian_booking = bool(re.search(
        r"\b(?:nheb|n7eb|n7ebbe|"
        r"neheb|n7ib|naamel|na3mel|"
        r"ne5ou|nekh eth|nekhou|"
        r"nakhou|nhab)\b",
        multi
    ))

    information_multi = bool(re.search(
        r"\b(?:where|location|address|"
        r"opening hours|working hours|"
        r"available slots|availability|"
        r"win|wa9tech|waktech|"
        r"horaires|disponibilites)\b",
        multi
    ))

    admin_multi = bool(re.search(
        r"\b(?:cancel|reschedule|"
        r"annuler|modifier|"
        r"nbadel|nbaddel|"
        r"nannuli|nannouli)\b",
        multi
    ))

    appointment_multi = bool(re.search(
        r"\b(?:appointment|rendez vous|rdv)\b",
        multi
    ))

    if admin_multi and appointment_multi:
        return output(
            "existing_appointment",
            "natural_detailed_request"
        )

    if information_multi:
        return output(
            "general_information",
            "natural_detailed_request"
        )

    if english_exam and english_booking and not admin_multi:
        return output(
            "new_appointment",
            "natural_detailed_request"
        )

    if tunisian_exam and tunisian_booking and not admin_multi:
        return output(
            "new_appointment",
            "natural_detailed_request"
        )

    return output("human_transfer", "unrecognized_choice")


def qualify_ivr_choice(patient_text):
    import re
    result = _qualify_ivr_choice_original(patient_text)


    # STEP113: controlled Tunisian routing.
    # Preserve previously detected emergency and human requests.
    if (
        isinstance(patient_text, str)
        and result.get("reason") == "unrecognized_choice"
        and re.search(
            r"[\u0600-\u06ff]|\b(?:nheb|n7eb|n7ib|nhib|"
            r"wa9tech|chnowa|chneya|chniya|win|"
            r"te5dmou|tekhdmou|te7lou|fama)\b",
            patient_text.casefold()
        )
    ):
        from src.multilingual.arabizi_medical_normalizer import (
            ArabiziMedicalNormalizer
        )

        candidate = ArabiziMedicalNormalizer().normalize(patient_text)

        if candidate.get("status") in {
            "emergency_handoff", "human_handoff_requested"
        }:
            return {
                **result,
                "branch": "human_transfer",
                "reason": (
                    "emergency"
                    if candidate["status"] == "emergency_handoff"
                    else "explicit_human_request"
                )
            }

        if candidate.get("status") == "normalized":
            translated = candidate.get("translated")
            if translated:
                routed = _qualify_ivr_choice_original(translated)
                if routed.get("branch") != "human_transfer":
                    return {
                        **routed,
                        "reason": "natural_detailed_request"
                    }

    # Never override an already recognized request.
    if result.get("reason") != "unrecognized_choice":
        return result

    if not isinstance(patient_text, str):
        return result

    import re
    import unicodedata

    text = "".join(
        c for c in unicodedata.normalize(
            "NFKD", patient_text.casefold()
        )
        if not unicodedata.combining(c)
    )

    text = re.sub(r"[^\w\s]", " ", text)
    text = " ".join(text.split())

    # Exact administrative questions only.
    patterns = (
        r"(?:what|which) (?:types of |kinds of )?"
        r"(?:exams|examinations|scans|imaging services)"
        r" do you (?:offer|provide|perform)",

        r"what (?:are your|are the) opening hours",

        r"what time do you (?:open|close)",

        r"when (?:are you open|do you open|do you close)",

        r"where is your (?:medical |imaging )?"
        r"(?:center|centre) located",

        r"what is your address",

        r"quels (?:types d )?examens "
        r"(?:proposez vous|realisez vous|faites vous)",

        r"quels sont les types d examens "
        r"(?:disponibles|proposes)",

        r"a quelle heure (?:ouvrez vous|fermez vous)",

        r"quels sont vos horaires d ouverture"
    )

    text = re.sub(
        r"^(?:hello|hi|bonjour|bonsoir)\s+",
        "", text
    )

    if any(re.fullmatch(p, text) for p in patterns):
        return {
            **result,
            "branch": "general_information",
            "reason": "natural_detailed_request"
        }

    return result
