import asyncio
import random
from collections.abc import Callable
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from yrp_ml_house.domain.listing import Listing

from .client import (
    YandexRealtyClient,
    YandexRealtyClientError,
)
from .mapper import map_page

DelaySampler = Callable[
    [float, float],
    float,
]


class CrawlerCfg(BaseModel):
    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )

    start_page: int = Field(
        default=1,
        ge=1,
    )

    page_count: int = Field(
        default=1,
        ge=1,
        le=25,
    )

    delay_min_seconds: float = Field(
        default=1.5,
        ge=0,
    )

    delay_max_seconds: float = Field(
        default=3.5,
        ge=0,
    )

    @model_validator(mode="after")
    def validate_delay_page(self) -> Self:
        if self.delay_min_seconds > self.delay_max_seconds:
            raise ValueError(
                "delay_min_seconds cannot be greater than delay_max_seconds"
            )

        return self


class CrawlResult(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )

    pages_collected: int = Field(
        ge=0,
    )

    duplicates_skipped: int = Field(
        ge=0,
    )

    listings: list[Listing] = Field(
        default_factory=list,
    )


class CrawlInterruptedError(RuntimeError):
    def __init__(
        self,
        failed_page: int,
        partial_result: CrawlResult,
    ) -> None:

        self.failed_page = failed_page
        self.partial_result = partial_result

        super().__init__(f"Crawler failed on page {failed_page}. ")


class YandexRealtyCrawler:
    def __init__(
        self,
        client: YandexRealtyClient,
        config: CrawlerCfg | None = None,
        delay_sampler: DelaySampler | None = None,
    ) -> None:
        self.client = client
        self.config = config or CrawlerCfg()

        self._delay_sampler = (
            delay_sampler if delay_sampler is not None else random.uniform
        )

    async def crawl(self) -> CrawlResult:
        listings_by_id: dict[str, Listing] = {}
        pages_collected: int = 0
        duplicates_skipped: int = 0

        for offset in range(self.config.page_count):
            page_number = self.config.start_page + offset

            try:
                payload = await self.client.fetch_page(page_number)

            except YandexRealtyClientError as error:
                partial_result = CrawlResult(
                    pages_collected=pages_collected,
                    duplicates_skipped=duplicates_skipped,
                    listings=list(listings_by_id.values()),
                )
                raise CrawlInterruptedError(
                    failed_page=page_number,
                    partial_result=partial_result,
                ) from error

            listing_page = map_page(payload, requested_page=page_number)

            pages_collected += 1

            for listing in listing_page.listings:
                if listing.offer_id in listings_by_id:
                    duplicates_skipped += 1
                    continue

                listings_by_id[listing.offer_id] = listing

            reached_api_end = (
                listing_page.total_pages is not None
                and page_number >= listing_page.total_pages
            )

            received_empty_page = not listing_page.listings

            is_last_requested_page = offset == self.config.page_count - 1

            if reached_api_end or received_empty_page:
                break

            if not is_last_requested_page:
                delay_seconds = self._delay_sampler(
                    self.config.delay_min_seconds,
                    self.config.delay_max_seconds,
                )

                await asyncio.sleep(delay_seconds)

        return CrawlResult(
            pages_collected=pages_collected,
            duplicates_skipped=duplicates_skipped,
            listings=list(listings_by_id.values()),
        )
