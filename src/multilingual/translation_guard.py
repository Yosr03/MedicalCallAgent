import re

import unicodedata





CONCEPTS = {



    "modality": {



        "mri": {

            "fr": r"\b(?:irm|imagerie par resonance magnetique)\b",

            "en": r"\b(?:mri|magnetic resonance imaging)\b",

        },



        "ct": {

            "fr": r"\b(?:scanner|tdm|tomodensitometrie)\b",

            "en": r"\b(?:ct scan|ct|computed tomography)\b",

        },



        "xray": {

            "fr": r"\b(?:radio|radiographie)\b",

            "en": r"\b(?:x ray|radiography|radiograph)\b",

        },



        "ultrasound": {

            "fr": r"\b(?:echographie|echo)\b",

            "en": r"\b(?:ultrasound|sonography)\b",

        },



        "mammogram": {

            "fr": r"\b(?:mammographie)\b",

            "en": r"\b(?:mammogram|mammography)\b",

        },



    },



    "anatomy": {



        "knee": {

            "fr": r"\bgenoux?\b",

            "en": r"\bknees?\b",

        },



        "brain": {

            "fr": r"\b(?:cerveau|cerebral|cerebrale)\b",

            "en": r"\b(?:brain|cerebral)\b",

        },



        "head": {

            "fr": r"\btete\b",

            "en": r"\bhead\b",

        },



        "chest": {

            "fr": r"\b(?:thorax|thoracique|poitrine)\b",

            "en": r"\b(?:chest|thorax|thoracic)\b",

        },



        "abdomen": {

            "fr": r"\b(?:abdomen|abdominale?|ventre)\b",

            "en": r"\b(?:abdomen|abdominal)\b",

        },



        "shoulder": {

            "fr": r"\bepaules?\b",

            "en": r"\bshoulders?\b",

        },



        "ankle": {

            "fr": r"\bchevilles?\b",

            "en": r"\bankles?\b",

        },



        "wrist": {

            "fr": r"\bpoignets?\b",

            "en": r"\bwrists?\b",

        },



    },



    "laterality": {



        "right": {

            "fr": r"\b(?:droit|droite)\b",

            "en": r"\bright\b",

        },



        "left": {

            "fr": r"\bgauche\b",

            "en": r"\bleft\b",

        },



        "bilateral": {

            "fr": r"\b(?:bilateral|bilaterale|des deux cotes)\b",

            "en": r"\b(?:bilateral|both sides)\b",

        },



    },



    "time": {



        "day_after_tomorrow": {

            "fr": r"\bapres demain\b",

            "en": r"\b(?:the )?day after tomorrow\b",

        },



        "tomorrow": {

            "fr": r"\bdemain\b",

            "en": r"\btomorrow\b",

        },



        "today": {

            "fr": r"\baujourd'hui\b",

            "en": r"\btoday\b",

        },



        "next_week": {

            "fr": r"\bsemaine prochaine\b",

            "en": r"\bnext week\b",

        },



        "morning": {

            "fr": r"\bmatin\b",

            "en": r"\bmorning\b",

        },



        "afternoon": {

            "fr": r"\bapres midi\b",

            "en": r"\bafternoon\b",

        },



    },



    "sensitive": {



        "injection": {

            "fr": r"\binjection\b",

            "en": r"\binjection\b",

        },



        "contrast": {

            "fr": r"\bproduit de contraste\b",

            "en": r"\bcontrast(?: agent| medium)?\b",

        },



        "pregnancy": {

            "fr": r"\b(?:enceinte|grossesse)\b",

            "en": r"\b(?:pregnant|pregnancy)\b",

        },



        "pacemaker": {

            "fr": r"\b(?:pacemaker|stimulateur cardiaque)\b",

            "en": r"\bpacemaker\b",

        },



        "allergy": {

            "fr": r"\b(?:allergie|allergique)\b",

            "en": r"\b(?:allergy|allergic)\b",

        },



    },



}





NEGATION = {



    "fr": (

        r"\b(?:ne|n')\s*.*?\b(?:pas|jamais|plus)\b"

        r"|\b(?:sans|aucun|aucune|non)\b"

        r"|\bpas\b"

    ),



    "en": (

        r"\b(?:not|never|without|no|cannot)\b"

        r"|\b\w+n't\b"

    ),



}





