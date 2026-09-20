import asyncio
from types import TracebackType
from typing import Any, Self

import httpx
from pydantic import BaseModel, ConfigDict, Field

from .filters import SearchFilters

BASE_URL = "https://realty.yandex.ru/gate/react-page/get/"

PROVIDERS = ("offers-stats", "react-search-data", "search")

RETRYABLE_STATUS_CODES = {
    500,
    502,
    503,
    504,
}


class YandexRealtyClientError(RuntimeError):
    """Базовая ошибка HTTP-клиента."""


class NetworkError(YandexRealtyClientError):
    """Сетевая ошибка или timeout."""


class AccessDeniedError(YandexRealtyClientError):
    """Сервис запретил доступ."""


class RateLimitError(YandexRealtyClientError):
    """Сервис ограничил частоту запросов."""


class ResponseFormatError(YandexRealtyClientError):
    """Ответ не соответствует ожидаемому формату JSON."""


class UnexpectedStatusError(YandexRealtyClientError):
    def __init__(self, status_code: int) -> None:
        self.status_code = status_code

        super().__init__(f"Неожиданный HTTP-статус: {status_code}")


class ClientConfig(BaseModel):
    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )
    rgid: int = Field(
        default=587795,
        gt=0,
    )
    offer_type: str = "SELL"
    category: str = "APARTMENT"

    timeout_seconds: float = Field(
        default=20.0,
        gt=0,
    )

    max_retries: int = Field(default=2, ge=0, le=5)
    backoff_base_seconds: float = Field(
        default=0.5,
        ge=0,
    )
    filters: SearchFilters = Field(
        default_factory=SearchFilters,
    )


class YandexRealtyClient:
    def __init__(
        self,
        config: ClientConfig | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.config = config or ClientConfig()

        self._client = httpx.AsyncClient(
            base_url=BASE_URL,
            headers={
                "Accept": "application/json",
                "Referer": "https://realty.yandex.ru/",
                "User-Agent": "YandexRealtyParserTest/0.1",
            },
            timeout=httpx.Timeout(
                self.config.timeout_seconds,
            ),
            limits=httpx.Limits(
                max_connections=2,
                max_keepalive_connections=1,
            ),
            transport=transport,
            follow_redirects=False,
        )

    @property
    def is_closed(self) -> bool:
        return self._client.is_closed

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exception_type: type[BaseException] | None,
        exception: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        await self._client.aclose()

    async def fetch_page(self, page: int) -> dict[str, Any]:
        response = await self._request_page(page)

        return self._decode_response(response)

    async def _request_page(
        self,
        page: int,
    ) -> httpx.Response:
        params = self._build_params(page)

        for attempt in range(self.config.max_retries + 1):
            try:
                response = await self._client.get(
                    "",
                    params=params,
                )
            except (
                httpx.TimeoutException,
                httpx.TransportError,
            ) as error:
                if attempt >= self.config.max_retries:
                    raise NetworkError(
                        "Couldnt get the page after many attempts"
                    ) from error
                delay = self._backoff_delay(attempt)
                await asyncio.sleep(delay)
                continue
            if response.status_code == 403:
                raise AccessDeniedError("No access: HTTP 403")
            if response.status_code == 429:
                raise RateLimitError("Rate limit exceeded: HTTP 429")
            if response.status_code in RETRYABLE_STATUS_CODES:
                if attempt >= self.config.max_retries:
                    raise UnexpectedStatusError(response.status_code)
                delay = self._backoff_delay(attempt)
                await asyncio.sleep(delay)
                continue
            if response.status_code != 200:
                raise UnexpectedStatusError(response.status_code)
            return response
        raise RuntimeError("Unreachable state of the repetition cycle")

    def _build_params(
        self,
        page: int,
    ) -> list[tuple[str, str]]:
        if page < 1:
            raise ValueError("page must be greater than 0")
        params = [
            ("page", str(page)),
            ("rgid", str(self.config.rgid)),
            ("type", str(self.config.offer_type)),
            ("category", str(self.config.category)),
            ("_pageType", "search"),
        ]

        params.extend(self.config.filters.to_query_params())

        params.extend(("_providers", provider) for provider in PROVIDERS)

        return params

    @staticmethod
    def _decode_response(response: httpx.Response) -> dict[str, Any]:
        content_type = response.headers.get(
            "Content-Type",
            "",
        ).lower()

        if "application/json" not in content_type:
            raise ResponseFormatError(
                f"Waiting for application/json, but got other, status:, \
                                      {response.status_code}"
            )

        try:
            payload = response.json()
        except ValueError as error:
            raise ResponseFormatError(
                "Answer got json was damaged",
            ) from error

        if not isinstance(payload, dict):
            raise ResponseFormatError(
                "root in json was damaged",
            )

        response_data = payload.get("response")

        if not isinstance(response_data, dict):
            raise ResponseFormatError(
                "Json doesnt have response",
            )

        search_data = response_data.get("search")

        if not isinstance(search_data, dict):
            raise ResponseFormatError(
                "Json doesnt have search",
            )

        offers_data = search_data.get("offers")
        if not isinstance(offers_data, dict):
            raise ResponseFormatError(
                "Json doesnt have offers",
            )

        entities_data = offers_data.get("entities")
        if not isinstance(entities_data, list):
            raise ResponseFormatError(
                "Json doesnt have entities",
            )

        return payload

    def _backoff_delay(
        self,
        attempt: int,
    ) -> float:
        return self.config.backoff_base_seconds * (2**attempt)
