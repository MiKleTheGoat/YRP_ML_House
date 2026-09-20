from datetime import datetime, timezone
from typing import Any

from yrp_ml_house.domain.listing import Listing

from .models import ListingPage


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _as_int(value: Any) -> int:
    if value is None or isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _as_float(value: Any) -> float:
    if value is None or isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _as_str(value: Any) -> Any | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _absolute_url(value: Any) -> str | None:
    url = _as_str(value)

    if url is None:
        return None

    if url.startswith("//"):
        return f"https:{url}"

    if url.startswith("/"):
        return f"https://realty.yandex.ru{url}"

    return url


def _area_value(value: Any) -> float | None:
    return _as_float(_as_dict(value).get("value"))


def _enabled_keys(values: dict[str, Any]) -> list[str]:
    return sorted(key for key, enabled in values.items() if enabled is True)


def _optional_flag(values: dict[str, Any], key: str) -> bool | None:
    if key not in values:
        return None

    return bool(values[key])


def _nearest(
    items: Any,
    distance_key: str,
) -> dict[str, Any]:
    candidates: list[tuple[float, dict[str, Any]]] = []

    for item in _as_list(items):
        item_dict = _as_dict(item)
        distance = _as_float(item_dict.get(distance_key))

        if distance is not None:
            candidates.append((distance, item_dict))

    if not candidates:
        return {}

    return min(candidates, key=lambda candidate: candidate[0])[1]


def _travel_time_minutes(item: dict[str, Any]) -> int | None:
    for value in _as_list(item.get("timeDistanceList")):
        time_value = _as_int(_as_dict(value).get("time"))

        if time_value is not None:
            return time_value

    for key in ("timeOnFoot", "timeOnCar"):
        seconds = _as_float(item.get(key))

        if seconds is not None:
            return round(seconds / 60)

    return None


def _find_infrastructure_heatmap(location: dict[str, Any]) -> dict[str, Any]:
    for heatmap in _as_list(location.get("heatmaps")):
        heatmap_dict = _as_dict(heatmap)

        if heatmap_dict.get("name") == "infrastructure":
            return heatmap_dict

    return {}