def normalize(text):



    text = unicodedata.normalize(

        "NFKD", text.casefold()

    )



    text = "".join(

        char for char in text

        if not unicodedata.combining(char)

    )



    text = text.replace("\u2019", "'")



    text = re.sub(r"[-_]", " ", text)



    return re.sub(r"\s+", " ", text).strip()





def extract_entities(text, language):



    if language not in {"fr", "en"}:



        raise ValueError("Unsupported language")



    normalized = normalize(text)



    entities = {}



    for category, concepts in CONCEPTS.items():



        detected = set()



        working_text = normalized



        for concept, patterns in concepts.items():



            pattern = patterns[language]



            if re.search(pattern, working_text):



                detected.add(concept)



                # Avoid counting tomorrow twice in

                # the day after tomorrow.



                if category == "time":



                    working_text = re.sub(

                        pattern, " ", working_text

                    )



        entities[category] = sorted(detected)



    entities["negation"] = bool(

        re.search(NEGATION[language], normalized)

    )



    return entities





def check_translation(

    original,

    translated,

    source_language,

    target_language

):



    result = {



        "consistent": False,

        "status": "needs_clarification",

        "automatic_action_allowed": False,

        "booking_authorized": False,

        "issues": [],



    }



    if (

        not isinstance(original, str)

        or not isinstance(translated, str)

        or not original.strip()

        or not translated.strip()

    ):



        result["issues"].append("empty_translation")



        return result



    if (

        source_language not in {"fr", "en"}

        or target_language not in {"fr", "en"}

    ):



        result["issues"].append("unsupported_language")



        return result



    source = extract_entities(

        original, source_language

    )



    target = extract_entities(

        translated, target_language

    )



    result["source_entities"] = source

    result["target_entities"] = target



    for category in CONCEPTS:



        missing = set(source[category]) - set(

            target[category]

        )



        added = set(target[category]) - set(

            source[category]

        )



        for entity in sorted(missing):



            result["issues"].append(

                f"missing:{category}:{entity}"

            )



        for entity in sorted(added):



            result["issues"].append(

                f"added:{category}:{entity}"

            )



    if source["negation"] != target["negation"]:



        result["issues"].append(

            "negation_changed"

        )



    # Global negation detection cannot establish

    # which specific action or entity is negated.



    elif source["negation"]:



        result["issues"].append(

            "negation_scope_requires_review"

        )



    if not result["issues"]:



        result["consistent"] = True

        result["status"] = "consistent"



    return result









def normalize_translated_terminology(

    original,

    translated

):



    corrections = []



    source = extract_entities(

        original, "fr"

    )



    target = extract_entities(

        translated, "en"

    )



    if (

        source["modality"] == ["ct"]

        and not target["modality"]

        and not source["negation"]

        and not target["negation"]

    ):



        # Only replace scanner in a medical

        # request supported by the French source.



        normalized_source = normalize(original)



        medical_context = re.search(

            r"\b(?:rendez vous|examen|patient|"

            r"cerveau|cerebral|thorax|abdomen|"

            r"genou|medical)\b",

            normalized_source

        )



        scanner_count = len(

            re.findall(

                r"\bscanner\b",

                translated,

                flags=re.IGNORECASE

            )

        )



        if medical_context and scanner_count == 1:



            translated = re.sub(

                r"\bscanner\b",

                "CT scan",

                translated,

                count=1,

                flags=re.IGNORECASE

            )



            corrections.append(

                "contextual_scanner_to_ct_scan"

            )





    # Controlled medical synonyms, grounded in the source.

    import unicodedata



    source_text = "".join(

        c for c in unicodedata.normalize(

            "NFKD", original.casefold()

        )

        if not unicodedata.combining(c)

    )



    medical_terms = (

        r"thoracique|thorax|abdominal|abdomen|"

        r"cerebral|cerveau|pelvien|pelvis|"

        r"lombaire|cervical|genou|hanche|"

        r"epaule|poignet|cheville|pulmonaire|"

        r"cardiaque|coronaire|renal|urinaire|"

        r"sinus|rachis|osseux|hepatique|"

        r"membre|coude|pied|main"

    )



    if (

        re.search(r"\bscanner\b", source_text)

        and re.search(medical_terms, source_text)

        and not re.search(r"\bct\b", translated, re.I)

        and len(re.findall(r"\bscanner\b", translated, re.I)) == 1

    ):

        translated = re.sub(

            r"\bscanner\b",

            "CT scan",

            translated,

            count=1,

            flags=re.I

        )

        corrections.append("medical_scanner_to_ct_scan")



    if re.search(r"\bechographie\b", source_text):

        translated, count = re.subn(

            r"\bechography\b",

            "ultrasound",

            translated,

            flags=re.I

        )

        if count:

            corrections.append("echography_to_ultrasound")



    return translated, corrections







