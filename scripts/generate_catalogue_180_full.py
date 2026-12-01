import csv
import unicodedata
from pathlib import Path
from collections import Counter

DATA = Path("data/exams")
CATALOGUE = DATA / "catalogue_examens_preview_180.csv"
RULES_82 = DATA / "laterality_rules_preview_82.csv"
RULES_180 = DATA / "laterality_rules_preview_180.csv"
REPORT = DATA / "catalogue_validation_180.txt"

# Format: modalite | region | nom | lateralite
# N = Non applicable ; P = A preciser
# Examens fictifs proposes, non valides pour usage clinique.

raw = """
IRM|Cerveau|IRM hypophysaire|N
IRM|Cerveau|IRM des orbites|N
IRM|Cerveau|IRM des conduits auditifs internes|N
IRM|Cerveau|IRM cerebrale avec perfusion|N
IRM|Cerveau|IRM cerebrale de diffusion|N
IRM|Cerveau|IRM cerebrale avec spectroscopie|N
IRM|Cerveau|IRM cerebrale avec injection|N
IRM|Colonne lombaire|IRM lombaire avec injection|N
IRM|Colonne cervicale|IRM cervicale avec injection|N
IRM|Colonne dorsale|IRM dorsale avec injection|N
IRM|Abdomen|IRM hepatique|N
IRM|Abdomen|Bili IRM|N
IRM|Abdomen|IRM pancreatique|N
IRM|Abdomen|IRM des surrenales|N
IRM|Bass in|IRM pelvienne avec injection|N
IRM|Prostate|IRM prostatique multiparametrique|N
IRM|Utérus|IRM pour bilan d endometriose|N
IRM|Cœur|IRM cardiaque de stress|N
IRM|Cœur|IRM cardiaque de viabilite|N
IRM|Vaisseaux|Angio IRM cerebrale|N
IRM|Vaisseaux|Angio IRM des troncs supra aortiques|N
IRM|Vaisseaux|Angio IRM des membres inferieurs|N
IRM|Genou|IRM du genou avec injection|P
IRM|Épaule|Arthro IRM de l epaule|P
IRM|Hanche|Arthro IRM de la hanche|P
Scanner|Thorax|Angioscanner pulmonaire|N
Scanner|Thorax|Scanner thoracique faible dose|N
Scanner|Thorax|Scanner thoracique haute resolution|N
Scanner|Thorax|Scanner thoracique avec injection|N
Scanner|Abdomen|Scanner abdominal avec injection|N
Scanner|Abdomen|Scanner hepatique multiphasique|N
Scanner|Abdomen|Scanner pancreatique multiphasique|N
Scanner|Reins|Uroscanner|N
Scanner|Reins|Scanner renal sans injection|N
Scanner|Bass in|Scanner abdomino pelvien|N
Scanner|Cerveau|Scanner cerebral avec injection|N
Scanner|Cerveau|Angioscanner cerebral|N
Scanner|Cerveau|Scanner des orbites|N
Scanner|Cerveau|Scanner des rochers|N
Scanner|Sinus|Scanner des sinus basse dose|N
Scanner|Colonne cervicale|Scanner cervical avec reconstruction|N
Scanner|Colonne lombaire|Scanner lombaire avec reconstruction|N
Scanner|Cœur|Coroscanner|N
Scanner|Cœur|Score calcique coronaire|N
Scanner|Vaisseaux|Angioscanner de l aorte|N
Scanner|Vaisseaux|Angioscanner des membres inferieurs|N
Scanner|Vaisseaux|Angioscanner des troncs supra aortiques|N
Scanner|Épaule|Arthroscanner de l epaule|P
Scanner|Hanche|Arthroscanner de la hanche|P
Scanner|Genou|Arthroscanner du genou|P
Radio|Thorax|Radiographie thoracique de face|N
Radio|Thorax|Radiographie thoracique de profil|N
Radio|Abdomen|Radiographie abdomen sans preparation|N
Radio|Bass in|Radiographie du bassin de face|N
Radio|Colonne lombaire|Radiographie lombaire de face|N
Radio|Colonne lombaire|Radiographie lombaire de profil|N
Radio|Colonne lombaire|Radiographie lombaire dynamique|N
Radio|Colonne cervicale|Radiographie cervicale de face|N
Radio|Colonne cervicale|Radiographie cervicale de profil|N
Radio|Colonne cervicale|Radiographie cervicale dynamique|N
Radio|Colonne dorsale|Radiographie dorsale de face|N
Radio|Colonne dorsale|Radiographie dorsale de profil|N
Radio|Genou|Radiographie du genou en charge|P
Radio|Genou|Radiographie axiale de rotule|P
Radio|Hanche|Radiographie de la hanche de profil|P
Radio|Épaule|Radiographie de l epaule de face|P
Radio|Épaule|Radiographie de l epaule en rotation externe|P
Radio|Poignet|Radiographie du poignet de profil|P
Radio|Main|Radiographie de la main de face|P
Radio|Cheville|Radiographie de la cheville de profil|P
Radio|Pied|Radiographie du pied en charge|P
Radio|Coude|Radiographie du coude de profil|P
Radio|Sinus|Radiographie des sinus de face|N
Radio|Bass in|Radiographie des sacro iliaques|N
Radio|Colonne dorsale|Radiographie du rachis entier|N
Échographie|Abdomen|Echographie hepatique|N
Échographie|Abdomen|Echographie de la vesicule biliaire|N
Échographie|Abdomen|Echographie pancreatique|N
Échographie|Reins|Echographie renale avec Doppler|N
Échographie|Vessie|Echographie vesicale avec residu post mictionnel|N
Échographie|Prostate|Echographie prostatique endorectale|N
Échographie|Utérus|Echographie pelvienne endovaginale|N
Échographie|Utérus|Echographie pelvienne sus pubienne|N
Échographie|Ovaires|Echographie folliculaire|N
Échographie|Seins|Echographie mammaire ciblee|P
Échographie|Thyroïde|Echographie thyroidienne avec Doppler|N
Échographie|Cou|Echographie des glandes salivaires|N
Échographie|Cœur|Echocardiographie transthoracique Doppler|N
Échographie|Cœur|Echocardiographie transoesophagienne|N
Échographie|Cœur|Echocardiographie de stress|N
Échographie|Vaisseaux|Doppler veineux des membres inferieurs|P
Échographie|Vaisseaux|Doppler arteriel des membres inferieurs|P
Échographie|Vaisseaux|Doppler des troncs supra aortiques|N
Échographie|Épaule|Echographie de la coiffe des rotateurs|P
Échographie|Genou|Echographie du tendon rotulien|P
Échographie|Cheville|Echographie du tendon d Achille|P
Échographie|Poignet|Echographie du canal carpien|P
Échographie|Hanche|Echographie des tendons de la hanche|P
"""

