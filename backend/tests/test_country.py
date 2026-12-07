import pytest

from app.country import infer_country


@pytest.mark.parametrize(
    "location",
    ["Seattle, WA", "United States", "USA", "US"],
)
def test_infers_united_states(location):
    assert infer_country(location) == "United States"


@pytest.mark.parametrize(
    "location",
    ["Mumbai, Maharashtra", "Bengaluru, Karnātaka", "India Remote"],
)
def test_infers_india(location):
    assert infer_country(location) == "India"


@pytest.mark.parametrize("location", ["Telecommuter", "Indianola", "India, CA", None])
def test_leaves_unknown_or_ambiguous_locations_unclassified(location):
    assert infer_country(location) is None
