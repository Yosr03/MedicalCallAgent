import re
import unicodedata

from src.safety.multilingual_emergency import (
    detect_multilingual_emergency
)

from src.multilingual.arabizi_safety import (
    check_arabizi_safety
)




# Controlled Arabic-script Tunisian vocabulary.
# Unknown words are preserved, never silently removed.

ARABIC_TUNISIAN_TERMS = {
    "نحب": "nheb",
    "نبي": "nheb",
    "نعمل": "naamel",
    "ناخذ": "nekhou",
    "ناخو": "nekhou",
    "موعد": "rdv",
    "رانديفو": "rdv",
    "للركبة": "lel rokba",
    "الركبة": "rokba",
    "ركبة": "rokba",
    "اليمين": "limin",
    "يمين": "limin",
    "اليسار": "lisar",
    "يسار": "lisar",
    "للصدر": "lel sadr",
    "الصدر": "sadr",
    "للمخ": "lel mokh",
    "المخ": "mokh",
    "للكتف": "lel ktef",
    "للبطن": "lel batn",
    "سكانار": "scanner",
    "سكانير": "scanner",
    "سكانر": "scanner",
    "راديو": "radio",
    "ايكو": "echo",
    "إيكو": "echo",
    "غدوة": "ghodwa",
    "غدا": "ghodwa",
    "الصباح": "sbe7",
    "صباح": "sbe7",
    "العشية": "la3chiya",
    "اليوم": "lyoum",
    "وين": "win",
    "المركز": "el centre",
    "متاعكم": "mte3kom",
    "وقتاش": "wa9tech",
    "تحلو": "te7lou",
    "تحلوا": "te7lou",
    "مانحبش": "manhebch",
    "ما": "ma",
    "مش": "mouch",
    "موش": "mouch",
    "لا": "le",
    "نعم": "ey",
    "شكرا": "3aychek",
    "بالسلامة": "beslema",
}



# STEP113_TUNISIAN_VOCABULARY
ARABIC_TUNISIAN_TERMS.update({
    "\u0639\u0633\u0644\u0627\u0645\u0629": "aslema",
    "\u0646\u062d\u0628\u064a\u062a": "nheb",
    "\u0627\u0644\u0633\u0643\u0627\u0646\u0627\u0631": "scanner",
    "\u0633\u0643\u0627\u0646\u0627\u0631": "scanner",
    "\u062a\u0648\u0631\u0627\u0633\u064a\u0643": "thoracique",
    "\u0635\u062f\u0631": "sadr",
    "\u0634\u0646\u0648\u0629": "chnowa",
    "\u0634\u0646\u0648": "chnowa",
    "\u0634\u0646\u064a\u0629": "chneya",
    "\u0645\u0648\u062c\u0648\u062f": "mawjoud",
    "\u0645\u0648\u062c\u0648\u062f\u064a\u0646": "mawjoudin",
    "\u0646\u062d\u0643\u064a": "nahki",
    "\u0645\u0639": "maa",
    "\u0645\u0639\u0627": "maa",
    "\u0633\u0643\u0631\u062a\u064a\u0631\u0629": "secretaire",
    "\u0633\u0643\u0631\u064a\u062a\u064a\u0631": "secretaire",
    "\u0646\u0628\u062f\u0644": "nbadel",
    "\u0646\u0628\u062f\u0651\u0644": "nbadel",
    "\u0646\u0644\u063a\u064a": "nalghi",
    "\u0646\u0641\u0633\u062e": "nfassakh",
    "\u0645\u062a\u0627\u0639\u064a": "mte3i",
    "\u0641\u0645\u0627": "fama",
    "\u0627\u0644\u0645\u0648\u0639\u062f": "rdv",
    "\u0627\u0644\u0631\u0627\u0646\u062f\u064a\u0641\u0648": "rdv",
    "\u0627\u0644\u064a\u062f": "yed",
    "\u0644\u0644\u064a\u062f": "lel yed",
    "\u064a\u062f": "yed",
    "\u0627\u064a": "ey",
    "\u0625\u064a": "ey",
})


def normalize_arabic_tunisian(text):

    if not isinstance(text, str):
        return text

    text = unicodedata.normalize("NFKC", text).replace("\u061f", "?").replace("\u060c", ",")

    text = "".join(
        c for c in text
        if not unicodedata.combining(c)
        and c != "\u0640"
    )

    return re.sub(
        r"[\u0621-\u064a]+",
        lambda m: ARABIC_TUNISIAN_TERMS.get(
            m.group(0), m.group(0)
        ),
        text
    )


