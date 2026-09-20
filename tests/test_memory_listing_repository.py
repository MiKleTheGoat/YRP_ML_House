import asyncio

from yrp_ml_house.domain.listing import Listing
from yrp_ml_house.infrastructure.persistence.memory_listing_repository import (
    InMemoryListingRepository,
)


def test_memory_repository_updates_correctly(sample_listing: Listing) -> None:
    async def scenario() -> None:
        repository = InMemoryListingRepository()
        await repository.upsert_many([sample_listing])

        updated_listing = sample_listing.model_copy(update={"price_rub": 11_000_000})

        result = await repository.upsert_many([updated_listing])

        stored_listing = await repository.get_by_offer_id(sample_listing.offer_id)

        assert result.updated == 1
        assert result.inserted == 0
        assert result.unchanged == 0
        assert stored_listing == updated_listing

    asyncio.run(scenario())
