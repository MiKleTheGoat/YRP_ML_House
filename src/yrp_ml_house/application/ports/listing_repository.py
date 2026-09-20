from collections.abc import Sequence
from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field

from yrp_ml_house.domain.listing import Listing


class UpsertListingsResult(BaseModel):
    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )

    inserted: int = Field(ge=0)
    updated: int = Field(ge=0)
    unchanged: int = Field(ge=0)

    @property
    def processed(self) -> int:
        return self.inserted + self.updated + self.unchanged


class ListingRepository(Protocol):
    async def upsert_many(
        self,
        listings: Sequence[Listing],
    ) -> UpsertListingsResult: ...

    async def get_by_offer_id(
        self,
        offer_id: str,
    ) -> Listing | None: ...
