from src.exam_matching.catalogue_cache import (
    load_catalogue,
    get_catalogue,
    clear_catalogue_cache,
)


def test_catalogue_cache_returns_same_object():
    clear_catalogue_cache()

    first = load_catalogue()
    second = load_catalogue()

    assert first is second


def test_catalogue_copy_is_independent():
    first = get_catalogue()
    second = get_catalogue()

    first.loc[0, "exam_name"] = "MODIFIED"

    assert second.loc[0, "exam_name"] != "MODIFIED"


def test_catalogue_contains_exams():
    catalogue = get_catalogue()

    assert not catalogue.empty
    assert "exam_id" in catalogue.columns
    assert "exam_name" in catalogue.columns
