import ast
import hashlib

from pathlib import Path

from src.ivr.safe_multi_intent_classifier import (
    SafeMultiIntentClassifier
)

from src.ivr.administrative_coherence import (
    apply_administrative_coherence
)


protected_paths = [

    Path("models/multi_intent_augmented.joblib"),

    Path("src/ivr/intent_safety.py"),

    Path("src/ivr/intent_safety_v2.py"),

    Path("src/ivr/safe_multi_intent_classifier.py"),

    Path("src/orchestration/exam_conversation_router_v3.py"),

    Path("data/appointments/appointments.db"),

]

protected = {

    path: hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

    for path in protected_paths

}


tree = ast.parse(

    Path(
        "scripts/diagnose_administrative_coherence.py"
    ).read_text(encoding="utf-8-sig")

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
assert len(cases) == 20

classifier = SafeMultiIntentClassifier()

before = 0
after = 0
regressions = []
errors = []

print("\n=== COMPARAISON AVANT / APRES ===")

for index, (text, expected) in enumerate(cases, 1):

    original = classifier.predict(text)

    corrected = apply_administrative_coherence(
        text,
        original
    )

    old_ok = (
        set(original["intents"])
        == set(expected)
    )

    new_ok = (
        set(corrected["intents"])
        == set(expected)
    )

    before += int(old_ok)
    after += int(new_ok)

    print("\n" + "=" * 65)

    print("TEST :", index)
    print("Patient :", text)
    print("Attendu :", expected)
    print("Avant :", original["intents"])
    print("Apres :", corrected["intents"])
    print("Statut avant :", original["status"])
    print("Statut apres :", corrected["status"])

    print(
        "Confirmation :",
        corrected["requires_confirmation"]
    )

    print(
        "Corrections :",
        corrected.get("coherence_corrections", [])
    )

    assert corrected["automatic_action_allowed"] is False

    if original["status"] == "emergency_handoff":

        assert corrected == original

    if "human_transfer" in original["intents"]:

        assert corrected == original

    if old_ok and not new_ok:

        regressions.append(index)

    if not new_ok:

        errors.append(index)

    print(
        "Resultat :",
        "OK" if new_ok else "ECART"
    )


print("\n=== CONTROLES SUPPLEMENTAIRES ===")

extra_cases = [

    (
        "I need an appointment for an ultrasound next Friday.",
        ["book_appointment"]
    ),

    (
        "Please remove my existing booking.",
        ["cancel_appointment"]
    ),

    (
        "Can you move my examination to another date?",
        ["reschedule_appointment"]
    ),

    (
        "I want to book a scan and know your opening hours.",
        ["book_appointment", "ask_information"]
    ),

    (
        "I only want to know the cost of an ultrasound.",
        ["ask_information"]
    ),

    (
        "Please do not reschedule my appointment.",
        []
    ),

    (
        "Thanks for your assistance.",
        []
    ),

    (
        "My mother can barely breathe.",
        ["emergency"]
    ),

]

extra_correct = 0

for text, expected in extra_cases:

    original = classifier.predict(text)

    result = apply_administrative_coherence(
        text,
        original
    )

    success = (
        set(result["intents"])
        == set(expected)
    )

    extra_correct += int(success)

    print(
        "OK" if success else "ECART",
        "|", text,
        "|", result["intents"]
    )

    assert result["automatic_action_allowed"] is False


print("\n=== CONTROLES DE PORTEE ET AMBIGUITE ===")

ambiguous_cases = [

    "What happens if I cancel my appointment?",

    "I have already cancelled my appointment.",

    "I don't want to cancel my first appointment but cancel my second appointment.",

    "I want to book a scan but not today.",

    "I only want to know the price, but please book an MRI too.",

]

for text in ambiguous_cases:

    original = classifier.predict(text)

    result = apply_administrative_coherence(
        text,
        original
    )

    print("\nPhrase :", text)
    print("Avant :", original["intents"])
    print("Apres :", result["intents"])
    print("Statut :", result["status"])

    assert result["automatic_action_allowed"] is False


print("\n=== BILAN ===")

print("Avant :", before, "/20")
print("Apres :", after, "/20")
print("Regressions :", regressions)
print("Ecarts restants :", errors)
print("Tests supplementaires :", extra_correct, "/8")

print("\n=== INTEGRITE ===")

for path, expected_hash in protected.items():

    assert hashlib.sha256(
        path.read_bytes()
    ).hexdigest() == expected_hash

    print("OK :", path)

print("\nMODULE DE COHERENCE CREE.")
print("MODULE NON CONNECTE AU CLASSIFICATEUR ACTIF.")
print("AUCUN MODELE MODIFIE.")
print("ROUTEUR V3 INCHANGE.")
print("BASE SQLITE INCHANGEE.")
print("AUCUNE RESERVATION EFFECTUEE.")

