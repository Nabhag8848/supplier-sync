from __future__ import annotations

import asyncio

import httpx

SEARCH_PATH = "/v1/products/search"
MAX_SERVICE_UNAVAILABLE_ATTEMPTS = 3


class SupplierError(Exception):
    """Base class for supplier integration failures in the import engine."""


class SupplierHttpError(SupplierError):
    """Unexpected HTTP status from the supplier search API."""

    def __init__(self, response: httpx.Response) -> None:
        self.response = response
        self.status_code = response.status_code
        request = response.request
        super().__init__(
            f"supplier search returned HTTP {response.status_code} "
            f"for {request.method} {request.url}"
        )


class SupplierConnectionError(SupplierError):
    """Network or transport failure calling the supplier."""

    def __init__(self, *, url: str, cause: httpx.RequestError) -> None:
        self.cause = cause
        super().__init__(f"supplier request failed for {url}: {cause}")


class SupplierUnavailableExceeded(SupplierError):
    """503 persisted after the configured number of attempts for one page."""

    def __init__(self, *, attempts: int, response: httpx.Response) -> None:
        self.attempts = attempts
        self.response = response
        super().__init__(
            f"supplier unavailable (503) after {attempts} attempts "
            f"for {response.request.method} {response.request.url}"
        )


def _retry_after_seconds(response: httpx.Response, *, default: float) -> float:
    raw = response.headers.get("Retry-After")
    if not raw:
        return default
    try:
        return max(0.0, float(raw.strip()))
    except ValueError:
        return default


class SupplierSearchFetcher:
    """Resilient GET for ``/v1/products/search`` with 429 wait and 503 retry limits."""

    def __init__(
        self,
        http: httpx.AsyncClient,
        *,
        max_service_unavailable_attempts: int = MAX_SERVICE_UNAVAILABLE_ATTEMPTS,
        default_retry_after_seconds: float = 1.0,
    ) -> None:
        self._http = http
        self._max_service_unavailable_attempts = max_service_unavailable_attempts
        self._default_retry_after_seconds = default_retry_after_seconds

    async def fetch_page(self, params: dict[str, object]) -> httpx.Response:
        """Return a 200 response or raise a :class:`SupplierError`."""
        service_unavailable_attempts = 0
        while True:
            try:
                response = await self._http.get(SEARCH_PATH, params=params)
            except httpx.RequestError as exc:
                url = str(exc.request.url) if exc.request is not None else SEARCH_PATH
                raise SupplierConnectionError(url=url, cause=exc) from exc

            if response.status_code == 200:
                return response
            if response.status_code == 429:
                delay = _retry_after_seconds(
                    response,
                    default=self._default_retry_after_seconds,
                )
                print(
                    f"supplier rate limited (429); sleeping {delay}s then retrying",
                    flush=True,
                )
                await asyncio.sleep(delay)
                continue
            if response.status_code == 503:
                service_unavailable_attempts += 1
                if service_unavailable_attempts >= self._max_service_unavailable_attempts:
                    raise SupplierUnavailableExceeded(
                        attempts=service_unavailable_attempts,
                        response=response,
                    )
                print(
                    "supplier unavailable (503); "
                    f"attempt {service_unavailable_attempts}/"
                    f"{self._max_service_unavailable_attempts}; retrying",
                    flush=True,
                )
                continue
            raise SupplierHttpError(response)