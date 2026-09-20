import asyncio

import httpx
import pytest
from pydantic import ValidationError

from yrp_ml_house.ingestion.yandex.client import (
    ClientConfig,
    NetworkError,
    YandexRealtyClient,
)
from yrp_ml_house.ingestion.yandex.crawler import (
    CrawlerCfg,
    CrawlInterruptedError,
    YandexRealtyCrawler,
)


def test_crawler_collects_page_and_removes_duplicates() -> None:
    requested_page: list[int] = []

    entities_by_page = {
        1: [
            {"offerId": "offer-1"},
            {"offerId": "offer-2"},
        ],
        2: [
            {"offerId": "offer-2"},
            {"offerId": "offer-3"},
        ],
    }

    async def handler(request: httpx.Request) -> httpx.Response:
        page = int(request.url.params["page"])
        requested_page.append(page)

        payload = {
            "response": {
                "search": {
                    "offers": {
                        "entities": entities_by_page[page],
                        "pager": {
                            "page": page - 1,
                            "totalPages": 2,
                        },
                    }
                }
            }
        }
        return httpx.Response(status_code=200, json=payload)

    async def scenario() -> None:
        transport = httpx.MockTransport(handler)

        async with YandexRealtyClient(
            transport=transport,
        ) as client:
            crawler = YandexRealtyCrawler(
                client=client,
                config=CrawlerCfg(
                    start_page=1,
                    page_count=2,
                    delay_min_seconds=0,
                    delay_max_seconds=0,
                ),
            )
            result = await crawler.crawl()
        assert client.is_closed is True
        assert requested_page == [1, 2]
        assert result.pages_collected == 2
        assert result.duplicates_skipped == 1

        assert [listing.offer_id for listing in result.listings] == [
            "offer-1",
            "offer-2",
            "offer-3",
        ]

    asyncio.run(scenario())


def test_crawler_stops_at_last_page() -> None:
    requested_page: list[int] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        page = int(request.url.params["page"])
        requested_page.append(page)

        payload = {
            "response": {
                "search": {
                    "offers": {
                        "entities": [
                            {
                                "offerId": "offer-1",
                            }
                        ],
                        "pager": {
                            "page": page - 1,
                            "totalPages": 1,
                        },
                    }
                }
            }
        }

        return httpx.Response(
            status_code=200,
            json=payload,
        )

    async def scenario() -> None:
        transport = httpx.MockTransport(handler)

        async with YandexRealtyClient(
            transport=transport,
        ) as client:
            crawler = YandexRealtyCrawler(
                client=client,
                config=CrawlerCfg(
                    start_page=1,
                    page_count=5,
                    delay_min_seconds=0,
                    delay_max_seconds=0,
                ),
            )

            result = await crawler.crawl()
        assert requested_page == [1]
        assert result.pages_collected == 1
        assert len(result.listings) == 1

    asyncio.run(scenario())


def test_crawler_stops_on_empty_page() -> None:
    requested_page: list[int] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        page = int(request.url.params["page"])
        requested_page.append(page)

        payload = {
            "response": {
                "search": {
                    "offers": {
                        "entities": [],
                        "pager": {
                            "page": page - 1,
                            "totalPages": 25,
                        },
                    }
                }
            }
        }

        return httpx.Response(
            status_code=200,
            json=payload,
        )

    async def scenario() -> None:
        transport = httpx.MockTransport(handler)

        async with YandexRealtyClient(
            transport=transport,
        ) as client:
            crawler = YandexRealtyCrawler(
                client=client,
                config=CrawlerCfg(
                    start_page=1,
                    page_count=5,
                    delay_min_seconds=0,
                    delay_max_seconds=0,
                ),
            )

            result = await crawler.crawl()

        assert requested_page == [1]
        assert result.pages_collected == 1
        assert result.listings == []
        assert result.duplicates_skipped == 0

    asyncio.run(scenario())


def test_crawler_preserves_partial_result_on_network_error() -> None:
    requested_pages: list[int] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        page = int(request.url.params["page"])
        requested_pages.append(page)

        if page == 2:
            raise httpx.ReadTimeout(
                "Server did not respond",
                request=request,
            )

        payload = {
            "response": {
                "search": {
                    "offers": {
                        "entities": [
                            {
                                "offerId": "offer-1",
                            }
                        ],
                        "pager": {
                            "page": page - 1,
                            "totalPages": 3,
                        },
                    }
                }
            }
        }

        return httpx.Response(
            status_code=200,
            json=payload,
        )

    async def scenario() -> None:
        transport = httpx.MockTransport(handler)
        client_config = ClientConfig(
            max_retries=0,
            backoff_base_seconds=0,
        )

        with pytest.raises(
            CrawlInterruptedError,
        ) as captured_error:
            async with YandexRealtyClient(
                config=client_config,
                transport=transport,
            ) as client:
                crawler = YandexRealtyCrawler(
                    client=client,
                    config=CrawlerCfg(
                        start_page=1,
                        page_count=3,
                        delay_min_seconds=0,
                        delay_max_seconds=0,
                    ),
                )

                await crawler.crawl()

        error = captured_error.value
        partial_result = error.partial_result

        assert client.is_closed is True
        assert requested_pages == [1, 2]

        assert error.failed_page == 2
        assert partial_result.pages_collected == 1
        assert partial_result.duplicates_skipped == 0

        assert [listing.offer_id for listing in partial_result.listings] == [
            "offer-1",
        ]

        assert isinstance(
            error.__cause__,
            NetworkError,
        )

    asyncio.run(scenario())


def test_crawler_cfg_rejects_invalid_delay_range() -> None:
    with pytest.raises(ValidationError, match="delay_min_seconds"):
        CrawlerCfg(
            delay_min_seconds=3.5,
            delay_max_seconds=1.5,
        )


def test_crawler_sample_delay_only_between_pagegs() -> None:
    requested_pages: list[int] = []
    sampled_pages: list[tuple[float, float]] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        page = int(request.url.params["page"])
        requested_pages.append(page)

        return httpx.Response(
            status_code=200,
            json={
                "response": {
                    "search": {
                        "offers": {
                            "entities": [
                                {
                                    "offerId": f"offer-{page}",
                                }
                            ],
                            "pager": {
                                "page": page - 1,
                                "totalPages": 3,
                            },
                        }
                    }
                }
            },
        )

    def delay_sampler(
        minimum: float,
        maximum: float,
    ) -> float:
        sampled_pages.append((minimum, maximum))
        return 0

    async def scenario() -> None:
        transport = httpx.MockTransport(handler)

        async with YandexRealtyClient(
            transport=transport,
        ) as client:
            crawler = YandexRealtyCrawler(
                client=client,
                config=CrawlerCfg(
                    start_page=1,
                    page_count=3,
                    delay_min_seconds=1.5,
                    delay_max_seconds=3.5,
                ),
                delay_sampler=delay_sampler,
            )

            result = await crawler.crawl()

        assert requested_pages == [1, 2, 3]
        assert sampled_pages == [
            (1.5, 3.5),
            (1.5, 3.5),
        ]

        assert result.pages_collected == 3

    asyncio.run(scenario())
