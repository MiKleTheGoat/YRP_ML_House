import asyncio

from yrp_ml_house.application.services.listing_ingestion import (
    ListingIngestionService,
)
from yrp_ml_house.domain.listing import Listing
from yrp_ml_house.infrastructure.persistence.memory_listing_repository import (
    InMemoryListingRepository,
)


def test_listing_ingestion_tracks_listing_changes(sample_listing: Listing) -> None:
    async def scenario() -> None:
        repository = InMemoryListingRepository()
        service = ListingIngestionService(repository)

        inserted = await service.ingest([sample_listing])
        unchanged = await service.ingest([sample_listing])

        updated_listing = sample_listing.model_copy(update={"price_rub": 11_000_000})
        updated = await service.ingest([updated_listing])

        assert inserted.inserted == 1
        assert inserted.updated == 0
        assert inserted.unchanged == 0

        assert unchanged.inserted == 0
        assert unchanged.updated == 0
        assert unchanged.unchanged == 1

        assert updated.inserted == 0
        assert updated.updated == 1
        assert updated.unchanged == 0

    asyncio.run(scenario())