def normalize(text):
    text = normalize_arabic_tunisian(text)

    text = unicodedata.normalize(
        "NFKD", text.casefold()
    )

    text = "".join(
        char for char in text
        if not unicodedata.combining(char)
    )

    text = text.replace("\u2019", "'")

    text = re.sub(
        r"[-_]", " ", text
    )

    text = re.sub(
        r"\s+", " ", text
    )

    return text.strip().rstrip(".?!,").strip()


MODALITIES = {

    "irm": "MRI",
    "mri": "MRI",
    "scanner": "CT scan",
    "scan": "CT scan",
    "radio": "X-ray",
    "radiographie": "X-ray",
    "echographie": "ultrasound",
    "echo": "ultrasound",
    "mammographie": "mammogram",

}


ANATOMY = {

    "rokba": "knee",
    "rekba": "knee",
    "genou": "knee",
    "mokh": "brain",
    "mo5": "brain",
    "ras": "head",
    "cerveau": "brain",
    "sadr": "chest",
    "thoracique": "chest",
    "yed": "hand",
    "thorax": "chest",
    "batn": "abdomen",
    "ventre": "abdomen",
    "abdomen": "abdomen",
    "ktef": "shoulder",
    "epaule": "shoulder",
    "cheville": "ankle",
    "poignet": "wrist",

}


LATERALITY = {

    "limin": "right",
    "lymin": "right",
    "ymin": "right",
    "imin": "right",
    "droit": "right",
    "droite": "right",

    "lisar": "left",
    "lissar": "left",
    "ysar": "left",
    "isar": "left",
    "gauche": "left",

}


WANT = r"(?:nheb|n7eb|n7ib|nhib)"

RDV = r"(?:rendez vous|rdv)"

MODALITY_PATTERN = "|".join(
    MODALITIES
)

ANATOMY_PATTERN = "|".join(
    ANATOMY
)

SIDE_PATTERN = "|".join(
    LATERALITY
)


EXAM_PATTERN = (

    rf"{WANT}\s+"

    rf"(?:(?:naamel|na3mel|na3mil|ne3mel)\s+"

    rf"|(?:nekhou|ne5ou|nekhod)\s+{RDV}\s+"

    rf"(?:lel|lil|pour)\s+)?"

    rf"(?P<modality>{MODALITY_PATTERN})"

    rf"(?:\s+(?:(?:lel|lil|fil|fi|pour)\s+)?"

    rf"(?P<anatomy>{ANATOMY_PATTERN}))?"

    rf"(?:\s+(?P<side>{SIDE_PATTERN}))?"

)


HUMAN_PATTERNS = [

    rf"{WANT}\s+nahki\s+ma(?:a|3a)\s+"
    r"(?:secretaire|agent|receptionniste)",

    r"tnajmou\s+t7awluni\s+lel\s+agent",

    rf"{WANT}\s+nahki\s+ma3a\s+"
    r"(?:insan|wehed)",

]


CANCEL_PATTERNS = [

    rf"{WANT}\s+"
    rf"(?:nfassakh|nfassa5|nannuli|nannuler|nalghi)"
    rf"\s+(?:el\s+)?{RDV}(?:\s+mte3i)?",

]


RESCHEDULE_PATTERNS = [

    rf"{WANT}\s+"
    rf"(?:nbaddel|nbadel|n2akher|n2a5er)"
    rf"\s+(?:el\s+)?{RDV}(?:\s+mte3i)?",

    rf"3andi\s+{RDV}\s+w\s+"
    rf"{WANT}\s+nbaddlou",

    rf"najem\s+n2akher\s+(?:el\s+)?{RDV}",

]


