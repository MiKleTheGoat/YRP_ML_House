from collections.abc import Sequence

from yrp_ml_house.application.ports.listing_repository import (
    ListingRepository,
    UpsertListingsResult,
)
from yrp_ml_house.domain.listing import Listing


class ListingIngestionService:
    def __init__(self, repository: ListingRepository) -> None:
        self._repository = repository

    async def ingest(
        self,
        listings: Sequence[Listing],
    ) -> UpsertListingsResult:
        return await self._repository.upsert_many(listings)
