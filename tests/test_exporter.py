import json

import pandas as pd

from yrp_ml_house.domain.listing import Listing
from yrp_ml_house.ingestion.yandex.exporter import (
    export_listing_json,
    export_listings_csv,
    export_listings_json,
    export_raw_json,
    listings_to_dataframe,
)

LIST_COLUMNS = {
    "room_areas_sqm",
    "apartment_improvements",
    "building_improvements",
    "address_components",
    "metro_names",
    "photo_urls",
    "tags",
}


def test_dataframe_has_complete_stable_schema(mapped_page) -> None:
    dataframe = listings_to_dataframe(mapped_page.listings)

    assert dataframe.shape == (23, len(Listing.model_fields))
    assert list(dataframe.columns) == list(Listing.model_fields.keys())
    assert dataframe["offer_id"].nunique() == 23
    assert set(dataframe["currency"]) == {"RUB"}

    for column in LIST_COLUMNS:
        assert all(isinstance(json.loads(value), list) for value in dataframe[column])


def test_csv_round_trip(mapped_page, tmp_path) -> None:
    output_path = export_listings_csv(
        mapped_page.listings,
        tmp_path / "listings.csv",
    )

    dataframe = pd.read_csv(
        output_path,
        dtype={"offer_id": "string"},
    )

    assert dataframe.shape == (23, len(Listing.model_fields))
    assert dataframe["offer_id"].nunique() == 23
    assert set(dataframe["currency"]) == {"RUB"}
    assert set(dataframe.loc[dataframe["studio"] == 1, "rooms_total"]) == {0}


def test_single_listing_json_round_trip(mapped_page, tmp_path) -> None:
    listing = mapped_page.listings[0]
    output_path = export_listing_json(
        listing,
        tmp_path / "listing.json",
    )

    payload = json.loads(output_path.read_text(encoding="utf-8"))

    assert payload["offer_id"] == listing.offer_id
    assert payload["currency"] == "RUB"
    assert payload["latitude"] == listing.latitude
    assert payload["longitude"] == listing.longitude


def test_full_json_contains_all_listings(mapped_page, tmp_path) -> None:
    output_path = export_listings_json(
        mapped_page.listings,
        tmp_path / "listings.json",
    )

    payload = json.loads(output_path.read_text(encoding="utf-8"))

    assert payload["schema_version"] == mapped_page.listings[0].schema_version
    assert payload["count"] == 23
    assert len(payload["listings"]) == 23
    assert payload["listings"][0]["offer_id"] == mapped_page.listings[0].offer_id


def test_raw_json_is_not_modified(raw_payload, tmp_path) -> None:
    output_path = export_raw_json(
        raw_payload,
        tmp_path / "raw.json",
    )

    restored_payload = json.loads(output_path.read_text(encoding="utf-8"))

    assert restored_payload == raw_payload


def test_empty_dataset_keeps_schema(tmp_path) -> None:
    dataframe = listings_to_dataframe([])
    output_path = export_listings_json([], tmp_path / "empty.json")
    payload = json.loads(output_path.read_text(encoding="utf-8"))

    assert dataframe.shape == (0, len(Listing.model_fields))
    assert list(dataframe.columns) == list(Listing.model_fields.keys())
    assert payload["count"] == 0
    assert payload["listings"] == []
