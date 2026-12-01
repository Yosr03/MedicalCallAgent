
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CATALOGUE = ROOT / "data/exams/catalogue_examens.csv"


def test_catalogue_has_unique_ids():
    df = pd.read_csv(CATALOGUE)

    assert df["exam_id"].notna().all()
    assert df["exam_id"].is_unique


def test_catalogue_required_columns():
    df = pd.read_csv(CATALOGUE)

    required = {
        "exam_id",
        "exam_name",
        "modality",
        "region",
        "laterality",
        "keywords",
        "available",
    }

    assert required.issubset(df.columns)


def test_catalogue_no_empty_names():
    df = pd.read_csv(CATALOGUE)

    assert df["exam_name"].notna().all()
    assert df["exam_name"].str.strip().ne("").all()



from src.exam_matching.matcher import MODALITIES, REGIONS


def test_catalogue_modalities_supported():
    df = pd.read_csv(CATALOGUE)

    unsupported = set(df["modality"]) - set(MODALITIES)

    assert not unsupported, (
        f"Modalités non reconnues : {unsupported}"
    )


def test_catalogue_regions_supported():
    df = pd.read_csv(CATALOGUE)

    unsupported = set(df["region"]) - set(REGIONS)

    assert not unsupported, (
        f"Régions non reconnues : {unsupported}"
    )


def test_all_exams_have_laterality_rules():
    catalogue = pd.read_csv(CATALOGUE)

    rules_path = (
        ROOT / "data/exams/laterality_rules.csv"
    )

    rules = pd.read_csv(rules_path)

    catalogue_ids = set(catalogue["exam_id"])
    rules_ids = set(rules["exam_id"])

    missing = catalogue_ids - rules_ids
    unknown = rules_ids - catalogue_ids

    assert not missing, (
        f"Examens sans règles : {missing}"
    )

    assert not unknown, (
        f"Règles pour examens inconnus : {unknown}"
    )

    assert rules["exam_id"].is_unique, (
        "Règles de latéralité dupliquées"
    )
