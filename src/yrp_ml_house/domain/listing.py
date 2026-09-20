from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class Listing(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
        str_strip_whitespace=True,
    )
    # OFFICIAL
    schema_version: str = "1.0.0 alpha"
    source: str = "yandex_realty"
    source_page: int | None = None
    collected_at: datetime

    # IDENTIFICATORS
    offer_id: str
    url: str | None = None
    offer_category: str | None = None
    offer_type: str | None = None
    flat_type: str | None = None

    # PARSING
    price_rub: int | None = Field(default=None, ge=0)
    previous_price_rub: int | None = Field(default=None, ge=0)
    price_per_sqm: float | None = Field(default=None, ge=0)
    currency: str | None = None
    price_trend: str | None = None
    has_price_history: bool = False
    min_mortgage_payment_rub: int | None = Field(default=None, ge=0)

    # PARAMETRES OF BLOCKS OF FLATS
    area_total_sqm: float | None = Field(default=None, gt=0)
    area_living_sqm: float | None = Field(default=None, ge=0)
    area_kitchen_sqm: float | None = Field(default=None, ge=0)
    room_areas_sqm: list[float] = Field(default_factory=list)

    rooms_total: int | None = Field(default=None, ge=0)
    floor: int | None = Field(default=None, ge=0)
    floors_total: int | None = Field(default=None, ge=0)
    ceiling_height_m: float | None = Field(default=None, gt=0)

    open_plan: bool = False
    studio: bool = False
    apartment_type: str | None = None
    renovation: str | None = None
    decoration: str | None = None
    balcony_type: str | None = None
    bathroom_unit: str | None = None
    window_view: str | None = None
    apartment_improvements: list[str] = Field(default_factory=list)

    # PARAMETRES OF HOUSE/ RESIDENTAL COMPLEX
    building_id: str | None = None
    house_id: str | None = None
    residential_complex_id: str | None = None
    residential_complex_name: str | None = None
    residential_complex_display_name: str | None = None
    house_name: str | None = None

    building_year: int | None = Field(default=None, ge=1700)
    building_quarter: int | None = Field(default=None, ge=1, le=4)
    building_state: str | None = None
    building_type: str | None = None
    building_series: str | None = None
    heating_type: str | None = None
    parking_type: str | None = None

    flats_count: int | None = Field(default=None, ge=0)
    porches_count: int | None = Field(default=None, ge=0)

    has_lift: bool | None = None
    has_security: bool | None = None
    is_guarded: bool | None = None
    has_rubbish_chute: bool | None = None
    building_improvements: list[str] = Field(default_factory=list)

    # ADRESS AND COORDINATES
    address: str | None = None
    geocoder_address: str | None = None
    street_address: str | None = None
    address_components: list[str] = Field(default_factory=list)

    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    coordinate_precision: str | None = None

    location_rgid: int | None = None
    location_geo_id: int | None = None
    settlement_rgid: int | None = None
    settlement_geo_id: int | None = None
    populated_rgid: int | None = None

    # UNDERGROUND (METRO)
    metro_name: str | None = None
    metro_geo_id: int | None = None
    metro_transport: str | None = None
    metro_time_min: int | None = Field(default=None, ge=0)
    metro_min_time_min: int | None = Field(default=None, ge=0)
    metro_latitude: float | None = Field(default=None, ge=-90, le=90)
    metro_longitude: float | None = Field(default=None, ge=-180, le=180)
    metro_names: list[str] = Field(default_factory=list)

    # RAIL STATION
    railway_station_name: str | None = None
    railway_station_distance_km: float | None = Field(default=None, ge=0)

    # DISTANCE TO THE CENTER
    city_center_distance_m: int | None = Field(default=None, ge=0)
    city_center_time_min: int | None = Field(default=None, ge=0)

    # INFRASTRUCTURE
    parks_nearby_count: int = Field(default=0, ge=0)
    nearest_park_name: str | None = None
    nearest_park_distance_m: int | None = Field(default=None, ge=0)

    ponds_nearby_count: int = Field(default=0, ge=0)
    nearest_pond_name: str | None = None
    nearest_pond_distance_m: int | None = Field(default=None, ge=0)

    schools_nearby_count: int = Field(default=0, ge=0)
    nearest_school_name: str | None = None
    nearest_school_distance_m: int | None = Field(default=None, ge=0)

    nearest_airport_name: str | None = None
    nearest_airport_distance_m: int | None = Field(default=None, ge=0)
    nearest_airport_time_min: int | None = Field(default=None, ge=0)

    infrastructure_level: int | None = Field(default=None, ge=0)
    infrastructure_max_level: int | None = Field(default=None, ge=0)
    infrastructure_description: str | None = None

    # SELLER
    seller_id: str | None = None
    seller_category: str | None = None
    seller_name: str | None = None
    seller_organization: str | None = None
    seller_agent_name: str | None = None

    # TEXT AND DESCRIPTION
    description: str | None = None
    photo_count: int = Field(default=0, ge=0)
    main_photo_url: str | None = None
    photo_urls: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)

    # STAGE OF LISTING
    active: bool = True
    obsolete: bool = False
    premium: bool = False
    promoted: bool = False
    raised: bool = False
    exclusive: bool = False
    suspicious: bool = False
    remote_review: bool = False

    creation_date: datetime | None = None
    update_date: datetime | None = None
