from collections import Counter

import pytest

from yrp_ml_house.ingestion.yandex.mapper import map_page


def test_page_metadata(mapped_page) -> None:
    assert mapped_page.requested_page == 3
    assert mapped_page.api_page == 2
    assert mapped_page.page_size == 20
    assert mapped_page.total_items == 67_995
    assert mapped_page.total_pages == 25
    assert len(mapped_page.listings) == 23


def test_first_offer_is_mapped_correctly(mapped_page) -> None:
    listing = mapped_page.listings[0]

    assert listing.offer_id == "6988527580001781954"
    assert listing.url == "https://realty.yandex.ru/offer/6988527580001781954"
    assert listing.price_rub == 15_628_792
    assert listing.previous_price_rub == 17_099_736
    assert listing.currency == "RUB"
    assert listing.area_total_sqm == 41.4
    assert listing.rooms_total == 1
    assert listing.floor == 16
    assert listing.floors_total == 17
    assert listing.latitude == 55.645313
    assert listing.longitude == 37.330276
    assert listing.metro_name == "Мичуринец"
    assert listing.metro_time_min == 11


def test_all_offers_have_valid_core_fields(mapped_page) -> None:
    listings = mapped_page.listings

    assert len({listing.offer_id for listing in listings}) == len(listings)

    for listing in listings:
        assert listing.url is not None
        assert listing.url.startswith("https://")
        assert listing.price_rub is not None and listing.price_rub > 0
        assert listing.area_total_sqm is not None and listing.area_total_sqm > 0
        assert listing.price_per_sqm is not None and listing.price_per_sqm > 0
        assert listing.latitude is not None and 55.0 <= listing.latitude <= 56.2
        assert listing.longitude is not None and 36.5 <= listing.longitude <= 38.5
        assert listing.metro_name

        calculated_price_per_sqm = listing.price_rub / listing.area_total_sqm
        relative_error = (
            abs(listing.price_per_sqm - calculated_price_per_sqm)
            / listing.price_per_sqm
        )

        assert relative_error < 0.01


def test_studios_are_normalized_to_zero_rooms(mapped_page) -> None:
    studios = [listing for listing in mapped_page.listings if listing.studio]

    assert len(studios) == 3
    assert all(listing.rooms_total == 0 for listing in studios)


def test_currency_is_normalized_to_rub(mapped_page) -> None:
    assert {listing.currency for listing in mapped_page.listings} == {"RUB"}


def test_expected_listing_and_seller_types(mapped_page) -> None:
    listing_types = Counter(listing.flat_type for listing in mapped_page.listings)
    seller_types = Counter(listing.seller_category for listing in mapped_page.listings)

    assert listing_types == {
        "NEW_FLAT": 12,
        "SECONDARY": 10,
        "NEW_SECONDARY": 1,
    }
    assert seller_types == {
        "DEVELOPER": 12,
        "AGENCY": 9,
        "OWNER": 2,
    }


def test_missing_entities_raises_clear_error() -> None:
    with pytest.raises(ValueError, match="entities"):
        map_page({"response": {}}, requested_page=1)
