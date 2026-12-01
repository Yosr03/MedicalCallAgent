from pathlib import Path

path = Path("src/orchestration/exam_conversation_router_v3.py")
source = path.read_text(encoding="utf-8")

print("=== INSPECTION ROUTEUR V3 ===")
print("Fichier :", path)
print()

for number, line in enumerate(source.splitlines(), start=1):
    print(f"{number:03d} | {line}")

print()
print("=== VERIFICATION DES CONDITIONS ===")

checks = {
    "Nouvelle demande d'examen":
        "new_exam_requested" in source,

    "Detection du changement":
        'interruption["action"] == "change_exam"' in source,

    "Appel a l'adaptateur":
        "self.exam_adapter.process" in source,

    "Gestion de la lateralite":
        "self.clarifier.resolve" in source,
}

for name, present in checks.items():
    print(f"{name} : {'PRESENT' if present else 'ABSENT'}")

print()
print("INSPECTION TERMINEE.")
print("AUCUN FICHIER MODIFIE.")
