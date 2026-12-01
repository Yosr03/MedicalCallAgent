import joblib
from sklearn.metrics import classification_report, confusion_matrix

model = joblib.load("models/language_detection_baseline.joblib")

examples = {
    "fr": [
        "Bonsoir, je cherche une place pour un examen.",
        "Est-il possible de venir cet après-midi ?",
        "Je dois déplacer mon rendez-vous à vendredi.",
        "Mon médecin m'a prescrit une IRM.",
        "Vous êtes ouverts pendant les vacances ?",
        "Combien de temps dure une échographie ?",
        "J'aimerais connaître votre adresse exacte.",
        "Je n'ai pas encore reçu ma confirmation.",
        "Pourriez-vous me passer le secrétariat ?",
        "Je ressens une douleur soudaine."
    ],
    "en": [
        "Good evening, is there an available slot?",
        "My doctor requested a brain scan.",
        "Could you move my appointment to Friday?",
        "I need directions to your clinic.",
        "How long does an ultrasound take?",
        "I have not received my confirmation yet.",
        "Could I speak with the receptionist?",
        "Is the imaging department open today?",
        "I need an urgent medical examination.",
        "Please tell me what I should bring."
    ],
    "arabizi": [
        "Salem, fama blassa lel scanner?",
        "Nheb naaref wa9tech najm nji.",
        "El tbib 9alli naamel IRM.",
        "Najem nbaddel el maw3ed lel jom3a?",
        "Win nal9a el clinique?",
        "9addech to93od el echographie?",
        "Mazelt ma jetnich confirmation.",
        "Nheb nahki m3a el reception.",
        "Fama chkoun yekhdem elyoum?",
        "3andi wji3a barcha w nheb mousa3da."
    ]
}

texts = []
expected = []

for language, sentences in examples.items():
    for sentence in sentences:
        texts.append(sentence)
        expected.append(language)

predicted = model.predict(texts)

print("=== EVALUATION SUR 30 PHRASES INEDITES ===")
print(classification_report(
    expected,
    predicted,
    labels=["fr", "en", "arabizi"],
    zero_division=0
))

print("=== MATRICE DE CONFUSION ===")
print(confusion_matrix(
    expected,
    predicted,
    labels=["fr", "en", "arabizi"]
))

print("\n=== PREDICTIONS DETAILLEES ===")

for sentence, true_label, prediction in zip(
    texts, expected, predicted
):
    status = "OK" if true_label == prediction else "ERREUR"
    print(
        f"{status:6s} | "
        f"{true_label:8s} -> {prediction:8s} | "
        f"{sentence}"
    )
