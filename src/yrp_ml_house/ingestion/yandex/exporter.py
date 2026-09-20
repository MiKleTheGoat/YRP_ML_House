import json
from collections.abc import Iterable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from yrp_ml_house.domain.listing import Listing

from .manifest import CollectionManifest


def _prepare_path(out: str | Path) -> Path:
    path = Path(out)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _dataframe_value(value: Any) -> Any:
    if value is None:
        return None

    if isinstance(value, bool):
        return int(value)

    if isinstance(value, (list, dict)):
        return json.dumps(
            value,
            ensure_ascii=False,
            separators=(",", ":"),
        )

    return value


def listings_to_dataframe(listings: Iterable[Listing]) -> pd.DataFrame:
    records = []

    for listing in listings:
        raw_record = listing.model_dump(mode="json")

        record = {
            field_name: _dataframe_value(value)
            for field_name, value in raw_record.items()
        }

        records.append(record)

    return pd.DataFrame(records, columns=list(Listing.model_fields.keys()))


def export_listings_csv(
    listings: Iterable[Listing],
    out: str | Path,
) -> Path:
    path = _prepare_path(out)
    dataframe = listings_to_dataframe(listings)

    dataframe.to_csv(
        path,
        index=False,
        encoding="utf-8",
    )

    return path


def _write_json(
    payload: Any,
    out: str | Path,
) -> Path:
    path = _prepare_path(out)
    content = json.dumps(payload, ensure_ascii=False, indent=2)
    path.write_text(
        content + "\n",
        encoding="utf-8",
    )

    return path


def export_collection_manifest(
    manifest: CollectionManifest,
    out: str | Path,
) -> Path:
    payload = manifest.model_dump(mode="json")

    return _write_json(
        payload=payload,
        out=out,
    )


def export_listing_json(
    listing: Listing,
    out: str | Path,
) -> Path:
    payload = listing.model_dump(mode="json")

    return _write_json(
        payload=payload,
        out=out,
    )


def export_listings_json(
    listings: Iterable[Listing],
    out: str | Path,
) -> Path:
    listings_list = list(listings)

    schema_version = (
        listings_list[0].schema_version
        if listings_list
        else Listing.model_fields["schema_version"].default
    )

    payload = {
        "schema_version": schema_version,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "count": len(listings_list),
        "listings": [listing.model_dump(mode="json") for listing in listings_list],
    }

    return _write_json(
        payload=payload,
        out=out,
    )


def export_raw_json(
    payload: dict[str, Any],
    out: str | Path,
) -> Path:
    return _write_json(
        payload=payload,
        out=out,
    )
