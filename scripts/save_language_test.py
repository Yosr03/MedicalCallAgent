import csv
import runpy
from pathlib import Path

# Charger les exemples du script d'évaluation existant.
# Le script sera exécuté et affichera aussi son rapport.
namespace = runpy.run_path(
    "scripts/evaluate_language_baseline.py"
)

examples = namespace["examples"]

output = Path("data/annotations/language_detection_test.csv")
output.parent.mkdir(parents=True, exist_ok=True)

with output.open("w", encoding="utf-8-sig", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(["text", "language"])

    for language, sentences in examples.items():
        for sentence in sentences:
            writer.writerow([sentence, language])

print("\n=== JEU DE TEST ENREGISTRE ===")
print("Fichier :", output)
print("Nombre de phrases :", sum(map(len, examples.values())))
print("Ne pas utiliser ce fichier pour l'entraînement.")