# Correction de quelques espaces dans les libelles de region.
raw = raw.replace("Bass in", "Bassin")

def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames, list(reader)

def normalized(value):
    value = unicodedata.normalize("NFKD", value.casefold())
    return "".join(c for c in value if not unicodedata.combining(c)).strip()

fields, existing = read_csv(CATALOGUE)
rule_fields, old_rules = read_csv(RULES_82)

assert len(existing) == 82, "Le catalogue source doit contenir 82 examens"
assert len(old_rules) == 82, "Les regles sources doivent etre au nombre de 82"

definitions = [
    [part.strip() for part in line.split("|")]
    for line in raw.strip().splitlines()
    if line.strip()
]

assert len(definitions) == 98, (
    f"98 examens attendus, {len(definitions)} trouves"
)
assert all(len(d) == 4 for d in definitions)

from src.exam_matching.matcher import MODALITIES, REGIONS

names = {normalized(r["exam_name"]) for r in existing}
rows = list(existing)
rules = list(old_rules)

for number, (modality, region, name, side) in enumerate(definitions, 83):
    assert modality in MODALITIES, f"Modalite inconnue : {modality}"
    assert region in REGIONS, f"Region inconnue : {region}"
    assert side in {"N", "P"}
    assert normalized(name) not in names, f"Nom duplique : {name}"
    names.add(normalized(name))

    exam_id = f"EX{number:03d}"
    laterality = "\u00c0 pr\u00e9ciser" if side == "P" else "Non applicable"

    rows.append({
        "exam_id": exam_id,
        "exam_name": name,
        "modality": modality,
        "region": region,
        "laterality": laterality,
        "keywords": name.lower(),
        "available": "False",
    })

    rules.append({
        "exam_id": exam_id,
        "laterality_required": "True" if side == "P" else "False",
        "allowed_lateralities": (
            "Droite|Gauche|Bilat\u00e9rale"
            if side == "P" else "Non applicable"
        ),
    })

ids = [r["exam_id"] for r in rows]
rule_ids = [r["exam_id"] for r in rules]

assert len(rows) == len(rules) == 180
assert len(set(ids)) == 180
assert len(set(rule_ids)) == 180
assert set(ids) == set(rule_ids)
assert ids == [f"EX{i:03d}" for i in range(1, 181)]

# Sauvegarde seulement apres les validations.
with CATALOGUE.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)

with RULES_180.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=rule_fields)
    writer.writeheader()
    writer.writerows(rules)

counts = Counter(r["modality"] for r in rows)
report = [
    "VALIDATION STRUCTURELLE DU CATALOGUE",
    f"Examens : {len(rows)}",
    f"Regles : {len(rules)}",
    "IDs uniques : OK",
    "Noms uniques : OK",
    "Correspondance examens/regles : OK",
    "Validation medicale : NON EFFECTUEE",
    "Tests WP4 sur 180 examens : NON EFFECTUES",
    "",
    "REPARTITION :",
]
report += [f"{k} : {v}" for k, v in sorted(counts.items())]
REPORT.write_text("\n".join(report), encoding="utf-8")

print("\n=== CATALOGUE 180 ===")
print("Examens :", len(rows))
print("Regles :", len(rules))
print("Nouveaux examens :", len(definitions))
print("Identifiants et noms uniques : OK")
print("Correspondance examens/regles : OK")
print("Catalogue :", CATALOGUE)
print("Regles :", RULES_180)
print("Rapport :", REPORT)
print("Fichiers actifs inchanges.")
