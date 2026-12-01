import csv
from pathlib import Path

pairs = [
    ("Nheb nekhou rendez-vous lel scanner.", "I want to book a CT scan appointment."),
    ("Nheb naamel IRM lel rokba.", "I want to have a knee MRI."),
    ("Nheb naamel radio lel sadr.", "I want to have a chest X-ray."),
    ("Nheb echographie lel batn.", "I want to have an abdominal ultrasound."),
    ("Fama rendez-vous ghodwa?", "Is there an appointment available tomorrow?"),
    ("Nheb nfassakh el rendez-vous mte3i.", "I want to cancel my appointment."),
    ("3andi rendez-vous w nheb nbaddlou.", "I have an appointment and want to reschedule it."),
    ("Najem n2akher el rendez-vous?", "Can I postpone my appointment?"),
    ("Mazelt ma jetnich confirmation.", "I have not received my confirmation yet."),
    ("Wa9tech te7lou el centre?", "What time does the center open?"),
    ("Win mawjoud el centre mte3kom?", "Where is your center located?"),
    ("Chnowa el wara9 elli njibhom?", "Which documents should I bring?"),
    ("Lezemni nkoun sayem 9bal el examen?", "Do I need to fast before the examination?"),
    ("Nheb nahki maa secretaire.", "I want to speak with a secretary."),
    ("Tnajmou t7awluni lel agent?", "Can you transfer me to a human agent?"),
    ("3andi wji3a 9wiya fi sadri.", "I have severe chest pain."),
    ("Ma3adech najem netnaffes.", "I cannot breathe anymore."),
    ("3andi nzif barcha.", "I am bleeding heavily."),
    ("Taya7t w f9adt el wa3y.", "I fell and lost consciousness."),
    ("Ma3adech najem n7arrek yeddi.", "I cannot move my arm anymore.")
]

output = Path("data/annotations/arabizi_english_pairs_pilot.csv")
output.parent.mkdir(parents=True, exist_ok=True)

with output.open("w", encoding="utf-8-sig", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(["arabizi", "english"])
    writer.writerows(pairs)

print("=== DATASET ARABIZI -> ANGLAIS ===")
print("Fichier :", output)
print("Nombre de paires :", len(pairs))
print("Doublons :", len(pairs) - len(set(source for source, _ in pairs)))

for source, target in pairs[:5]:
    print(f"\nARABIZI : {source}")
    print(f"ENGLISH : {target}")
