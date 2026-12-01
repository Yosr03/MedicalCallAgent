import csv
from pathlib import Path
from collections import Counter

rows = {
    "fr": [
        "Bonjour je voudrais prendre un rendez-vous",
        "Je souhaite réserver une IRM du genou",
        "Est-ce possible de faire un scanner demain",
        "Je veux une radiographie du thorax",
        "Je voudrais une échographie abdominale",
        "Avez-vous un créneau lundi matin",
        "Je cherche un rendez-vous pour une mammographie",
        "Je voudrais faire une IRM cérébrale",
        "Pouvez-vous me proposer une date",
        "Je souhaite réserver un examen médical",
        "Je voudrais annuler mon rendez-vous",
        "Je veux modifier la date de mon examen",
        "Est-ce que je peux reporter mon scanner",
        "J'ai déjà un rendez-vous chez vous",
        "Je voudrais vérifier mon rendez-vous",
        "À quelle heure ouvrez-vous",
        "Où se trouve votre centre",
        "Est-ce que vous travaillez le dimanche",
        "Quels documents dois-je apporter",
        "Quels examens proposez-vous",
        "Est-ce que je dois venir à jeun",
        "Je voudrais parler à une secrétaire",
        "Pouvez-vous me transférer à un agent",
        "Je souhaite parler à une personne",
        "J'ai une question concernant mon examen",
        "J'ai une douleur très forte dans la poitrine",
        "Je n'arrive plus à respirer",
        "Je viens de perdre connaissance",
        "J'ai un saignement important",
        "Je ne peux plus bouger mon bras"
    ],
    "en": [
        "Hello I would like to book an appointment",
        "I need an MRI scan of my knee",
        "Can I schedule a CT scan tomorrow",
        "I would like a chest X ray",
        "I need an abdominal ultrasound",
        "Do you have an appointment on Monday morning",
        "I want to book a mammogram",
        "I would like to schedule a brain MRI",
        "Can you suggest an available date",
        "I need to book a medical imaging examination",
        "I would like to cancel my appointment",
        "I want to change the date of my scan",
        "Can I reschedule my CT scan",
        "I already have an appointment with you",
        "I want to check my appointment",
        "What time do you open",
        "Where is your imaging center located",
        "Are you open on Sundays",
        "Which documents should I bring",
        "What examinations do you offer",
        "Do I need to fast before the examination",
        "I would like to speak to a secretary",
        "Can you transfer me to a human agent",
        "I need to talk to a real person",
        "I have a question about my examination",
        "I have severe chest pain",
        "I cannot breathe properly",
        "I have just fainted",
        "I am bleeding heavily",
        "I suddenly cannot move my arm"
    ],
    "arabizi": [
        "Aslema nheb nekhou rendez vous",
        "Nheb naamel IRM lel rokba",
        "Najem naamel scanner ghodwa",
        "Nheb naamel radio lel sadr",
        "Nheb echographie lel batn",
        "Fama rendez vous nhar lethnin sbeh",
        "Nheb nekhou rendez vous mammographie",
        "Nheb naamel IRM lel mokh",
        "Tnajmou taatiwni date disponible",
        "Nheb nahjez rendez vous lel examen",
        "Nheb nfassakh el rendez vous mte3i",
        "Nheb nbaddel date mtaa el scanner",
        "Najem n2akher el rendez vous",
        "3andi deja rendez vous aandkom",
        "Nheb net2aked mel rendez vous mte3i",
        "Wa9tech te7lou el centre",
        "Win mawjoud el centre mte3kom",
        "Tekhdmou nhar la7ad",
        "Chnowa el wara9 elli njibhom",
        "Chnowa les examens elli taamlouhom",
        "Lezemni nkoun sayem 9bal el examen",
        "Nheb nahki maa secretaire",
        "Tnajmou t7awluni lel agent",
        "Nheb nahki maa ensen moch robot",
        "3andi sou2el 3al examen mte3i",
        "3andi wji3a 9wiya fi sadri",
        "Ma3adech najem netnaffes",
        "Taya7t w f9adt el wa3y",
        "3andi nzif barcha",
        "Ma3adech najem n7arrek yeddi"
    ]
}

output = Path("data/annotations/language_detection_pilot.csv")
output.parent.mkdir(parents=True, exist_ok=True)

with output.open("w", encoding="utf-8-sig", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(["text", "language"])

    for language, sentences in rows.items():
        for sentence in sentences:
            writer.writerow([sentence, language])

counts = Counter({
    language: len(sentences)
    for language, sentences in rows.items()
})

print("=== DATASET MULTILINGUE CREE ===")
print("Fichier :", output)
print("Total :", sum(counts.values()), "phrases")

for language, count in counts.items():
    print(language, ":", count)

print("Doublons :", sum(len(v) for v in rows.values()) -
      len(set(s.lower() for v in rows.values() for s in v)))
