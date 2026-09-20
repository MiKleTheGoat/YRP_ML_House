import asyncio

import httpx
import pytest

from yrp_ml_house.ingestion.yandex.client import (
    PROVIDERS,
    AccessDeniedError,
    ClientConfig,
    NetworkError,
    RateLimitError,
    ResponseFormatError,
    UnexpectedStatusError,
    YandexRealtyClient,
)
from yrp_ml_house.ingestion.yandex.filters import SearchFilters


def test_fetch_page_valid_json() -> None:
    payload = {
        "response": {
            "search": {
                "offers": {
                    "entities": [],
                }
            }
        }
    }

    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code=200, json=payload)

    async def scenario() -> None:
        transport = httpx.MockTransport(handler)
        config = ClientConfig(
            max_retries=0,
        )

        async with YandexRealtyClient(
            config=config,
            transport=transport,
        ) as client:
            result = await client.fetch_page(1)

        assert result == payload
        assert client.is_closed is True

    asyncio.run(scenario())


def test_fetch_page_raises_access_denied_error_on_403() -> None:
    request_count = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal request_count
        request_count += 1

        return httpx.Response(status_code=403)

    async def scenario() -> None:
        transport = httpx.MockTransport(handler)
        config = ClientConfig(
            max_retries=2,
        )

        with pytest.raises(AccessDeniedError, match="403"):
            async with YandexRealtyClient(
                config=config,
                transport=transport,
            ) as client:
                await client.fetch_page(1)

        assert client.is_closed is True

    asyncio.run(scenario())
    assert request_count == 1


def test_fetch_page_raises_rate_limit_error_on_429() -> None:
    request_count = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal request_count
        request_count += 1
        return httpx.Response(
            status_code=429,
            headers={
                "Retry-After": "60",
            },
        )

    async def scenario() -> None:
        transport = httpx.MockTransport(handler)

        with pytest.raises(RateLimitError, match="429"):
            async with YandexRealtyClient(
                transport=transport,
            ) as client:
                await client.fetch_page(1)
        assert client.is_closed is True

    asyncio.run(scenario())
    assert request_count == 1


def test_fetch_page_retries_timeout_and_raises_network_error() -> None:
    request_count = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal request_count
        request_count += 1

        raise httpx.ReadTimeout(
            "Server answered non in time",
            request=request,
        )

    async def scenario() -> None:
        transport = httpx.MockTransport(handler)
        config = ClientConfig(
            max_retries=2,
            backoff_base_seconds=0,
        )
        with pytest.raises(
            NetworkError,
            match="many attempts",
        ):
            async with YandexRealtyClient(
                config=config,
                transport=transport,
            ) as client:
                await client.fetch_page(1)
        assert client.is_closed is True

    asyncio.run(scenario())
    assert request_count == 3


def test_fetch_page_retries_503_and_then_succeeds() -> None:
    requests_count = 0

    payload = {
        "response": {
            "search": {
                "offers": {
                    "entities": [],
                }
            }
        }
    }

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal requests_count
        requests_count += 1

        if requests_count == 1:
            return httpx.Response(
                status_code=503,
            )

        return httpx.Response(
            status_code=200,
            json=payload,
        )

    async def scenario() -> None:
        transport = httpx.MockTransport(handler)
        config = ClientConfig(
            max_retries=2,
            backoff_base_seconds=0,
        )

        async with YandexRealtyClient(
            config=config,
            transport=transport,
        ) as client:
            result = await client.fetch_page(1)

        assert result == payload
        assert client.is_closed is True

    asyncio.run(scenario())

    assert requests_count == 2


def test_fetch_page_raises_uneqpected_error_status_after_503() -> None:
    request_count = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal request_count
        request_count += 1

        return httpx.Response(status_code=503)

    async def scenario() -> None:
        transport = httpx.MockTransport(handler)
        config = ClientConfig(
            max_retries=2,
            backoff_base_seconds=0,
        )
        with pytest.raises(
            UnexpectedStatusError,
        ) as error:
            async with YandexRealtyClient(
                config=config,
                transport=transport,
            ) as client:
                await client.fetch_page(1)
        assert error.value.status_code == 503
        assert client.is_closed is True

    asyncio.run(scenario())
    assert request_count == 3