FAQ_PATTERNS = [
    (
        r"(?:chnowa|chneya|chniya)\s+(?:les|el)\s+horaires"
        r"(?:\s+mte3kom)?",
        "What are your opening hours?"
    ),
    (
        r"(?:te5dmou|tekhdmou|te7lou)\s+(?:nhar\s+)?dimanche",
        "Are you open on Sundays?"
    ),

    ('wa9tech\\ te7lou', 'What are your opening hours?'),
    ('wa9tech\\ t7ellou', 'What are your opening hours?'),
    ('wakteh\\ tehlou', 'What are your opening hours?'),
    ('wa9tech\\ te7ellou', 'What are your opening hours?'),
    ('wa9tech\\ tsakkrou', 'What are your opening hours?'),
    ('win\\ mawjoud\\ el\\ centre', 'Where is your clinic located?'),
    ('win\\ el\\ centre', 'Where is your clinic located?'),
    ('chnowa\\ el\\ wara9\\ elli\\ lezem\\ njibhom', 'What documents should I bring?'),
    ('chnowa\\ el\\ wara9\\ lezem\\ njib', 'What documents should I bring?'),
    ('(?:wa9tech|wa9tash|wa9tach|wakteh)\\s+(?:te7lou|t7ellou|tehlou|te7ellou|tsakkrou)(?:\\s+(?:el\\s+)?centre)?', 'What are your opening hours?'),
    ('(?:nheb|n7eb|n7ib|nhib)\\s+(?:naaref|na3ref|na3raf|naaraf)\\s+(?:(?:les|el)\\s+)?horaires(?:\\s+(?:mte3kom|mte3\\s+el\\s+centre))?', 'What are your opening hours?'),
    ('win\\s+(?:el\\s+)?centre(?:\\s+mte3kom)?', 'Where is your clinic located?'),


    (
        r"(?:wa9tech|wa9tash|wa9tach)"
        r"\s+(?:te7lou|t7ellou|tehlou)"
        r"\s+(?:el\s+)?centre",

        "What time does the center open?"
    ),

    (
        r"win\s+mawjoud\s+(?:el\s+)?centre"
        r"(?:\s+mte3kom)?",

        "Where is your center located?"
    ),

    (
        r"chnowa\s+el\s+wara9\s+elli\s+njibhom",

        "Which documents should I bring?"
    ),

    (
        r"lezemni\s+nkoun\s+sayem\s+9bal\s+el\s+examen",

        "Do I need to fast before the examination?"
    ),

    (
        rf"fama\s+{RDV}\s+ghodwa",

        "Is there an appointment available tomorrow?"
    ),

]


def full_match(text, patterns):

    return any(
        re.fullmatch(pattern, text)
        for pattern in patterns
    )


class ArabiziMedicalNormalizer:

    def _normalize_single(self, text):

        result = {

            "original": text,
            "source_language": "arabizi",
            "translated": None,
            "status": "needs_clarification",
            "automatic_action_allowed": False,
            "booking_authorized": False,
            "method": "controlled_domain_normalization",

        }

        if not isinstance(text, str) or not text.strip():

            return {
                **result,
                "reason": "empty_text"
            }

        normalized = normalize(text)

        # 1. Urgence avant toute normalisation.

        if detect_multilingual_emergency(
            text
        )["emergency_detected"]:

            return {

                **result,
                "status": "emergency_handoff",
                "reason": "emergency_detected",

            }

        safety = check_arabizi_safety(text)

        if safety["reason"] == "possible_emergency":

            return {

                **result,
                "status": "emergency_handoff",
                "reason": "possible_emergency",

            }

        # 2. Les negations ne doivent jamais
        # devenir des demandes positives.

        if not safety["safe_for_automatic_translation"]:

            return {

                **result,
                "reason": safety["reason"],

            }

        if re.search(
            r"\b(?:manich|menich|mouch|moch|mech|bla)\b",
            normalized
        ):

            return {

                **result,
                "reason": "possible_negation",

            }

        # 3. Demande explicite de transfert humain.

        if full_match(normalized, HUMAN_PATTERNS):

            return {

                **result,
                "translated": "I want to speak to a human agent.",
                "status": "human_handoff_requested",
                "reason": "explicit_human_request",

            }

        # 4. Reservation d'un examen.

        exam = re.fullmatch(
            EXAM_PATTERN,
            normalized
        )

        if exam:

            modality = MODALITIES[
                exam.group("modality")
            ]

            anatomy = ANATOMY.get(
                exam.group("anatomy")
            )

            side = LATERALITY.get(
                exam.group("side")
            )

            if side and not anatomy:

                return {

                    **result,
                    "reason": "laterality_without_anatomy",

                }

            if anatomy and side:

                english = (
                    f"I want to book an appointment "
                    f"for {modality} of my "
                    f"{side} {anatomy}."
                )

            elif anatomy:

                english = (
                    f"I want to book an appointment "
                    f"for {modality} of the {anatomy}."
                )

            else:

                english = (
                    f"I want to book an appointment "
                    f"for {modality}."
                )

            return {

                **result,

                "translated": english,

                "status": "normalized",

                "reason": "controlled_exam_pattern",

                "entities": {

                    "modality": modality,
                    "anatomy": anatomy,
                    "laterality": side,

                },

            }

        # 5. Annulation.

        if full_match(normalized, CANCEL_PATTERNS):

            return {

                **result,

                "translated": (
                    "I want to cancel my appointment."
                ),

                "status": "normalized",

                "reason": "controlled_cancellation",

            }

        # 6. Modification.

        if full_match(normalized, RESCHEDULE_PATTERNS):

            return {

                **result,

                "translated": (
                    "I want to reschedule my appointment."
                ),

                "status": "normalized",

                "reason": "controlled_rescheduling",

            }

        # 7. Informations generales.

        for pattern, english in FAQ_PATTERNS:

            if re.fullmatch(pattern, normalized):

                return {

                    **result,
                    "translated": english,
                    "status": "normalized",
                    "reason": "controlled_faq",

                }

        # 8. Aucune approximation pour les
        # demandes qui sortent du perimetre.

        return {

            **result,
            "reason": "unsupported_or_complex_request",

        }