def map_offer(
    entity: dict[str, Any],
    source_page: int | None = None,
    collected_at: datetime | None = None,
) -> Listing:
    offer_id = entity.get("offerId")

    if offer_id is None:
        raise ValueError("offerId is None")

    collected_at = collected_at or datetime.now(timezone.utc)

    price = _as_dict(entity.get("price"))
    nested_price = _as_dict(price.get("price"))

    apartment = _as_dict(entity.get("apartment"))
    house = _as_dict(entity.get("house"))
    building = _as_dict(entity.get("building"))
    location = _as_dict(entity.get("location"))
    point = _as_dict(location.get("point"))
    metro = _as_dict(location.get("metro"))
    station = _as_dict(location.get("station"))
    author = _as_dict(entity.get("author"))

    price_rub = _as_int(
        price.get("value")
        if price.get("value") is not None
        else nested_price.get("value")
    )

    area_total = _area_value(entity.get("area"))
    price_per_sqm = _as_float(price.get("valuePerPart"))

    if (
        price_per_sqm is None
        and price_rub is not None
        and area_total is not None
        and area_total > 0
    ):
        price_per_sqm = round(price_rub / area_total, 2)

    currency = _as_str(price.get("currency") or nested_price.get("currency"))

    if currency == "RUR":
        currency = "RUB"

    studio = bool(house.get("studio", False))
    rooms_total = _as_int(entity.get("roomsTotal"))

    if rooms_total is None and studio:
        rooms_total = 0

    room_areas = [
        area
        for item in _as_list(entity.get("roomSpace"))
        if (area := _area_value(item)) is not None
    ]
    floors = _as_list(entity.get("floorsOffered"))
    floor = _as_int(floors[0]) if floors else None

    apartment_improvements_map = _as_dict(apartment.get("improvements"))

    building_improvements_map = {
        **_as_dict(building.get("improvements")),
        **_as_dict(building.get("buildingImprovementsMap")),
    }

    structured_address = _as_dict(location.get("structuredAddress"))

    address_components = [
        value
        for component in _as_list(structured_address.get("component"))
        if (value := _as_str(_as_dict(component).get("value"))) is not None
    ]

    metro_names = [
        name
        for item in _as_list(location.get("metroList"))
        if (name := _as_str(_as_dict(item).get("name"))) is not None
    ]

    nearest_park = _nearest(
        location.get("parks"),
        "distanceOnFoot",
    )

    nearest_pond = _nearest(
        location.get("ponds"),
        "distanceOnFoot",
    )

    nearest_school = _nearest(
        location.get("schools"),
        "distanceOnFoot",
    )

    nearest_airport = _nearest(
        location.get("airports"),
        "distanceOnCar",
    )

    city_center = _nearest(
        location.get("cityCenter"),
        "distance",
    )

    infrastructure = _find_infrastructure_heatmap(location)

    raw_photos = [
        url
        for value in _as_list(entity.get("mainImages"))
        if (url := _absolute_url(value)) is not None
    ]

    photo_urls = list(dict.fromkeys(raw_photos))

    tags = [
        title
        for tag in _as_list(entity.get("tags"))
        if (title := _as_str(_as_dict(tag).get("title"))) is not None
    ]

    remote_review = _as_dict(entity.get("remoteReview"))

    return Listing(
        collected_at=collected_at,
        source_page=source_page,
        offer_id=str(offer_id),
        url=_absolute_url(entity.get("url")),
        offer_category=_as_str(entity.get("offerCategory")),
        offer_type=_as_str(entity.get("offerType")),
        flat_type=_as_str(entity.get("flatType")),
        price_rub=price_rub,
        previous_price_rub=_as_int(price.get("previous")),
        price_per_sqm=price_per_sqm,
        currency=currency,
        price_trend=_as_str(price.get("trend")),
        has_price_history=bool(price.get("hasPriceHistory", False)),
        min_mortgage_payment_rub=_as_int(price.get("minMonthlyMortgagePayment")),
        area_total_sqm=area_total,
        area_living_sqm=_area_value(entity.get("livingSpace")),
        area_kitchen_sqm=_area_value(entity.get("kitchenSpace")),
        room_areas_sqm=room_areas,
        rooms_total=rooms_total,
        floor=floor,
        floors_total=_as_int(entity.get("floorsTotal")),
        ceiling_height_m=_as_float(entity.get("ceilingHeight")),
        open_plan=bool(entity.get("openPlan", False)),
        studio=studio,
        apartment_type=_as_str(building.get("apartmentType")),
        renovation=_as_str(apartment.get("renovation")),
        decoration=_as_str(apartment.get("decoration")),
        balcony_type=_as_str(house.get("balconyType")),
        bathroom_unit=_as_str(house.get("bathroomUnit")),
        window_view=_as_str(house.get("windowView")),
        apartment_improvements=_enabled_keys(apartment_improvements_map),
        building_id=_as_str(building.get("buildingId")),
        house_id=_as_str(building.get("houseId")),
        residential_complex_id=_as_str(building.get("siteId")),
        residential_complex_name=_as_str(building.get("siteName")),
        residential_complex_display_name=_as_str(building.get("siteDisplayName")),
        house_name=_as_str(building.get("houseReadableName")),
        building_year=_as_int(building.get("builtYear")),
        building_quarter=_as_int(building.get("builtQuarter")),
        building_state=_as_str(building.get("buildingState")),
        building_type=_as_str(building.get("buildingType")),
        building_series=_as_str(building.get("buildingSeries")),
        heating_type=_as_str(building.get("heatingType")),
        parking_type=_as_str(building.get("parkingType")),
        flats_count=_as_int(building.get("flatsCount")),
        porches_count=_as_int(building.get("porchesCount")),
        has_lift=_optional_flag(building_improvements_map, "LIFT"),
        has_security=_optional_flag(
            building_improvements_map,
            "SECURITY",
        ),
        is_guarded=_optional_flag(
            building_improvements_map,
            "GUARDED",
        ),
        has_rubbish_chute=_optional_flag(
            building_improvements_map,
            "RUBBISH_CHUTE",
        ),
        building_improvements=_enabled_keys(building_improvements_map),
        address=_as_str(location.get("address")),
        geocoder_address=_as_str(location.get("geocoderAddress")),
        street_address=_as_str(location.get("streetAddress")),
        address_components=address_components,
        latitude=_as_float(point.get("latitude")),
        longitude=_as_float(point.get("longitude")),
        coordinate_precision=_as_str(point.get("precision")),
        location_rgid=_as_int(location.get("rgid")),
        location_geo_id=_as_int(location.get("geoId")),
        settlement_rgid=_as_int(location.get("settlementRgid")),
        settlement_geo_id=_as_int(location.get("settlementGeoId")),
        populated_rgid=_as_int(location.get("populatedRgid")),
        metro_name=_as_str(metro.get("name")),
        metro_geo_id=_as_int(metro.get("metroGeoId")),
        metro_transport=_as_str(metro.get("metroTransport")),
        metro_time_min=_as_int(metro.get("timeToMetro")),
        metro_min_time_min=_as_int(metro.get("minTimeToMetro")),
        metro_latitude=_as_float(metro.get("latitude")),
        metro_longitude=_as_float(metro.get("longitude")),
        metro_names=list(dict.fromkeys(metro_names)),
        railway_station_name=_as_str(station.get("name")),
        railway_station_distance_km=_as_float(station.get("distanceKm")),
        city_center_distance_m=_as_int(city_center.get("distance")),
        city_center_time_min=_travel_time_minutes(city_center),
        parks_nearby_count=len(_as_list(location.get("parks"))),
        nearest_park_name=_as_str(nearest_park.get("name")),
        nearest_park_distance_m=_as_int(nearest_park.get("distanceOnFoot")),
        ponds_nearby_count=len(_as_list(location.get("ponds"))),
        nearest_pond_name=_as_str(nearest_pond.get("name")),
        nearest_pond_distance_m=_as_int(nearest_pond.get("distanceOnFoot")),
        schools_nearby_count=len(_as_list(location.get("schools"))),
        nearest_school_name=_as_str(nearest_school.get("name")),
        nearest_school_distance_m=_as_int(nearest_school.get("distanceOnFoot")),
        nearest_airport_name=_as_str(nearest_airport.get("name")),
        nearest_airport_distance_m=_as_int(nearest_airport.get("distanceOnCar")),
        nearest_airport_time_min=_travel_time_minutes(nearest_airport),
        infrastructure_level=_as_int(infrastructure.get("level")),
        infrastructure_max_level=_as_int(infrastructure.get("maxLevel")),
        infrastructure_description=_as_str(infrastructure.get("description")),
        seller_id=_as_str(author.get("id")),
        seller_category=_as_str(author.get("category")),
        seller_name=_as_str(author.get("name")),
        seller_organization=_as_str(author.get("organization")),
        seller_agent_name=_as_str(author.get("agentName")),
        description=_as_str(entity.get("description")),
        photo_count=(_as_int(entity.get("totalImages")) or len(photo_urls)),
        main_photo_url=photo_urls[0] if photo_urls else None,
        photo_urls=photo_urls,
        tags=tags,
        active=bool(entity.get("active", True)),
        obsolete=bool(entity.get("obsolete", False)),
        premium=bool(entity.get("premium", False)),
        promoted=bool(entity.get("promoted", False)),
        raised=bool(entity.get("raised", False)),
        exclusive=bool(entity.get("exclusive", False)),
        suspicious=bool(entity.get("suspicious", False)),
        remote_review=bool(remote_review.get("onlineShow", False)),
        creation_date=entity.get("creationDate"),
        update_date=entity.get("updateDate"),
    )


def map_page(
    payload: dict[str, Any],
    requested_page: int,
) -> ListingPage:
    response = _as_dict(payload.get("response"))
    search = _as_dict(response.get("search"))
    offers = _as_dict(search.get("offers"))
    pager = _as_dict(offers.get("pager"))
    entities = offers.get("entities")

    if not isinstance(entities, list):
        raise ValueError("В JSON отсутствует response.search.offers.entities")

    collected_at = datetime.now(timezone.utc)

    listings = [
        map_offer(
            entity=entity,
            source_page=requested_page,
            collected_at=collected_at,
        )
        for entity in entities
        if isinstance(entity, dict)
    ]

    return ListingPage(
        requested_page=requested_page,
        api_page=_as_int(pager.get("page")),
        page_size=_as_int(pager.get("pageSize")),
        total_items=_as_int(pager.get("totalItems")),
        total_pages=_as_int(pager.get("totalPages")),
        collected_at=collected_at,
        listings=listings,
    )
