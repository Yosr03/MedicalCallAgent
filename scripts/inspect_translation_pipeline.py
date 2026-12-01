import ast
from pathlib import Path

print("=== INSPECTION DU MODULE DE TRADUCTION ===")

paths = [
    Path("src/multilingual/translator.py"),
    Path("src/multilingual/language_detector.py"),
    Path("src/multilingual/safe_arabizi_translator.py"),
]

for path in paths:
    print("\n" + "=" * 60)
    print("FICHIER :", path)

    if not path.exists():
        print("Fichier introuvable")
        continue

    source = path.read_text(encoding="utf-8-sig")
    tree = ast.parse(source)

    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            print("\nCLASSE :", node.name)

            for method in node.body:
                if isinstance(method, ast.FunctionDef):
                    args = [arg.arg for arg in method.args.args]
                    print("  METHODE :", method.name, args)

        elif isinstance(node, ast.FunctionDef):
            args = [arg.arg for arg in node.args.args]
            print("\nFONCTION :", node.name, args)

    print("\nREFERENCES AUX MODELES :")

    for line in source.splitlines():
        if any(
            keyword in line.lower()
            for keyword in [
                "helsinki",
                "opus-mt",
                "model_name",
                "model_id",
                "from_pretrained",
            ]
        ):
            print(line.strip())

print("\n=== INSPECTION TERMINEE ===")