def restore_temporal_translation(

    original,

    translated,

    reference=None

):

    from datetime import datetime



    from src.appointment.temporal_constraints import (

        extract_temporal_constraints,

        normalize_text,

    )



    if reference is None:

        reference = datetime.now()



    def output(status, reason=None, text=None, corrections=None):

        return {

            "status": status,

            "reason": reason,

            "translated": translated if text is None else text,

            "corrections": corrections or [],

            "booking_authorized": False,

            "automatic_action_allowed": False,

        }



    source = extract_temporal_constraints(

        original, reference

    )



    target = extract_temporal_constraints(

        translated, reference

    )



    # Avoid silently interpreting "ce soir"

    # as an evening on an unspecified date.



    if re.search(

        r"\b(?:ce soir|tonight)\b",

        normalize_text(original)

        + " "

        + normalize_text(translated)

    ):

        return output(

            "needs_clarification",

            "unsupported_evening_expression"

        )



    if (

        source["status"] == "needs_clarification"

        or target["status"] == "needs_clarification"

    ):

        return output(

            "needs_clarification",

            "ambiguous_temporal_constraints"

        )



    fields = ("date_from", "date_to", "period")



    if all(source[k] == target[k] for k in fields):

        return output("unchanged")



    for key in fields:



        if (

            target[key] is not None

            and source[key] != target[key]

        ):

            return output(

                "needs_clarification",

                "temporal_conflict"

            )



    # Restrict automatic restoration to a single,

    # unambiguous request with no negation.



    source_entities = extract_entities(original, "fr")

    target_entities = extract_entities(translated, "en")



    if (

        source_entities["negation"]

        or target_entities["negation"]

    ):

        return output(

            "needs_clarification",

            "negation_requires_review"

        )



    if any(

        source_entities[k] != target_entities[k]

        for k in (

            "modality", "anatomy",

            "laterality", "sensitive"

        )

    ):

        return output(

            "needs_clarification",

            "non_temporal_inconsistency"

        )



    if re.search(

        r"\b(?:et|ou|mais|and|or|but)\b|[;?!]",

        original.strip().rstrip(".?!")

    , flags=re.IGNORECASE):

        return output(

            "needs_clarification",

            "complex_temporal_scope"

        )



    additions = []



    if source["date_from"] and not target["date_from"]:



        phrases = {

            "day_after_tomorrow": "the day after tomorrow",

            "tomorrow": "tomorrow",

            "today": "today",

            "next_week": "next week",

            "this_week": "this week",

        }



        from src.appointment.temporal_constraints import (

            DATE_PATTERNS,

        )



        normalized = normalize_text(original)



        for label, pattern in DATE_PATTERNS:



            if re.search(pattern, normalized):

                additions.append(phrases[label])

                break



        else:



            if source["date_from"] == source["date_to"]:

                additions.append(

                    "on " + source["date_from"]

                )

            else:

                return output(

                    "needs_clarification",

                    "unsupported_date_restoration"

                )



    if source["period"] and not target["period"]:



        periods = {

            "morning": "in the morning",

            "afternoon": "in the afternoon",

            "evening": "in the evening",

        }



        additions.append(periods[source["period"]])



    if not additions:

        return output(

            "needs_clarification",

            "unresolved_temporal_difference"

        )



    punctuation = "?" if translated.rstrip().endswith("?") else "."



    candidate = (

        translated.rstrip().rstrip(".?!")

        + " "

        + " ".join(additions)

        + punctuation

    )



    verified = extract_temporal_constraints(

        candidate, reference

    )



    if (

        verified["status"] != "parsed"

        or any(

            source[k] != verified[k]

            for k in fields

        )

    ):

        return output(

            "needs_clarification",

            "restoration_verification_failed"

        )



    consistency = check_translation(

        original, candidate, "fr", "en"

    )



    if not consistency["consistent"]:

        return output(

            "needs_clarification",

            "restored_translation_inconsistent"

        )



    return output(

        "restored",

        text=candidate,

        corrections=additions

    )





