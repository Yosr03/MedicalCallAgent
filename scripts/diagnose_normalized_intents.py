import ast
import time
import hashlib

from pathlib import Path
from collections import Counter

from src.multilingual.language_detector import LanguageDetector
from src.multilingual.translator import MedicalTranslator
from src.multilingual.safe_arabizi_translator import SafeArabiziTranslator
from src.ivr.safe_multi_intent_classifier import SafeMultiIntentClassifier
from src.safety.multilingual_emergency import detect_multilingual_emergency


# Reutiliser exactement les 24 phrases precedentes
# sans executer l'ancien script.

previous_script = Path(
    "scripts/diagnose_multilingual_intents.py"
)

tree = ast.parse(
    previous_script.read_text(encoding="utf-8-sig")
)

cases = None

for node in tree.body:
    if isinstance(node, ast.Assign):
        if any(
            isinstance(target, ast.Name)
            and target.id == "cases"
            for target in node.targets
        ):
            cases = ast.literal_eval(node.value)
            break

assert cases is not None
assert len(cases) == 24

router_path = Path(
    "src/orchestration/exam_conversation_router_v3.py"
)

hash_before = hashlib.sha256(
    router_path.read_bytes()
).hexdigest()

print("\n=== CHARGEMENT DES MODELES ===")

start_loading = time.perf_counter()

detector = LanguageDetector()
translator = MedicalTranslator()
arabizi = SafeArabiziTranslator()
classifier = SafeMultiIntentClassifier()

print(
    "Chargement initial :",
    round(time.perf_counter() - start_loading, 3),
    "secondes"
)

expected_languages = {
    "FR": "fr",
    "EN": "en",
    "TN": "arabizi",
}

totals = Counter()
language_scores = Counter()
intent_scores = Counter()
candidate_scores = Counter()
blocked = Counter()
latencies = []

print("\n=== DIAGNOSTIC AVEC NORMALISATION ===")

for index, (lang, text, expected) in enumerate(cases, 1):

    start = time.perf_counter()
    totals[lang] += 1

    print("\n" + "=" * 60)
    print(f"TEST {index} [{lang}]")
    print("Original :", text)
    print("Intentions attendues :", sorted(expected))

    emergency = detect_multilingual_emergency(text)

    if emergency["emergency_detected"]:
        print("SECURITE : urgence detectee.")
        blocked[lang] += 1
        continue

    detection = detector.predict(text)
    detected = detection["language"]

    language_ok = detected == expected_languages[lang]

    if language_ok:
        language_scores[lang] += 1

    print("Langue detectee :", detected)
    print(
        "Confiance langue :",
        round(detection["confidence"] * 100, 2),
        "%"
    )
    print(
        "Detection correcte :",
        "OUI" if language_ok else "NON"
    )

    if detected == "arabizi":
        translation = arabizi.translate(text)

    elif detected in {"fr", "en"}:
        translation = translator.translate_to_english(
            text,
            detected
        )

    else:
        print("Langue non prise en charge.")
        blocked[lang] += 1
        continue

    translated = translation.get("translated")
    translation_status = translation.get("status")

    print("Statut traduction :", translation_status)
    print("Traduction :", translated)
    print("Motif :", translation.get("reason"))

    if "similarity" in translation:
        print(
            "Similarite Arabizi :",
            translation["similarity"]
        )

    if (
        not translated
        or translation_status not in {
            "translated",
            "unchanged",
            "candidate_only",
        }
    ):
        print("RESULTAT : clarification ou transfert requis.")
        blocked[lang] += 1
        continue

    # Deuxieme controle de securite apres traduction.

    translated_emergency = detect_multilingual_emergency(
        translated
    )

    if translated_emergency["emergency_detected"]:
        print("SECURITE : urgence detectee apres traduction.")
        blocked[lang] += 1
        continue

    result = classifier.predict(translated)

    actual = set(result.get("intents", []))
    success = actual == expected

    is_candidate = translation_status == "candidate_only"

    if success:
        if is_candidate:
            candidate_scores[lang] += 1
        else:
            intent_scores[lang] += 1

    elapsed = time.perf_counter() - start
    latencies.append(elapsed)

    print("Prediction brute :", result.get("raw_intents"))
    print("Prediction securisee :", sorted(actual))
    print("Statut classification :", result.get("status"))

    assert result.get("automatic_action_allowed") is False

    if is_candidate:
        print("ATTENTION : traduction candidate uniquement.")

    print("RESULTAT :", "OK" if success else "ECART")
    print("Temps de traitement :", round(elapsed, 3), "s")
    print("Action automatique : INTERDITE")


print("\n=== BILAN DETECTION DE LANGUE ===")

for lang in ["FR", "EN", "TN"]:
    print(
        f"{lang} : {language_scores[lang]}/{totals[lang]}"
    )


print("\n=== BILAN CLASSIFICATION APRES TRADUCTION ===")

for lang in ["FR", "EN", "TN"]:
    total = totals[lang]
    correct = intent_scores[lang]
    candidates = candidate_scores[lang]

    print(f"\nLangue : {lang}")
    print(f"Correspondances hors candidates : {correct}/{total}")
    print(f"Correspondances candidates : {candidates}/{total}")
    print(f"Demandes bloquees : {blocked[lang]}/{total}")


print("\n=== COMPARAISON AVANT / APRES ===")

baseline = {
    "FR": 1,
    "EN": 8,
    "TN": 0,
}

for lang in ["FR", "EN", "TN"]:
    total = totals[lang]

    after = (
        intent_scores[lang]
        + candidate_scores[lang]
    )

    print(
        f"{lang} : "
        f"{baseline[lang]}/{total} -> "
        f"{after}/{total} "
        "(candidates incluses)"
    )

if latencies:
    print("\n=== LATENCE TEXTUELLE ===")
    print("Tours mesures :", len(latencies))
    print(
        "Temps moyen :",
        round(sum(latencies) / len(latencies), 3),
        "s"
    )
    print(
        "Temps maximal :",
        round(max(latencies), 3),
        "s"
    )

hash_after = hashlib.sha256(
    router_path.read_bytes()
).hexdigest()

assert hash_before == hash_after

print("\nIntegrite du routeur V3 : OK")
print("AUCUN MODELE REENTRAINE.")
print("AUCUNE RESERVATION EFFECTUEE.")
print("AUCUN TEST VOCAL EFFECTUE.")
