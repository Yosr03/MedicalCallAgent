
import pandas as pd
import re
import unicodedata
from pathlib import Path
from rapidfuzz import fuzz
from src.exam_matching.catalogue_cache import get_catalogue

ROOT = Path(__file__).resolve().parents[2]
CATALOGUE = ROOT / "data" / "exams" / "catalogue_examens.csv"

MODALITIES = {
    "IRM": ["irm", "imagerie par resonance magnetique"],
    "Scanner": ["scanner", "tomodensitometrie", "t dm"],
    "Radio": ["radio", "radiographie"],
    "Échographie": ["echographie", "echo"],
    "Mammographie": ["mammographie", "mammo"],
}

REGIONS = {'Genou': ['genou', 'genoux'], 'Cerveau': ['cerveau', 'cerebral', 'cerebrale', 'tete'], 'Colonne lombaire': ['lombaire', 'lombaires', 'bas du dos'], 'Thorax': ['thorax', 'thoracique', 'poumon', 'poumons', 'pulmonaire'], 'Abdomen': ['abdomen', 'abdominal', 'abdominale', 'ventre'], 'Thyroïde': ['thyroide', 'thyroidienne'], 'Seins': ['sein', 'seins', 'mammaire'], 'Épaule': ['epaule', 'epaules'], 'Coude': ['coude', 'coudes'], 'Poignet': ['poignet', 'poignets'], 'Main': ['main', 'mains'], 'Hanche': ['hanche', 'hanches'], 'Cheville': ['cheville', 'chevilles'], 'Pied': ['pied', 'pieds'], 'Bassin': ['bassin', 'pelvis', 'pelvien', 'pelvienne'], 'Colonne cervicale': ['cervicale', 'cervicales', 'rachis cervical'], 'Colonne dorsale': ['dorsale', 'dorsales', 'rachis dorsal'], 'Sinus': ['sinus'], 'Cou': ['cou', 'region du cou', 'parties molles du cou'], 'Reins': ['rein', 'reins', 'renal', 'renale'], 'Vessie': ['vessie', 'vesical', 'vesicale'], 'Prostate': ['prostate', 'prostatique'], 'Utérus': ['uterus', 'uterin', 'uterine'], 'Ovaires': ['ovaire', 'ovaires', 'ovarien', 'ovarienne'], 'Cœur': ['coeur', 'cardiaque', 'coronaires'], 'Vaisseaux': ['vaisseau', 'vaisseaux', 'vasculaire']}


EXTRA_MODALITY_ALIASES = {'IRM': ['angio irm', 'angio-irm', 'arthro irm', 'bili irm', 'bili-irm'], 'Scanner': ['angioscanner', 'arthroscanner', 'uroscanner', 'coroscanner', 'score calcique'], 'Échographie': ['echocardiographie', 'doppler', 'echographie']}
EXTRA_REGION_ALIASES = {'Cerveau': ['hypophysaire', 'hypophyse', 'orbites', 'rochers', 'conduits auditifs internes'], 'Abdomen': ['hepatique', 'foie', 'biliaire', 'pancreatique', 'pancreas', 'surrenales', 'vesicule biliaire'], 'Bassin': ['abdomino pelvien', 'sacro iliaques'], 'Utérus': ['endometriose', 'endovaginale', 'sus pubienne'], 'Ovaires': ['folliculaire'], 'Cœur': ['echocardiographie', 'coroscanner', 'coronaire', 'score calcique'], 'Vaisseaux': ['angioscanner', 'angio irm', 'doppler veineux', 'doppler arteriel', 'troncs supra aortiques', 'aorte'], 'Épaule': ['coiffe des rotateurs'], 'Genou': ['rotule', 'rotulien'], 'Cheville': ['tendon d achille'], 'Poignet': ['canal carpien'], 'Cou': ['glandes salivaires'], 'Colonne dorsale': ['scanner dorsal', 'rachis entier'], 'Colonne cervicale': ['scanner cervical']}

for _key, _aliases in EXTRA_MODALITY_ALIASES.items():
    MODALITIES[_key].extend(_aliases)

for _key, _aliases in EXTRA_REGION_ALIASES.items():
    REGIONS[_key].extend(_aliases)


