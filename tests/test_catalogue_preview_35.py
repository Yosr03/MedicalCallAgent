
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "exams"

catalogue = pd.read_csv(
    DATA / "catalogue_examens_preview_35_corrected.csv",
    encoding="utf-8-sig"
)

rules = pd.read_csv(
    DATA / "laterality_rules_preview_35.csv",
    encoding="utf-8-sig"
)

backup = pd.read_csv(
    DATA / "catalogue_examens_backup_15.csv",
    encoding="utf-8-sig"
)


def test_catalogue_has_35_exams():
    assert len(catalogue) == 35
    assert catalogue["exam_id"].is_unique


def test_all_exams_have_rules():
    assert len(rules) == 35
    assert rules["exam_id"].is_unique
    assert set(catalogue["exam_id"]) == set(rules["exam_id"])


def test_original_exams_preserved():
    original = catalogue[
        catalogue["exam_id"].isin(backup["exam_id"])
    ].reset_index(drop=True)

    pd.testing.assert_frame_equal(
        original,
        backup.reset_index(drop=True)
    )


def test_no_missing_required_fields():
    columns = [
        "exam_id",
        "exam_name",
        "modality",
        "region",
        "laterality",
        "keywords",
    ]

    assert catalogue[columns].notna().all().all()


def test_new_laterality_rules_consistent():
    new_exams = catalogue[
        ~catalogue["exam_id"].isin(backup["exam_id"])
    ]

    for _, exam in new_exams.iterrows():
        rule = rules.loc[
            rules["exam_id"] == exam["exam_id"]
        ].iloc[0]

        if exam["laterality"] == "À préciser":
            assert bool(rule["laterality_required"])
            assert rule["allowed_lateralities"] == "Droite|Gauche"

        elif exam["laterality"] == "Non applicable":
            assert not bool(rule["laterality_required"])
            assert rule["allowed_lateralities"] == "Non applicable"

        else:
            raise AssertionError(
                f"Latéralité inconnue : {exam['exam_id']}"
            )
