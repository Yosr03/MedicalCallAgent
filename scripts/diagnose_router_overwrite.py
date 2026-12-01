from pathlib import Path

router = Path("src/orchestration/exam_conversation_router_v3.py")
backup = Path("src/orchestration/exam_conversation_router_v3.py.bak")
creator = Path("scripts/create_exam_conversation_router_v3.py")

def inspect(path):
    print("\nFICHIER :", path)

    if not path.exists():
        print("ABSENT")
        return

    source = path.read_text(encoding="utf-8")

    checks = {
        "Detection nouvelle demande":
            "new_exam_requested" in source,
        "Motif de transfert":
            "handoff_reason" in source,
        "Transfert global":
            'interruption["action"] == "human_handoff"' in source,
    }

    for name, present in checks.items():
        print(name, ":", "OUI" if present else "NON")

    print("Taille :", len(source), "caracteres")

print("=== DIAGNOSTIC ECRASEMENT ROUTEUR V3 ===")

inspect(router)
inspect(backup)

print("\n=== SCRIPT DE CREATION ===")

if creator.exists():
    source = creator.read_text(encoding="utf-8")

    print(
        "Reecrit le routeur :",
        "exam_conversation_router_v3.py" in source
        and "write_text" in source
        or "exam_conversation_router_v3.py" in source
        and "Set-Content" in source
    )
else:
    print("Script absent")

print("\nDIAGNOSTIC TERMINE.")
print("AUCUN FICHIER MODIFIE.")
