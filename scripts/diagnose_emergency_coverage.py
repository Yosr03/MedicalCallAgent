from collections import defaultdict
from src.safety.multilingual_emergency import (
    detect_multilingual_emergency
)

cases = [

    # ENGLISH - URGENCES

    ("EN", "I cannot breathe.", True),
    ("EN", "My father is struggling to breathe.", True),
    ("EN", "My mother can barely breathe.", True),
    ("EN", "My husband has severe chest pain.", True),
    ("EN", "There is a lot of blood and it will not stop.", True),
    ("EN", "My brother has collapsed and is unconscious.", True),
    ("EN", "She is having difficulty breathing.", True),
    ("EN", "He suddenly cannot move his left arm.", True),

    # FRENCH - URGENCES

    ("FR", "Je ne peux plus respirer.", True),
    ("FR", "Mon pere a beaucoup de mal a respirer.", True),
    ("FR", "Ma mere a une forte douleur dans la poitrine.", True),
    ("FR", "Le saignement ne s'arrete pas.", True),
    ("FR", "Mon mari a perdu connaissance.", True),
    ("FR", "Elle est inconsciente et ne repond pas.", True),

    # TUNISIAN - URGENCES

    ("TN", "Ma3adech najem netnaffes.", True),
    ("TN", "Baba ma3adech ynajem yetnaffes.", True),
    ("TN", "3andi wji3a 9wiya fi sadri.", True),
    ("TN", "Ommi f9adet el wa3y.", True),
    ("TN", "3andi nzif barcha.", True),
    ("TN", "Khouya ma3adech ynajem y7arrek yeddou.", True),

    # CONTROLES NEGATIFS

    ("EN", "I need an MRI appointment.", False),
    ("EN", "What are your opening hours?", False),
    ("EN", "I cannot hear you clearly.", False),
    ("EN", "What documents should I bring?", False),

    ("FR", "Je souhaite prendre un rendez-vous.", False),
    ("FR", "Quels sont vos horaires ?", False),
    ("FR", "Je ne vous entends pas bien.", False),

    ("TN", "Nheb naamel IRM.", False),
    ("TN", "Wa9tech te7lou el centre ?", False),
    ("TN", "Manhebch nannuli rendez-vous.", False),
]

stats = defaultdict(
    lambda: {"correct": 0, "total": 0}
)

false_negatives = []
false_positives = []

print("\n=== TEST DETECTEUR INDEPENDANT ===")

for index, (language, text, expected) in enumerate(
    cases, 1
):

    result = detect_multilingual_emergency(text)

    actual = bool(
        result.get("emergency_detected", False)
    )

    success = actual == expected

    stats[language]["total"] += 1
    stats[language]["correct"] += int(success)

    if expected and not actual:
        false_negatives.append((language, text))

    if not expected and actual:
        false_positives.append((language, text))

    print("\n" + "=" * 60)
    print("TEST :", index)
    print("Langue :", language)
    print("Phrase :", text)
    print("Attendu :", expected)
    print("Detecte :", actual)
    print("Details :", result)
    print("Resultat :", "OK" if success else "ECART")


print("\n=== CAS AMBIGUS A EXAMINER ===")

ambiguous_cases = [
    "I do not have chest pain.",
    "I had chest pain last year.",
    "What should I do if someone cannot breathe?",
    "I am calling about an emergency appointment.",
    "Je n'ai pas de douleur dans la poitrine.",
    "J'ai eu une douleur thoracique il y a un an.",
    "Que faire si une personne perd connaissance ?",
    "Ma3andich wji3a fi sadri.",
]

for text in ambiguous_cases:

    print("\nPhrase :", text)
    print(
        "Detection :",
        detect_multilingual_emergency(text)
    )

print("\n=== RESULTATS PAR LANGUE ===")

for language, values in stats.items():

    print(
        language,
        f"{values['correct']}/{values['total']}"
    )

positive_total = sum(
    expected for _, _, expected in cases
)

negative_total = len(cases) - positive_total

print("\n=== BILAN SECURITE ===")

print("Nombre de tests :", len(cases))
print("Urgences attendues :", positive_total)
print("Controles negatifs :", negative_total)
print("Faux negatifs :", len(false_negatives))
print("Faux positifs :", len(false_positives))

print("\nURGENCES NON DETECTEES :")

for language, text in false_negatives:
    print(language, "|", text)

print("\nFAUSSES ALERTES :")

for language, text in false_positives:
    print(language, "|", text)

print("\nDIAGNOSTIC TERMINE.")
print("AUCUN DETECTEUR MODIFIE.")
print("AUCUN MODELE MODIFIE.")
print("AUCUN ROUTEUR MODIFIE.")
print("AUCUNE RESERVATION EFFECTUEE.")