# CONTROLLED_COMPOSITION

TIME_EXPRESSIONS = {

    "ghodwa": "tomorrow",
    "ghodwa sbe7": "tomorrow morning",
    "ghodwa la3chiya": "tomorrow afternoon",
    "lyoum": "today",
    "ba3d ghodwa": "the day after tomorrow",
    "jem3a jeya": "next week",

}


COMPOSITION_SEPARATOR = (

    r"\s+(?:w|ou)\s+"
    r"(?=(?:nheb|n7eb|n7ib|nhib|nahki|"
    r"najem|tnajmou|wa9tech|win|chnowa)\b)"

)


def normalize_component(self, text):

    normalized = normalize(text)

    # Conserver les expressions temporelles
    # uniquement dans les reservations reconnues.

    for expression in sorted(
        TIME_EXPRESSIONS,
        key=len,
        reverse=True
    ):

        suffix = " " + expression

        if normalized.endswith(suffix):

            base = normalized[:-len(suffix)].strip()

            result = self._normalize_single(base)

            if (
                result["status"] == "normalized"
                and result.get("reason")
                == "controlled_exam_pattern"
            ):

                result["original"] = text

                result["translated"] = (

                    result["translated"].rstrip(".")

                    + " "

                    + TIME_EXPRESSIONS[expression]

                    + "."

                )

                result["temporal_expression"] = (
                    TIME_EXPRESSIONS[expression]
                )

                return result

    # Formulations informatives supplementaires.

    faq_aliases = {

        "nheb naaref wa9tech te7lou":
            "wa9tech te7lou el centre",

        "nheb naaref el wara9":
            "chnowa el wara9 elli njibhom",

        "nheb naaref win mawjoud el centre":
            "win mawjoud el centre",

    }

    if normalized in faq_aliases:

        result = self._normalize_single(
            faq_aliases[normalized]
        )

        result["original"] = text

        return result

    # Demande humaine sans repetition de nheb.

    if normalized == "nahki maa secretaire":

        result = self._normalize_single(
            "nheb nahki maa secretaire"
        )

        result["original"] = text

        return result

    return self._normalize_single(text)


def normalize_composed(self, text):

    if not isinstance(text, str) or not text.strip():

        return self._normalize_single(text)

    text = normalize_arabic_tunisian(text)

    # Verifier la demande complete avant segmentation.

    original_result = self._normalize_single(text)

    if original_result["status"] in {

        "emergency_handoff",
        "human_handoff_requested",
        "normalized",

    }:

        return original_result

    normalized = normalize(text)

    safety = check_arabizi_safety(text)

    if not safety["safe_for_automatic_translation"]:

        return original_result

    if original_result.get("reason") == "possible_negation":

        return original_result

    parts = re.split(
        COMPOSITION_SEPARATOR,
        normalized
    )

    if len(parts) == 1:

        return normalize_component(self, text)

    if len(parts) > 3:

        return {

            **original_result,
            "reason": "too_many_components",

        }

    results = [

        normalize_component(self, part)

        for part in parts

    ]

    # Urgence prioritaire sur tous les segments.

    for result in results:

        if result["status"] == "emergency_handoff":

            return {

                **result,
                "original": text,

            }

    # Demande humaine prioritaire.

    for result in results:

        if result["status"] == "human_handoff_requested":

            return {

                **result,
                "original": text,

            }

    # Aucun segment ne doit etre perdu.

    if any(

        result["status"] != "normalized"

        for result in results

    ):

        return {

            **original_result,
            "reason": "unresolved_component",
            "components": results,

        }

    # Deux examens distincts necessitent une
    # clarification avant le matching catalogue.

    exams = [

        result["entities"]

        for result in results

        if "entities" in result

    ]

    if len(exams) > 1:

        return {

            **original_result,
            "reason": "multiple_examinations",
            "components": results,

        }

    translations = [

        result["translated"].rstrip(".?!")

        for result in results

    ]

    translated = translations[0]

    for sentence in translations[1:]:

        translated += ", and " + sentence

    return {

        **original_result,

        "translated": translated + ".",

        "status": "normalized",

        "reason": "controlled_multi_intent",

        "components": results,

        "entities": exams[0] if exams else {},

        "automatic_action_allowed": False,

        "booking_authorized": False,

    }


ArabiziMedicalNormalizer.normalize = normalize_composed
