from pathlib import Path
import ast

folder = Path("src/exam_matching")

print("=== MODULE EXAM MATCHING ===")

if not folder.exists():
    raise SystemExit("Dossier exam_matching introuvable.")

for path in sorted(folder.glob("*.py")):
    print(f"\n=== FICHIER : {path} ===")

    source = path.read_text(encoding="utf-8-sig")

    try:
        tree = ast.parse(source)
    except SyntaxError as error:
        print("Erreur de syntaxe :", error)
        continue

    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            args = [
                arg.arg
                for arg in node.args.args
            ]
            print("FONCTION :", node.name, args)

        elif isinstance(node, ast.ClassDef):
            print("CLASSE :", node.name)

            for method in node.body:
                if isinstance(method, ast.FunctionDef):
                    args = [
                        arg.arg
                        for arg in method.args.args
                    ]
                    print("  METHODE :", method.name, args)

print("\n=== SCRIPTS DE DEMONSTRATION ===")

for path in sorted(Path("scripts").glob("*.py")):
    name = path.name.lower()

    if any(
        word in name
        for word in ["exam", "matching", "dialogue"]
    ):
        print(path)

print("\nINSPECTION TERMINEE.")
