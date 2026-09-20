from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from yrp_ml_house.domain.listing import Listing


class ListingPage(BaseModel):
    model_config = ConfigDict(extra="ignore")

    requested_page: int = Field(ge=1)
    api_page: int | None = Field(default=None, ge=0)
    page_size: int | None = Field(default=None, ge=0)
    total_pages: int | None = Field(default=None, ge=0)
    total_items: int | None = Field(default=None, ge=0)
    collected_at: datetime
    listings: list[Listing] = Field(default_factory=list)
