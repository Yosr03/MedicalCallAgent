import csv
import random
from pathlib import Path
from collections import Counter

random.seed(42)

base_path = Path("data/annotations/language_detection_pilot.csv")
test_path = Path("data/annotations/language_detection_test.csv")
output_path = Path("data/annotations/language_detection_augmented.csv")

def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))

base = read_csv(base_path)
test = read_csv(test_path)

test_texts = {
    row["text"].strip().casefold()
    for row in test
}

arabizi_variants = {
    "nheb": ["n7eb", "n7ib", "nheb"],
    "naamel": ["na3mel", "naamel"],
    "nekhou": ["ne5ou", "nekhou"],
    "rendez vous": ["rendez-vous", "rdv", "rendez vous"],
    "mte3i": ["mta3i", "mte3i"],
    "mtaa": ["mta3", "mtaa"],
    "ghodwa": ["ghodwa", "8odwa"],
    "wa9tech": ["wa9teh", "wa9tech"],
    "naj em": ["najjem", "najem"],
    "lel": ["lil", "lel"]
}

augmented = []
seen = set()

def add_row(text, language):
    key = text.strip().casefold()

    if not key or key in seen or key in test_texts:
        return False

    seen.add(key)
    augmented.append({
        "text": text.strip(),
        "language": language
    })
    return True

for row in base:
    text = row["text"]
    language = row["language"]

    add_row(text, language)

    if language != "arabizi":
        continue

    for original, alternatives in arabizi_variants.items():
        if original not in text.lower():
            continue

        for alternative in alternatives:
            if alternative == original:
                continue

            variant = text.lower().replace(
                original,
                alternative
            )

            add_row(variant, language)

output_path.parent.mkdir(parents=True, exist_ok=True)

with output_path.open(
    "w",
    encoding="utf-8-sig",
    newline=""
) as file:
    writer = csv.DictWriter(
        file,
        fieldnames=["text", "language"]
    )
    writer.writeheader()
    writer.writerows(augmented)

counts = Counter(
    row["language"]
    for row in augmented
)

print("=== AUGMENTATION TERMINEE ===")
print("Fichier :", output_path)
print("Total :", len(augmented))

for language in ["fr", "en", "arabizi"]:
    print(language, ":", counts[language])

print(
    "Chevauchements exacts avec le test :",
    len(seen & test_texts)
)

print("\n=== EXEMPLES ARABIZI ===")

for row in augmented:
    if row["language"] == "arabizi":
        print(row["text"])

        if sum(
            1 for item in augmented[:augmented.index(row) + 1]
            if item["language"] == "arabizi"
        ) >= 12:
            break
