from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

RoomCount = Annotated[int, Field(ge=0, le=5)]


class SearchFilters(BaseModel):
    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )

    price_min: int | None = Field(default=None, ge=0)
    price_max: int | None = Field(default=None, ge=0)

    area_min: float | None = Field(default=None, ge=0)
    area_max: float | None = Field(default=None, ge=0)

    rooms_total: tuple[RoomCount, ...] = ()

    @model_validator(mode="after")
    def validate_ranges(self) -> Self:
        if (
            self.price_max is not None
            and self.price_min is not None
            and self.price_max < self.price_min
        ):
            raise ValueError("price_min must be less than price_max")

        if (
            self.area_max is not None
            and self.area_min is not None
            and self.area_max < self.area_min
        ):
            raise ValueError("area_min must be less than area_max")

        if len(self.rooms_total) != len(set(self.rooms_total)):
            raise ValueError("rooms_total must be unique")

        return self

    def to_query_params(self) -> list[tuple[str, str]]:
        params: list[tuple[str, str]] = []

        if self.price_min is not None:
            params.append(("priceMin", str(self.price_min)))

        if self.price_max is not None:
            params.append(("priceMax", str(self.price_max)))

        if self.area_min is not None:
            params.append(("areaMin", str(self.area_min)))

        if self.area_max is not None:
            params.append(("areaMax", str(self.area_max)))

        params.extend(("roomsTotal", str(room)) for room in self.rooms_total)

        return params