# Controlled terminology correction for explicit chest CT requests.

_normalize_terminology_base = normalize_translated_terminology



def normalize_translated_terminology(original, translated):

    translated, corrections = _normalize_terminology_base(

        original, translated

    )



    source = extract_entities(original, "fr")

    target = extract_entities(translated, "en")



    if (

        source["modality"] == ["ct"]

        and not target["modality"]

        and source["anatomy"] == target["anatomy"] == ["chest"]

        and source["laterality"] == target["laterality"]

        and not source["negation"]

        and not target["negation"]

        and not source["sensitive"]

        and not target["sensitive"]

        and re.search(r"\bscanner thoracique\b", normalize(original))

        and not re.search(

            r"\b(?:et|ou|mais|and|or|but)\b",

            original + " " + translated,

            re.I

        )

        and len(re.findall(r"\bscan\b", translated, re.I)) == 1

        and re.search(r"\bchest scan\b", translated, re.I)

    ):

        translated = re.sub(

            r"\bchest scan\b",

            "chest CT scan",

            translated,

            count=1,

            flags=re.I

        )

        corrections.append("explicit_chest_ct_restoration")



    return translated, corrections





# Do not append dates to unresolved relative date expressions.

_restore_temporal_base = restore_temporal_translation



def restore_temporal_translation(original, translated, reference=None):

    if re.search(

        r"\b(?:the next day|the following day|the day after)\b(?!\s+tomorrow\b)",

        translated,

        re.I

    ):

        return {

            "status": "needs_clarification",

            "reason": "ambiguous_relative_date",

            "translated": translated,

            "corrections": [],

            "booking_authorized": False,

            "automatic_action_allowed": False,

        }



    return _restore_temporal_base(

        original, translated, reference

    )





# Extended bilingual medical vocabulary.

CONCEPTS["anatomy"].update({

    "lung": {

        "fr": r"\b(?:poumons?|pulmonaires?)\b",

        "en": r"\b(?:lungs?|pulmonary)\b",

    },

    "heart": {

        "fr": r"\b(?:coeur|cardiaques?)\b",

        "en": r"\b(?:heart|cardiac)\b",

    },

    "urinary_tract": {

        "fr": r"\b(?:voies urinaires|appareil urinaire|tractus urinaire)\b",

        "en": r"\b(?:urinary tract|urinary system)\b",

    },

    "coronary": {

        "fr": r"\b(?:arteres )?coronaires?\b",

        "en": r"\b(?:coronary arteries|coronary artery|coronary)\b",

    },

    "kidney": {

        "fr": r"\b(?:reins?|renale?|renaux)\b",

        "en": r"\b(?:kidneys?|renal)\b",

    },

    "pelvis": {

        "fr": r"\b(?:bassin|pelvis|pelvien|pelvienne)\b",

        "en": r"\b(?:pelvis|pelvic)\b",

    },

    "spine": {

        "fr": r"\b(?:rachis|colonne vertebrale)\b",

        "en": r"\b(?:spine|spinal column)\b",

    },

})



CONCEPTS["anatomy"]["heart"]["fr"] = (

    r"\b(?:coeur|c\u0153ur|cardiaques?)\b"

)



# Controlled EN -> FR examination terminology.

# Preserve all surrounding words, including dates and negation.

EXAM_TERMINOLOGY_EN_FR = (

    (r"\bct scan of my chest\b", "scanner thoracique"),

    (r"\bthoracic ct scan\b", "scanner thoracique"),

    (r"\bct scan of the thorax\b", "scanner thoracique"),

    (r"\bchest x[- ]ray\b", "radiographie thoracique"),

    (r"\bchest ct scan\b", "scanner thoracique"),

    (r"\bcardiac ultrasound\b", "echographie cardiaque"),

    (r"\bct scan of the chest\b", "scanner thoracique"),

    (r"\bx[- ]ray of the chest\b", "radiographie thoracique"),

)



