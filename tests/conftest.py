import json
from pathlib import Path

import pytest

from yrp_ml_house.domain.listing import Listing
from yrp_ml_house.ingestion.yandex.mapper import map_page
from yrp_ml_house.ingestion.yandex.models import ListingPage

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FIXTURE_PATH = PROJECT_ROOT / "tests" / "fixtures" / "search_page_3.json"


@pytest.fixture(scope="session")
def raw_payload() -> dict:
    return json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def mapped_page(raw_payload: dict) -> ListingPage:
    return map_page(raw_payload, requested_page=3)


@pytest.fixture
def sample_listing(mapped_page: ListingPage) -> Listing:
    return mapped_page.listings[0].model_copy(deep=True)
