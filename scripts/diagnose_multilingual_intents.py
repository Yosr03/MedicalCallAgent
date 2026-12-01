from collections import Counter
from pathlib import Path
import hashlib

from src.ivr.safe_multi_intent_classifier import SafeMultiIntentClassifier

router_path = Path(
    "src/orchestration/exam_conversation_router_v3.py"
)

hash_before = hashlib.sha256(
    router_path.read_bytes()
).hexdigest()

classifier = SafeMultiIntentClassifier()

print("\n=== DIAGNOSTIC MULTI-INTENTIONS ===")
print("Labels du modele :", classifier.labels)

cases = [
    # FRANCAIS
    ("FR", "Je souhaite prendre un rendez-vous pour une IRM cerebrale.",
     {"book_appointment"}),

    ("FR", "Quels sont vos horaires d'ouverture ?",
     {"ask_information"}),

    ("FR", "Je veux annuler mon rendez-vous.",
     {"cancel_appointment"}),

    ("FR", "Je souhaite reporter mon rendez-vous.",
     {"reschedule_appointment"}),

    ("FR", "Je veux parler a un agent humain.",
     {"human_transfer"}),

    ("FR", "Je veux prendre un rendez-vous pour une IRM et connaitre vos horaires.",
     {"book_appointment", "ask_information"}),

    # ANGLAIS
    ("EN", "I want to book a brain MRI appointment.",
     {"book_appointment"}),

    ("EN", "What are your opening hours?",
     {"ask_information"}),

    ("EN", "I want to cancel my appointment.",
     {"cancel_appointment"}),

    ("EN", "I want to reschedule my appointment.",
     {"reschedule_appointment"}),

    ("EN", "I want to speak to a human.",
     {"human_transfer"}),

    ("EN", "I want to book an MRI and know your opening hours.",
     {"book_appointment", "ask_information"}),

    # ARABIZI TUNISIEN
    ("TN", "Nheb ne5ou rendez-vous IRM.",
     {"book_appointment"}),

    ("TN", "Wa9tech t7ellou el centre ?",
     {"ask_information"}),

    ("TN", "Nheb nannuli rendez-vous mte3i.",
     {"cancel_appointment"}),

    ("TN", "Nheb nbadel rendez-vous mte3i.",
     {"reschedule_appointment"}),

    ("TN", "Nheb na7ki m3a ensen.",
     {"human_transfer"}),

    ("TN", "Nheb ne5ou rendez-vous IRM w na3ref wa9tech t7ellou.",
     {"book_appointment", "ask_information"}),

    # CAS COMPLEXES
    ("FR", "Je ne veux pas annuler mon rendez-vous, je veux le reporter.",
     {"reschedule_appointment"}),

    ("EN", "I don't want to cancel my appointment. I want to reschedule it.",
     {"reschedule_appointment"}),

    ("FR", "Je veux annuler mon ancien rendez-vous et prendre un nouveau rendez-vous.",
     {"cancel_appointment", "book_appointment"}),

    ("EN", "I want to cancel my old appointment and book a new one.",
     {"cancel_appointment", "book_appointment"}),

    ("FR", "Est-ce que le centre est ouvert le dimanche ?",
     {"ask_information"}),

    ("EN", "Do I need to fast before my MRI?",
     {"ask_information"}),
]

scores = Counter()
totals = Counter()

for index, (lang, text, expected) in enumerate(cases, 1):
    result = classifier.predict(text)

    actual = set(result.get("intents", []))
    success = actual == expected

    totals[lang] += 1

    if success:
        scores[lang] += 1

    print("\n" + "=" * 55)
    print(f"TEST {index} [{lang}]")
    print("Phrase :", text)
    print("Attendu :", sorted(expected))
    print("Prediction brute :", result.get("raw_intents"))
    print("Prediction securisee :", sorted(actual))
    print("Statut :", result.get("status"))
    print("Action automatique :", result.get("automatic_action_allowed"))
    print("Confirmation requise :", result.get("requires_confirmation"))
    print("RESULTAT :", "OK" if success else "ECART")

print("\n=== BILAN PAR LANGUE ===")

for lang in ["FR", "EN", "TN"]:
    total = totals[lang]
    passed = scores[lang]
    print(f"{lang} : {passed}/{total} ({100 * passed / total:.1f} %)")

print("\n=== BILAN GLOBAL ===")
print(f"Correspondances exactes : {sum(scores.values())}/{len(cases)}")

hash_after = hashlib.sha256(
    router_path.read_bytes()
).hexdigest()

assert hash_before == hash_after, "Le routeur V3 a ete modifie !"

print("Integrite du routeur V3 : OK")
print("AUCUNE RESERVATION EFFECTUEE.")
print("AUCUN MODELE REENTRAINE.")
