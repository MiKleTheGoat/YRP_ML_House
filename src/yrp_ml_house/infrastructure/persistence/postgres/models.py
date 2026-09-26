from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Float,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from yrp_ml_house.infrastructure.persistence.postgres.base import Base


class ListingRecord(Base):
    __tablename__ = "listings"

    __table_args__ = (
        UniqueConstraint("source", "offer_id", name="uq_listings_source_offer_id"),
        CheckConstraint(
            "price_rub >= 0",
            name="ck_listings_price_rub_nonnegative",
        ),
        CheckConstraint(
            "area_total_sqm > 0",
            name="ck_listings_area_total_sqm_positive",
        ),
        CheckConstraint(
            "latitude BETWEEN -90 AND 90", name="ck_listings_latitude_range"
        ),
        CheckConstraint(
            "longitude BETWEEN -180 AND 180", name="ck_listings_longitude_range"
        ),
    )
    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )
    source: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )
    offer_id: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
    )
    collected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    price_rub: Mapped[int | None] = mapped_column(
        BigInteger,
        nullable=True,
    )
    area_total_sqm: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )
    latitude: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )
    longitude: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )
