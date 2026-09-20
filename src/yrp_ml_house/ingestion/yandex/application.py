import asyncio
import logging
from collections.abc import Callable
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from yrp_ml_house.application.ports.listing_repository import (
    ListingRepository,
    UpsertListingsResult,
)
from yrp_ml_house.application.services.listing_ingestion import ListingIngestionService

from .client import ClientConfig, YandexRealtyClient
from .crawler import (
    CrawlerCfg,
    CrawlInterruptedError,
    CrawlResult,
    YandexRealtyCrawler,
)
from .exporter import (
    export_collection_manifest,
    export_listings_csv,
    export_listings_json,
)
from .manifest import CollectionArtifacts, CollectionManifest, CollectionStats

ClientFactory = Callable[[ClientConfig], YandexRealtyClient]
logger = logging.getLogger(__name__)


class ParserRunReport(BaseModel):
    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )

    crawl_result: CrawlResult
    manifest_path: Path
    interrupted: bool = False
    failed_page: int | None = None
    csv_path: Path
    json_path: Path
    persistence_result: UpsertListingsResult | None = None


async def collect_and_export(
    config: CrawlerCfg,
    out_dir: Path,
    client_factory: ClientFactory = YandexRealtyClient,
    client_config: ClientConfig | None = None,
    repository: ListingRepository | None = None,
) -> ParserRunReport:
    interrupted = False
    failed_page: int | None = None

    resolved_client_config = (
        client_config if client_config is not None else ClientConfig()
    )

    async with client_factory(resolved_client_config) as client:
        crawler = YandexRealtyCrawler(
            client=client,
            config=config,
        )

        try:
            crawl_result = await crawler.crawl()
        except CrawlInterruptedError as error:
            interrupted = True
            failed_page = error.failed_page
            crawl_result = error.partial_result

            logger.exception(
                "Сбор прерван: failed_page=%d cause=%s,",
                failed_page,
                type(error.__cause__).__name__,
            )

    persistence_result = None

    if repository is not None:
        ingestion_service = ListingIngestionService(repository)
        persistence_result = await ingestion_service.ingest(
            crawl_result.listings,
        )

    prefix = "partial_listings" if interrupted else "listings"

    csv_path = await asyncio.to_thread(
        export_listings_csv,
        crawl_result.listings,
        out_dir / f"{prefix}_results.csv",
    )

    json_path = await asyncio.to_thread(
        export_listings_json,
        crawl_result.listings,
        out_dir / f"{prefix}_results.json",
    )

    manifest = CollectionManifest(
        crawler_config=config,
        client_config=resolved_client_config,
        stats=CollectionStats(
            pages_collected=crawl_result.pages_collected,
            listings_collected=len(crawl_result.listings),
            duplicates_skipped=crawl_result.duplicates_skipped,
            interrupted=interrupted,
            failed_page=failed_page,
            persistence=persistence_result,
        ),
        artifacts=CollectionArtifacts(
            csv_file=csv_path.name,
            json_file=json_path.name,
        ),
    )

    manifest_path = await asyncio.to_thread(
        export_collection_manifest,
        manifest,
        out_dir / f"{prefix}_manifest.json",
    )

    return ParserRunReport(
        crawl_result=crawl_result,
        interrupted=interrupted,
        failed_page=failed_page,
        csv_path=csv_path,
        json_path=json_path,
        manifest_path=manifest_path,
        persistence_result=persistence_result,
    )
