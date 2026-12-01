import inspect
from src.exam_matching import decision

print("\n=== FONCTIONS UTILISEES PAR DECISION ===")

for name in [
    "detect_ambiguity",
    "clarification",
    "check_candidate_confusion",
    "validate_laterality",
]:
    func = getattr(decision, name, None)
    print("\n" + "=" * 60)
    print("FONCTION :", name)

    if func is None:
        print("Introuvable")
    else:
        print(inspect.getsource(func))

print("\n=== IMPORTS DU MODULE DECISION ===")
print(
    "\n".join(
        inspect.getsource(decision).splitlines()[:25]
    )
)