def controlled_exam_translation(text):



    # Full administrative requests only.

    # Complex requests remain on the existing translation path.

    match = re.fullmatch(

        r"(?:i want to book|i would like to book|i need|i want|i would like)"

        r"\s+(?:a|an)\s+(.+?)[.]?",

        normalize(text)

    )



    if not match:

        return None



    exam = match.group(1)



    for pattern, french in EXAM_TERMINOLOGY_EN_FR:

        if re.fullmatch(pattern, exam):

            candidate = "Je voudrais un rendez-vous pour " + french



            if check_translation(

                text, candidate, "en", "fr"

            )["consistent"]:

                return candidate



    return None





# Controlled French administrative examination requests.

EXAM_TERMINOLOGY_FR_EN = (

    (r"radiographie pulmonaire", "pulmonary X-ray"),

    (r"radiographie thoracique", "chest X-ray"),

    (r"scanner thoracique", "chest CT scan"),

    (r"echographie cardiaque", "cardiac ultrasound"),

    (r"echo cardiaque", "cardiac ultrasound"),

    (r"scanner des voies urinaires", "CT scan of the urinary tract"),

    (r"scanner des coronaires", "CT scan of the coronary arteries"),

)



def _controlled_french_translation_previous(text):



    normalized = normalize(text).rstrip(".")



    for french, english in EXAM_TERMINOLOGY_FR_EN:



        patterns = (

            r"(?:je voudrais faire|je souhaite faire|"

            r"je veux faire|je voudrais|je veux)"

            r"\s+(?:un|une)\s+" + french,



            french + r",?\s+je cherche un rendez vous",



            r"je voudrais un rendez vous pour "

            r"(?:un |une )?" + french,

        )



        if any(re.fullmatch(p, normalized) for p in patterns):



            candidate = "I want to book a " + english



            if check_translation(

                text, candidate, "fr", "en"

            )["consistent"]:

                return candidate



    return None





_normalize_glossary_base = normalize_translated_terminology



def normalize_translated_terminology(original, translated):



    controlled = controlled_french_translation(original)



    if controlled is not None:

        return controlled, ["controlled_bilingual_glossary"]



    return _normalize_glossary_base(original, translated)




def _controlled_french_translation_11255_previous(original):
    import re
    import unicodedata

    if not isinstance(original, str):
        return None

    normalized = unicodedata.normalize(
        "NFKD", original.casefold()
    )

    normalized = "".join(
        char for char in normalized
        if not unicodedata.combining(char)
    )

    normalized = re.sub(
        r"\s+", " ", normalized
    ).strip().rstrip(".!").strip()

    prefix = (
        r"je (?:voudrais|souhaite|veux) "
        r"(?:prendre rendez-vous pour|"
        r"prendre rendez vous pour|faire|passer)"
    )

    patterns = [
        (
            prefix + r" un scanner (?:thoracique|du thorax)",
            "I would like to book a chest CT scan"
        ),
        (
            prefix + r" une echographie (?:abdominale|de l'abdomen)",
            "I would like to book an abdominal ultrasound"
        ),
        (
            prefix + r" un scanner",
            "I would like to have a CT scan"
        )
    ]

    for pattern, english in patterns:

        if re.fullmatch(pattern, normalized):
            return english

    return _controlled_french_translation_previous(original)

def controlled_french_translation(original):
    import re
    import unicodedata

    if not isinstance(original, str):
        return None

    value = "".join(
        c for c in unicodedata.normalize(
            "NFKD", original.casefold()
        )
        if not unicodedata.combining(c)
    )

    value = value.replace("\u2019", "'")
    value = " ".join(value.split()).strip(" .!")

    prefix = (
        r"(?:(?:bonjour|bonsoir)[, ]+)?"
        r"(?:je voudrais|je souhaite|je veux|"
        r"j'aimerais|je dois) "
        r"(?:(?:prendre|reserver) "
        r"(?:un )?rendez[- ]vous pour |"
        r"faire |passer )?"
    )

    mappings = {
        "une echographie abdominale":
            "I would like to book an abdominal ultrasound",
        "une echographie de l'abdomen":
            "I would like to book an abdominal ultrasound",
        "une echographie du ventre":
            "I would like to book an abdominal ultrasound",
        "un scanner thoracique":
            "I would like to book a chest CT scan",
        "un scanner du thorax":
            "I would like to book a chest CT scan"
    }

    for french, english in mappings.items():
        if re.fullmatch(
            prefix + re.escape(french)
            + r"(?: s'il vous plait)?",
            value
        ):
            return english

    return _controlled_french_translation_11255_previous(
        original
    )