def test_fetch_page_rejects_non_json_response() -> None:
    request_count = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal request_count
        request_count += 1

        return httpx.Response(
            status_code=200,
            headers={
                "Content-Type": "text/html",
            },
            text="<html>Service page</html>",
        )

    async def scenario() -> None:
        transport = httpx.MockTransport(handler)

        with pytest.raises(
            ResponseFormatError,
            match="application/json",
        ):
            async with YandexRealtyClient(
                transport=transport,
            ) as client:
                await client.fetch_page(1)
        assert client.is_closed is True

    asyncio.run(scenario())
    assert request_count == 1


def test_fetch_page_rejects_damaged_json() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status_code=200,
            headers={
                "Content-Type": "application/json",
            },
            content=b'{"response": broken}',
        )

    async def scenario() -> None:
        transport = httpx.MockTransport(handler)

        with pytest.raises(ResponseFormatError):
            async with YandexRealtyClient(
                transport=transport,
            ) as client:
                await client.fetch_page(1)

        assert client.is_closed is True

    asyncio.run(scenario())


@pytest.mark.parametrize(
    "payload",
    [
        [],
        {},
        {
            "response": {},
        },
        {
            "response": {
                "search": {},
            },
        },
        {
            "response": {
                "search": {
                    "offers": {},
                },
            },
        },
        {
            "response": {
                "search": {
                    "offers": {
                        "entities": {},
                    },
                },
            },
        },
    ],
    ids=[
        "root-is-not-dict",
        "response-is-missing",
        "search-is-missing",
        "offers-is-missing",
        "entities-is-missing",
        "entities-is-not-list",
    ],
)
def test_fetch_page_reject_invalid_json_structure(
    payload: object,
) -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status_code=200,
            json=payload,
        )

    async def scenario() -> None:
        transport = httpx.MockTransport(handler)

        with pytest.raises(ResponseFormatError):
            async with YandexRealtyClient(
                transport=transport,
            ) as client:
                await client.fetch_page(1)

        assert client.is_closed is True

    asyncio.run(scenario())


def test_fetch_page_sends_expected_query_params() -> None:
    payload = {
        "response": {
            "search": {
                "offers": {
                    "entities": [],
                }
            }
        }
    }

    async def handler(request: httpx.Request) -> httpx.Response:
        params = request.url.params

        assert params["page"] == "3"
        assert params["rgid"] == "587795"
        assert params["type"] == "SELL"
        assert params["category"] == "APARTMENT"
        assert params["_pageType"] == "search"

        assert params.get_list("_providers") == list(PROVIDERS)

        return httpx.Response(
            status_code=200,
            json=payload,
        )

    async def scenario() -> None:
        transport = httpx.MockTransport(handler)

        async with YandexRealtyClient(
            transport=transport,
        ) as client:
            await client.fetch_page(3)

        assert client.is_closed is True

    asyncio.run(scenario())


@pytest.mark.parametrize(
    "page",
    [0, -1],
)
def test_fetch_page_reject_invalid_number_of_page(page: int) -> None:
    request_count = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal request_count
        request_count += 1

        return httpx.Response(
            status_code=200,
            json={},
        )

    async def scenario() -> None:
        transport = httpx.MockTransport(handler)

        with pytest.raises(
            ValueError,
            match="greater than 0",
        ):
            async with YandexRealtyClient(
                transport=transport,
            ) as client:
                await client.fetch_page(page)

        assert client.is_closed is True

    asyncio.run(scenario())

    assert request_count == 0


def test_fetch_page_sends_search_filters() -> None:
    payload = {
        "response": {
            "search": {
                "offers": {
                    "entities": [],
                }
            }
        }
    }

    async def handler(request: httpx.Request) -> httpx.Response:
        params = request.url.params

        assert params["priceMin"] == "8000000"
        assert params["priceMax"] == "12000000"
        assert params["areaMin"] == "45.0"
        assert params.get_list("roomsTotal") == ["1", "2"]

        return httpx.Response(status_code=200, json=payload)

    async def scenario() -> None:
        transport = httpx.MockTransport(handler)

        config = ClientConfig(
            filters=SearchFilters(
                price_min=8_000_000,
                price_max=12_000_000,
                area_min=45.0,
                rooms_total=(1, 2),
            )
        )

        async with YandexRealtyClient(
            config=config,
            transport=transport,
        ) as client:
            await client.fetch_page(1)

    asyncio.run(scenario())
