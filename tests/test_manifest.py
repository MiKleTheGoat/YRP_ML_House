import json
from datetime import datetime
from pathlib import Path

from yrp_ml_house.ingestion.yandex.client import ClientConfig
from yrp_ml_house.ingestion.yandex.crawler import CrawlerCfg
from yrp_ml_house.ingestion.yandex.exporter import export_collection_manifest
from yrp_ml_house.ingestion.yandex.filters import SearchFilters
from yrp_ml_house.ingestion.yandex.manifest import (
    CollectionArtifacts,
    CollectionManifest,
    CollectionStats,
)


def test_manifest_serializes_collection_context(
    tmp_path: Path,
) -> None:
    crawler_cfg = CrawlerCfg(
        start_page=2,
        page_count=3,
        delay_min_seconds=1.5,
        delay_max_seconds=3.5,
    )

    client_config = ClientConfig(
        filters=SearchFilters(
            price_min=8_000_000,
            price_max=12_000_000,
            rooms_total=(1, 2),
        )
    )

    manifest = CollectionManifest(
        crawler_config=crawler_cfg,
        client_config=client_config,
        stats=CollectionStats(
            pages_collected=3,
            listings_collected=57,
            duplicates_skipped=2,
        ),
        artifacts=CollectionArtifacts(
            csv_file="listings_results.csv",
            json_file="listings_results.json",
        ),
    )

    payload = manifest.model_dump(mode="json")

    output_path = export_collection_manifest(
        manifest,
        tmp_path / "manifest.json",
    )

    restored_payload = json.loads(output_path.read_text(encoding="utf-8"))

    assert payload["manifest_version"] == "1.0.0"
    assert payload["source"] == "yandex_realty"

    assert payload["crawler_config"]["start_page"] == 2
    assert payload["crawler_config"]["page_count"] == 3

    filters = payload["client_config"]["filters"]

    assert filters["price_min"] == 8_000_000
    assert filters["price_max"] == 12_000_000
    assert filters["rooms_total"] == [1, 2]

    assert payload["stats"]["pages_collected"] == 3
    assert payload["stats"]["listings_collected"] == 57
    assert payload["stats"]["duplicates_skipped"] == 2
    assert payload["stats"]["interrupted"] is False
    assert payload["stats"]["failed_page"] is None
    assert payload["stats"]["persistence"] is None

    assert payload["artifacts"]["csv_file"] == "listings_results.csv"
    assert payload["artifacts"]["json_file"] == "listings_results.json"

    assert output_path == tmp_path / "manifest.json"
    assert restored_payload == payload

    created_at = datetime.fromisoformat(payload["created_at"])

    assert created_at.tzinfo is not None