IMPLICIT_REGIONS = {
    "Mammographie": "Seins",
}

LATERALITIES = {
    "Droite": ["droit", "droite"],
    "Gauche": ["gauche"],
    "Bilatérale": ["bilateral", "bilaterale", "deux cotes"],
}


def detect_laterality(text):
    text = normalize(text)
    detected = []

    for laterality, keywords in LATERALITIES.items():
        for keyword in keywords:
            keyword = normalize(keyword)
            pattern = r"\b" + re.escape(keyword) + r"\b"

            if re.search(pattern, text):
                detected.append(laterality)
                break

    return detected



def normalize(text):
    text = unicodedata.normalize("NFKD", str(text).lower())
    text = "".join(
        c for c in text if not unicodedata.combining(c)
    )
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def detect_modality(text):
    text = normalize(text)

    detected = []

    for modality, keywords in MODALITIES.items():
        for keyword in keywords:
            keyword = normalize(keyword)
            pattern = r"\b" + re.escape(keyword) + r"\b"

            if re.search(pattern, text):
                detected.append(modality)
                break

    return detected


def detect_region(text):
    text = normalize(text)
    detected = []

    for region, keywords in REGIONS.items():
        for keyword in keywords:
            keyword = normalize(keyword)
            pattern = r"\b" + re.escape(keyword) + r"\b"

            if re.search(pattern, text):
                detected.append(region)
                break

    return detected




def exact_catalogue_match(patient_text, df):
    """
    Recherche uniquement une correspondance exacte
    avec le nom officiel d'un examen.
    Ne prend aucune decision de reservation.
    """
    normalized_text = normalize(patient_text)

    matches = df[
        df["exam_name"].apply(
            lambda name: normalize(name) == normalized_text
        )
    ]

    if len(matches) != 1:
        return None

    exam = matches.iloc[0]

    detected_sides = detect_laterality(patient_text)

    return {
        "status": "candidates_only",
        "modality": exam["modality"],
        "region": exam["region"],
        "laterality": (
            detected_sides[0]
            if len(detected_sides) == 1 else None
        ),
        "candidates": [{
            "exam_id": exam["exam_id"],
            "exam_name": exam["exam_name"],
            "score": 100.0,
        }],
    }



def find_explicit_exam_in_phrase(patient_text, df):
    """
    Reconnaissance des noms officiels explicitement
    mentionnes dans une phrase de patient.
    """
    normalized_patient = normalize(patient_text)
    matches = []

    for _, exam in df.iterrows():
        normalized_name = normalize(exam["exam_name"])

        if not normalized_name:
            continue

        # Evite les problemes d'echappement regex.
        padded_patient = " " + normalized_patient + " "
        padded_name = " " + normalized_name + " "

        if padded_name in padded_patient:
            matches.append((len(normalized_name), exam))

    if not matches:
        return None

    matches.sort(key=lambda item: item[0], reverse=True)

    best_length = matches[0][0]
    best = [
        exam for length, exam in matches
        if length == best_length
    ]

    if len(best) != 1:
        return None

    exam = best[0]
    lateralities = detect_laterality(patient_text)

    if len(lateralities) > 1:
        return None

    return {
        "status": "candidates_only",
        "modality": exam["modality"],
        "region": exam["region"],
        "laterality": lateralities[0] if lateralities else None,
        "candidates": [{
            "exam_id": exam["exam_id"],
            "exam_name": exam["exam_name"],
            "score": 100.0,
        }],
    }




def has_multiple_exam_requests(text):
    """Detecte les demandes explicites de plusieurs examens."""
    normalized = normalize(text)

    # Un second examen peut etre mentionne sans nom precis.
    vague_second_exam = (
        "et un autre examen",
        "et une autre radio",
        "et une autre irm",
        "et un autre scanner",
        "ainsi qu un autre examen",
        "mais aussi un autre examen",
    )

    if any(expression in normalized for expression in vague_second_exam):
        return True

    modalities = (
        "irm", "scanner", "radio", "radiographie",
        "echographie", "mammographie",
        "angioscanner", "uroscanner", "coroscanner"
    )

    connectors = ("et", "mais aussi", "ainsi que", "et aussi")
    words = normalized.split()

    positions = [
        i for i, word in enumerate(words)
        if word in modalities
    ]

    if len(positions) < 2:
        return False

    for first, second in zip(positions, positions[1:]):
        between = " ".join(words[first + 1:second])

        if any(
            connector in (" " + between + " ")
            for connector in connectors
        ):
            return True

    return False



