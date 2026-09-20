from collections.abc import Sequence

from yrp_ml_house.application.ports.listing_repository import (
    UpsertListingsResult,
)
from yrp_ml_house.domain.listing import Listing


class InMemoryListingRepository:
    def __init__(self) -> None:
        self._listings: dict[str, Listing] = {}

    async def upsert_many(
        self,
        listings: Sequence[Listing],
    ) -> UpsertListingsResult:
        inserted = 0
        updated = 0
        unchanged = 0

        for listing in listings:
            existing = self._listings.get(listing.offer_id)

            if existing is None:
                inserted += 1
            elif existing == listing:
                unchanged += 1
            else:
                updated += 1

            self._listings[listing.offer_id] = listing
        return UpsertListingsResult(
            inserted=inserted,
            updated=updated,
            unchanged=unchanged,
        )

    async def get_by_offer_id(
        self,
        offer_id: str,
    ) -> Listing | None:
        return self._listings.get(offer_id)
