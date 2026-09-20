import pytest
from pydantic import ValidationError

from yrp_ml_house.ingestion.yandex.filters import SearchFilters


def test_empty_filters_have_no_query_params() -> None:
    filters = SearchFilters()

    assert filters.to_query_params() == []


def test_filters_build_expected_query_params() -> None:
    filters = SearchFilters(
        price_min=8_000_000,
        price_max=12_000_000,
        area_min=45.0,
        area_max=90.5,
        rooms_total=(1, 2),
    )

    assert filters.to_query_params() == [
        ("priceMin", "8000000"),
        ("priceMax", "12000000"),
        ("areaMin", "45.0"),
        ("areaMax", "90.5"),
        ("roomsTotal", "1"),
        ("roomsTotal", "2"),
    ]


def test_price_min_works_without_price_max() -> None:
    filters = SearchFilters(price_min=8_000_000)

    assert filters.to_query_params() == [
        ("priceMin", "8000000"),
    ]


@pytest.mark.parametrize(
    ("field_values", "message"),
    [
        (
            {"price_min": 12_000_000, "price_max": 8_000_000},
            "price_min",
        ),
        (
            {"area_min": 60.0, "area_max": 30.0},
            "area_min",
        ),
        (
            {"rooms_total": (1, 1)},
            "unique",
        ),
    ],
)
def test_filters_reject_invalid_values(
    field_values: dict[str, object], message: str
) -> None:
    with pytest.raises(ValidationError, match=message):
        SearchFilters(**field_values)
