from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field

from yrp_ml_house.application.ports.listing_repository import UpsertListingsResult

from .client import ClientConfig
from .crawler import CrawlerCfg


class CollectionStats(BaseModel):
    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )

    pages_collected: int = Field(ge=0)
    listings_collected: int = Field(ge=0)
    duplicates_skipped: int = Field(ge=0)
    persistence: UpsertListingsResult | None = None

    interrupted: bool = False

    failed_page: int | None = Field(
        default=None,
        ge=1,
    )


class CollectionArtifacts(BaseModel):
    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )

    csv_file: str = Field(min_length=1)
    json_file: str = Field(min_length=1)


class CollectionManifest(BaseModel):
    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )

    manifest_version: str = "1.0.0"

    source: str = "yandex_realty"

    created_at: datetime = Field(default_factory=lambda: datetime.now(tz=timezone.utc))

    crawler_config: CrawlerCfg
    client_config: ClientConfig
    stats: CollectionStats
    artifacts: CollectionArtifacts
