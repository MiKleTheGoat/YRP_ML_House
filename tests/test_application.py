import asyncio
import json

import httpx

from yrp_ml_house.infrastructure.persistence.memory_listing_repository import (
    InMemoryListingRepository,
)
from yrp_ml_house.ingestion.yandex.application import collect_and_export
from yrp_ml_house.ingestion.yandex.client import ClientConfig, YandexRealtyClient
from yrp_ml_house.ingestion.yandex.crawler import CrawlerCfg
from yrp_ml_house.ingestion.yandex.filters import SearchFilters


def test_collect_and_export_success(tmp_path) -> None:
    payload = {
        "response": {
            "search": {
                "offers": {
                    "entities": [{"offerId": "offer-1"}],
                    "pager": {
                        "page": 0,
                        "totalPages": 1,
                    },
                }
            }
        }
    }

    client_config = ClientConfig(
        filters=SearchFilters(
            price_max=12_000_000,
            rooms_total=(1, 2),
        )
    )

    received_configs: list[ClientConfig] = []

    async def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code=200, json=payload)

    created_clients: list[YandexRealtyClient] = []

    def client_factory(config: ClientConfig) -> YandexRealtyClient:
        received_configs.append(config)
        client = YandexRealtyClient(
            config=config,
            transport=httpx.MockTransport(handler=handler),
        )
        created_clients.append(client)
        return client

    async def scenario() -> None:
        repository = InMemoryListingRepository()
        report = await collect_and_export(
            config=CrawlerCfg(
                start_page=1,
                page_count=1,
                delay_min_seconds=0,
                delay_max_seconds=0,
            ),
            client_config=client_config,
            out_dir=tmp_path,
            client_factory=client_factory,
            repository=repository,
        )

        collected_listing = report.crawl_result.listings[0]

        stored_listing = await repository.get_by_offer_id(collected_listing.offer_id)

        assert stored_listing == collected_listing

        assert report.interrupted is False
        assert report.failed_page is None
        assert report.crawl_result.pages_collected == 1
        assert len(report.crawl_result.listings) == 1

        assert report.csv_path.exists()
        assert report.json_path.exists()
        assert report.manifest_path.exists()
        assert created_clients[0].is_closed is True

        exported = json.loads(report.json_path.read_text(encoding="utf-8"))
        manifest = json.loads(report.manifest_path.read_text(encoding="utf-8"))

        filters = manifest["client_config"]["filters"]

        assert filters["price_max"] == 12_000_000
        assert filters["rooms_total"] == [1, 2]

        assert manifest["artifacts"] == {
            "csv_file": report.csv_path.name,
            "json_file": report.json_path.name,
        }

        assert manifest["stats"]["pages_collected"] == 1
        assert manifest["stats"]["listings_collected"] == 1
        assert manifest["stats"]["duplicates_skipped"] == 0
        assert manifest["stats"]["interrupted"] is False
        assert manifest["stats"]["failed_page"] is None
        assert manifest["stats"]["persistence"] == {
            "inserted": 1,
            "updated": 0,
            "unchanged": 0,
        }

        assert report.persistence_result is not None
        assert report.persistence_result.inserted == 1
        assert report.persistence_result.unchanged == 0
        assert report.persistence_result.updated == 0

        assert exported["count"] == 1
        assert exported["listings"][0]["offer_id"] == "offer-1"

        assert received_configs == [client_config]

    asyncio.run(scenario())