def suggest_compound_exam(patient_text):
    """Suggestion lexicale, sans autorisation de reservation."""
    text = normalize(patient_text)

    patterns = {
        "EX108": [
            r"\bscanner\b.*\barteres? pulmonaires?\b",
            r"\barteres? pulmonaires?\b.*\bscanner\b",
            r"\bangioscanner\b.*\bpoumons?\b",
        ],
        "EX115": [
            r"\bscanner\b.*\bvoies? urinaires?\b",
            r"\bscanner\b.*\burinaire\b",
        ],
    }

    detected = []

    for exam_id, expressions in patterns.items():
        if any(re.search(p, text) for p in expressions):
            detected.append(exam_id)

    return detected[0] if len(detected) == 1 else None



def filter_thyroid_protocol(patient_text, df):
    """Lexical protocol filter, not a medical recommendation."""
    text = normalize(patient_text)

    if detect_modality(text) != ["\u00c9chographie"]:
        return df, None

    if detect_region(text) != ["Thyro\u00efde"]:
        return df, None

    if detect_laterality(text):
        return df, None

    # Never resolve a request containing uncertainty,
    # opposition or contradictory protocol instructions.
    if re.search(
        r"\b(?:ou|peut etre|finalement|plutot|"
        r"pas sur|pas sure|je crois|je pense)\b",
        text
    ):
        return df, "Protocole thyroidien a clarifier"

    negative = list(re.finditer(
        r"\b(?:sans|pas de|non)\s+doppler\b",
        text
    ))

    remaining = re.sub(
        r"\b(?:sans|pas de|non)\s+doppler\b",
        " ",
        text
    )

    positive = bool(re.search(r"\bdoppler\b", remaining))

    if negative and positive:
        return df, "Protocoles Doppler contradictoires"

    if re.search(
        r"\b(?:pas|ne|non|sans)\b",
        remaining
    ):
        return df, "Demande thyroidienne a clarifier"

    if re.search(
        r"\b(?:biopsie|ponction|elastographie|"
        r"injection|contraste)\b",
        text
    ):
        return df, "Protocole thyroidien non confirme"

    thyroid = df[
        (df["modality"] == "\u00c9chographie")
        & (df["region"] == "Thyro\u00efde")
    ]

    if thyroid.empty:
        return df, None

    doppler_mask = thyroid["exam_name"].apply(
        lambda name: bool(
            re.search(r"\bdoppler\b", normalize(name))
        )
    )

    selected = thyroid[
        doppler_mask if positive else ~doppler_mask
    ]

    if selected.empty:
        return df, "Protocole absent du catalogue"

    return selected, None


