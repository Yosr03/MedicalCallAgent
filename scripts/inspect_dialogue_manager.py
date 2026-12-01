import inspect

from src.orchestration.dialogue_manager import (
    DialogueManager,
    DialogueState
)

print("=== STRUCTURE DU DIALOGUE MANAGER ===")

print("\n=== DIALOGUE STATE ===")
print(inspect.getsource(DialogueState))

print("\n=== DIALOGUE MANAGER ===")
print(inspect.getsource(DialogueManager))

print("\n=== METHODES DISPONIBLES ===")

for name, member in inspect.getmembers(
    DialogueManager,
    predicate=inspect.isfunction
):
    if not name.startswith("__"):
        print(name, inspect.signature(member))

print("\n=== ETAT INITIAL ===")

manager = DialogueManager()

print("Stage :", manager.state.stage)
print("State :", manager.state)

print("\nInspection terminee.")
