"""aioimmich api."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from aiohttp import ClientResponse, StreamReader
from aiohttp.client import ClientSession

from .const import CACHE_MAX_ENTRIES, CACHE_MAX_RESPONSE_SIZE, CONNECT_ERRORS, LOGGER
from .exceptions import (
    ImmichError,
    ImmichForbiddenError,
    ImmichMissingSetup,
    ImmichNotFoundError,
    ImmichUnauthorizedError,
)

if TYPE_CHECKING:
    from .server.models import ImmichServerVersion


@dataclass
class CacheEntry:
    """Representation of response cache entry."""

    etag: str | None
    result: dict | list | None


class ImmichApi:
    """immich api."""

    def __init__(
        self,
        aiohttp_session: ClientSession,
        api_key: str,
        device_id: str,
        host: str,
        port: int = 2283,
        use_ssl: bool = True,
    ) -> None:
        """Immich api init."""
        self.session: ClientSession = aiohttp_session
        self.api_key = api_key
        self.base_url = f"{'https' if use_ssl else 'http'}://{host}:{port}/api"
        self.cache: dict[str, CacheEntry] = {}
        self.device_id = device_id
        self._version: ImmichServerVersion | None = None

    @property
    def version(self) -> ImmichServerVersion:
        """Get server version."""
        if self._version is None:
            raise ImmichMissingSetup
        return self._version

    async def async_do_request(
        self,
        end_point: str,
        params: dict | None = None,
        data: dict | None = None,
        raw_data: dict | None = None,
        method: str = "GET",
        application: str = "json",
        raw_response_content: bool = False,
        raw_response: bool = False,
        extra_headers: dict[str, str] | None = None,
    ) -> list | dict | bytes | StreamReader | ClientResponse | None:
        """Perform the request and handle errors.

        With `raw_response` the `aiohttp.ClientResponse` of a successful request is
        returned as is. The caller owns it and must release it, e.g. with
        `async with response:`, otherwise the connection is not returned to the
        connection pool of the session.
        """
        if self._version is None and end_point != "server/version":
            raise ImmichMissingSetup

        headers = {"Accept": f"application/{application}", "x-api-key": self.api_key}
        if extra_headers:
            headers.update(extra_headers)
        url = f"{self.base_url}/{end_point}"

        cache_key = f"{method}_{end_point}_{params}"
        cache_entry = self.cache.get(cache_key)
        if cache_entry is not None and (etag := cache_entry.etag) is not None:
            headers.update({"If-None-Match": etag})

        LOGGER.debug(
            "REQUEST url: %s params: %s data: %s headers: %s",
            url,
            params,
            data,
            {**headers, "x-api-key": "**********"},
        )

        try:
            resp = await self.session.request(
                method, url, params=params, json=data, data=raw_data, headers=headers
            )
            LOGGER.debug("RESPONSE headers: %s", dict(resp.headers))
            if resp.status == 304:  # 304 = not modified
                LOGGER.debug("RESPONSE from cache")
                if cache_entry is None:
                    return None
                self._cache_store(cache_key, cache_entry)
                return cache_entry.result

            if 200 <= resp.status < 300:
                if raw_response:
                    LOGGER.debug("RESPONSE as raw response")
                    return resp
                if raw_response_content:
                    LOGGER.debug("RESPONSE as stream")
                    return resp.content
                if application == "json":
                    body = await resp.read()
                    result = await resp.json()
                    etag = resp.headers.get("Etag")
                    if etag is not None and len(body) <= CACHE_MAX_RESPONSE_SIZE:
                        self._cache_store(cache_key, CacheEntry(etag, result))
                    else:
                        # don't keep revalidating an older version of this response
                        self.cache.pop(cache_key, None)
                    LOGGER.debug("RESPONSE: %s", result)
                    return result
                LOGGER.debug("RESPONSE as bytes")
                return await resp.read()

            err_result = await resp.json()
            if correlation_id := resp.headers.get("X-Correlation-ID"):
                err_result["correlationId"] = correlation_id

            LOGGER.debug("RESPONSE %s", err_result)
            if resp.status == 400:
                raise ImmichError(err_result)
            if resp.status == 401:
                raise ImmichUnauthorizedError(err_result)
            if resp.status == 403:
                raise ImmichForbiddenError(err_result)
            if resp.status == 404:
                raise ImmichNotFoundError(err_result)
            return resp.raise_for_status()

        except CONNECT_ERRORS as err:
            LOGGER.debug("connection error", exc_info=True)
            LOGGER.error(
                "Error while getting data: %s: %s",
                err.__class__.__name__,
                err.__class__.__cause__,
            )
            raise err

    def _cache_store(self, cache_key: str, cache_entry: CacheEntry) -> None:
        """Store an entry as most recently used and evict the least recently used.

        Only JSON results with an ETag and within the size limit get an entry, so
        If-None-Match is never sent for a result that is not kept. Entries are
        replaced, never changed, so a request waiting for a 304 still has the result
        it revalidates.
        """
        self.cache.pop(cache_key, None)
        self.cache[cache_key] = cache_entry
        while len(self.cache) > CACHE_MAX_ENTRIES:
            del self.cache[next(iter(self.cache))]


class ImmichSubApi:
    """immich sub api."""

    def __init__(self, api: ImmichApi) -> None:
        """Immich sub api init."""
        self.api = api