def recognize_exam(patient_text):
    if has_multiple_exam_requests(patient_text):
        return {
            "status": "clarification",
            "reason": "Plusieurs examens demandes",
            "candidates": [],
        }

    df = get_catalogue()

    df, protocol_error = filter_thyroid_protocol(
        patient_text, df
    )

    if protocol_error is not None:
        return {
            "status": "clarification",
            "reason": protocol_error,
            "candidates": [],
        }

    suggested_id = suggest_compound_exam(patient_text)

    if suggested_id is not None:
        rows = df[df["exam_id"] == suggested_id]

        if not rows.empty:
            exam = rows.iloc[0]
            return {
                "status": "candidates_only",
                "modality": exam["modality"],
                "region": exam["region"],
                "laterality": None,
                "candidates": [{
                    "exam_id": exam["exam_id"],
                    "exam_name": exam["exam_name"],
                    "score": 100.0,
                }],
                "suggestion_only": True,
            }

    exact = exact_catalogue_match(patient_text, df)
    if exact is not None:
        return exact

    explicit = find_explicit_exam_in_phrase(patient_text, df)
    if explicit is not None:
        detected_modalities = detect_modality(patient_text)
        detected_regions = detect_region(patient_text)
        detected_lateralities = detect_laterality(patient_text)

        # Ne pas selectionner automatiquement un examen
        # si plusieurs modalites ou lateralites apparaissent.
        if len(detected_modalities) > 1:
            return {
                "status": "clarification",
                "reason": "Plusieurs modalites detectees",
                "candidates": [],
            }

        if len(detected_lateralities) > 1:
            return {
                "status": "clarification",
                "reason": "Plusieurs lateralites detectees",
                "candidates": [],
            }

        # Un protocole specialise peut contenir
        # plusieurs references anatomiques.
        # La recherche explicite a deja identifie
        # un seul nom officiel complet.
        return explicit

    detected_modalities = detect_modality(patient_text)

    
    if len(detected_modalities) == 0:
        return {
            "status": "clarification",
            "reason": "Modalité non précisée",
            "modality": None,
            "candidates": [],
        }

    if len(detected_modalities) > 1:
        return {
            "status": "clarification",
            "reason": "Plusieurs modalités détectées",
            "modality": None,
            "modalities": detected_modalities,
            "candidates": [],
        }

    if len(detected_modalities) == 1:
        df = df[
            df["modality"] == detected_modalities[0]
        ]


    detected_regions = detect_region(patient_text)
    detected_lateralities = detect_laterality(patient_text)


    if len(detected_regions) == 0:
        implicit_region = IMPLICIT_REGIONS.get(
            detected_modalities[0]
        )

        if implicit_region:
            detected_regions = [implicit_region]


    if len(detected_regions) == 0:
        return {
            "status": "clarification",
            "reason": "Région anatomique non précisée",
            "modality": detected_modalities[0],
            "regions": [],
            "candidates": [],
        }


    if len(detected_regions) > 1:
        return {
            "status": "clarification",
            "reason": "Plusieurs régions anatomiques détectées",
            "modality": detected_modalities[0],
            "regions": detected_regions,
            "candidates": [],
        }

    if len(detected_regions) == 1:
        df = df[
            df["region"] == detected_regions[0]
        ]
    

    if len(detected_lateralities) > 1:
        return {
            "status": "clarification",
            "reason": "Plusieurs latéralités détectées",
            "modality": detected_modalities[0],
            "regions": detected_regions,
            "lateralities": detected_lateralities,
            "candidates": [],
        }


    if df.empty:
        return {
            "status": "clarification",
            "reason": "Aucun examen correspondant dans le catalogue",
            "modality": detected_modalities[0],
            "regions": detected_regions,
            "candidates": [],
        }

    
    results = []

    for _, exam in df.iterrows():
        names = [exam["exam_name"]]
        names += str(exam["keywords"]).split("|")

        normalized_patient = normalize(patient_text)
        normalized_exam = normalize(exam["exam_name"])

        score = max(
            fuzz.partial_ratio(
                normalized_patient,
                normalize(name)
            )
            for name in names
        )

        # Bonus de classement uniquement.
        # Les controles de decision restent inchanges.
        if (
            normalized_exam
            and re.search(
                r"\b" + re.escape(normalized_exam) + r"\b",
                normalized_patient
            )
        ):
            score += 20

        # Priorite aux precisions anatomiques explicites.
        if (
            normalized_exam.endswith("droit")
            and re.search(r"\bdroit\b", normalized_patient)
        ):
            score += 10

        if (
            normalized_exam.endswith("gauche")
            and re.search(r"\bgauche\b", normalized_patient)
        ):
            score += 10

        results.append({
            "exam_id": exam["exam_id"],
            "exam_name": exam["exam_name"],
            "score": round(score, 1),
        })

    results.sort(
        key=lambda x: x["score"],
        reverse=True
    )

    
    return {
        "status": "candidates_only",
        "modality": detected_modalities[0],
        "region": detected_regions[0],
        "laterality": (
            detected_lateralities[0]
            if detected_lateralities else None
        ),
        "candidates": results,
    }



if __name__ == "__main__":
    phrase = input("Demande du patient : ")

    result = recognize_exam(phrase)

    print("\nModalité :", result.get("modality"))
    print("Statut :", result["status"])

    print("\nExamens candidats :")
    for exam in result["candidates"]:
        print(exam)
