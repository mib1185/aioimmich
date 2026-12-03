"""Tests for the aioimmich response cache."""

from __future__ import annotations

import asyncio
import hashlib
import json
import re
from collections.abc import Callable
from typing import Any
from uuid import UUID

import pytest
from aiointercept import CallbackResult, aiointercept
from yarl import URL

from aioimmich import Immich
from aioimmich.const import CACHE_MAX_ENTRIES, CACHE_MAX_RESPONSE_SIZE

from .const import MOCK_DATA, MOCK_IMMICH_HOST

BASE_URL = f"https://{MOCK_IMMICH_HOST}:2283/api"
PERSON = json.loads(MOCK_DATA["people/6176838a-ac5a-4d1f-9a35-91c591d962d8"]["body"])
SERVER_ABOUT_BODY = MOCK_DATA["server/about"]["body"].encode()

# more distinct requests than any sane cache limit
MANY = 500


def _etag(body: bytes) -> str:
    """Return a weak ETag like the one Immich (express) sends."""
    return f'W/"{hashlib.sha1(body).hexdigest()}"'


def _etag_responder(
    body_for: Callable[[URL], bytes],
    sent_if_none_match: list[str | None],
    content_type: str = "application/json",
) -> Callable[..., CallbackResult]:
    """Answer with an ETag and honour If-None-Match like the Immich server."""

    def callback(url: URL, **kwargs: Any) -> CallbackResult:
        body = body_for(url)
        etag = _etag(body)
        if_none_match = kwargs["headers"].get("If-None-Match")
        sent_if_none_match.append(if_none_match)
        if if_none_match == etag:
            return CallbackResult(status=304, body=b"", headers={"ETag": etag})
        return CallbackResult(
            status=200, body=body, content_type=content_type, headers={"ETag": etag}
        )

    return callback


def _about_body(size: int) -> bytes:
    """Return a server/about payload of exactly size bytes."""
    about = json.loads(SERVER_ABOUT_BODY)
    padding = size - len(json.dumps({**about, "padding": ""}).encode())
    return json.dumps({**about, "padding": "x" * padding}).encode()


def _person_body(url: URL) -> bytes:
    """Return a person payload for the id in the url."""
    return json.dumps({**PERSON, "id": url.path.rsplit("/", 1)[-1]}).encode()


def _thumbnail_body(url: URL) -> bytes:
    """Return a fake jpeg for the url."""
    return b"\xff\xd8" + str(url).encode()


async def _setup(
    mock_aiointercept: aiointercept,
    mock_immich: Immich,
    about_callback: Callable[..., Any] | None = None,
    about_body: Callable[[URL], bytes] = lambda _: SERVER_ABOUT_BODY,
) -> dict[str, list[str | None]]:
    """Register etag aware endpoints and set up the api.

    Returns the If-None-Match header values the server received per endpoint.
    """
    sent: dict[str, list[str | None]] = {"about": [], "people": [], "thumbnail": []}
    mock_aiointercept.get(
        f"{BASE_URL}/server/version",
        body=json.dumps({"major": 3, "minor": 0, "patch": 0}),
    )
    mock_aiointercept.get(
        f"{BASE_URL}/server/about",
        callback=about_callback or _etag_responder(about_body, sent["about"]),
        repeat=True,
    )
    mock_aiointercept.get(
        re.compile(rf"^{re.escape(BASE_URL)}/people/[0-9a-f-]+$"),
        callback=_etag_responder(_person_body, sent["people"]),
        repeat=True,
    )
    mock_aiointercept.get(
        re.compile(rf"^{re.escape(BASE_URL)}/assets/[0-9a-f-]+/thumbnail\?.*$"),
        callback=_etag_responder(_thumbnail_body, sent["thumbnail"], "image/jpeg"),
        repeat=True,
    )
    await mock_immich.async_setup()
    return sent


async def _browse(immich: Immich, start: int, count: int) -> None:
    """Request distinct thumbnails and people, like browsing a media library."""
    for i in range(start, start + count):
        await immich.assets.async_view_asset(str(UUID(int=i)))
        await immich.people.async_get_person_by_id(str(UUID(int=i)))


async def test_cache_stays_bounded(mock_aiointercept, mock_immich):
    """Test the cache does not grow with the number of distinct requests."""
    await _setup(mock_aiointercept, mock_immich)
    cache = mock_immich.api.cache

    await _browse(mock_immich, 0, MANY)
    size_after_first_batch = len(cache)

    await _browse(mock_immich, MANY, MANY)

    assert len(cache) == size_after_first_batch
    assert len(cache) <= CACHE_MAX_ENTRIES
    # every entry kept must be able to answer a 304
    assert all(
        entry.etag is not None and entry.result is not None for entry in cache.values()
    )


async def test_not_modified_returns_cached_result(mock_aiointercept, mock_immich):
    """Test a polled endpoint still gets 304 and returns the cached result."""
    sent = await _setup(mock_aiointercept, mock_immich)

    first = await mock_immich.server.async_get_about_info()
    # thumbnails can't be served from a 304, so they must not push out entries
    for i in range(MANY):
        await mock_immich.assets.async_view_asset(str(UUID(int=i)))
    second = await mock_immich.server.async_get_about_info()

    assert sent["about"] == [None, _etag(SERVER_ABOUT_BODY)]
    assert second == first


async def test_not_modified_keeps_polled_entry_cached(mock_aiointercept, mock_immich):
    """Test a 304 marks the entry as recently used, so polling keeps it cached."""
    sent = await _setup(mock_aiointercept, mock_immich)
    etag = _etag(SERVER_ABOUT_BODY)

    await mock_immich.server.async_get_about_info()
    for i in range(CACHE_MAX_ENTRIES - 1):
        await mock_immich.people.async_get_person_by_id(str(UUID(int=i)))
    # cache is full now, the poll answered with 304 must make the entry the newest
    await mock_immich.server.async_get_about_info()
    await mock_immich.people.async_get_person_by_id(str(UUID(int=MANY)))
    await mock_immich.server.async_get_about_info()

    assert sent["about"] == [None, etag, etag]


async def test_not_modified_without_cached_entry(mock_aiointercept, mock_immich):
    """Test a 304 for a request without cached entry returns no result."""

    def about_callback(url: URL, **kwargs: Any) -> CallbackResult:
        """Answer 304 although no If-None-Match was sent."""
        assert kwargs["headers"].get("If-None-Match") is None
        return CallbackResult(status=304, body=b"")

    await _setup(mock_aiointercept, mock_immich, about_callback)

    assert await mock_immich.api.async_do_request("server/about") is None
    assert not mock_immich.api.cache


async def test_binary_response_does_not_send_if_none_match(
    mock_aiointercept, mock_immich
):
    """Test a response whose result is not kept never sends If-None-Match."""
    sent = await _setup(mock_aiointercept, mock_immich)
    asset_id = str(UUID(int=1))

    first = await mock_immich.assets.async_view_asset(asset_id)
    second = await mock_immich.assets.async_view_asset(asset_id)

    assert sent["thumbnail"] == [None, None]
    assert first == second
    assert first.startswith(b"\xff\xd8")


@pytest.mark.parametrize(
    ("size", "cached"),
    [(CACHE_MAX_RESPONSE_SIZE, True), (CACHE_MAX_RESPONSE_SIZE + 1, False)],
)
async def test_response_size_limit(mock_aiointercept, mock_immich, size, cached):
    """Test a response larger than the size limit is not cached."""
    body = _about_body(size)
    sent = await _setup(mock_aiointercept, mock_immich, about_body=lambda _: body)

    first = await mock_immich.server.async_get_about_info()
    second = await mock_immich.server.async_get_about_info()

    assert sent["about"] == [None, _etag(body) if cached else None]
    assert second == first


async def test_response_growing_over_size_limit_drops_entry(
    mock_aiointercept, mock_immich
):
    """Test the entry is dropped once the response grows over the size limit."""
    bodies = [SERVER_ABOUT_BODY, _about_body(CACHE_MAX_RESPONSE_SIZE + 1)]
    sent = await _setup(mock_aiointercept, mock_immich, about_body=lambda _: bodies[0])

    await mock_immich.server.async_get_about_info()
    bodies.pop(0)
    large = await mock_immich.server.async_get_about_info()
    again = await mock_immich.server.async_get_about_info()

    assert sent["about"] == [None, _etag(SERVER_ABOUT_BODY), None]
    assert again == large


async def test_evicted_entry_does_not_send_if_none_match(
    mock_aiointercept, mock_immich
):
    """Test an evicted entry is requested again without If-None-Match."""
    sent = await _setup(mock_aiointercept, mock_immich)

    first = await mock_immich.server.async_get_about_info()
    await _browse(mock_immich, 0, MANY)
    second = await mock_immich.server.async_get_about_info()

    assert sent["about"] == [None, None]
    assert second == first


async def test_not_modified_after_eviction_in_flight(mock_aiointercept, mock_immich):
    """Test a 304 still returns the result if the entry was evicted meanwhile."""
    etag = _etag(SERVER_ABOUT_BODY)
    received = asyncio.Event()
    release = asyncio.Event()

    async def about_callback(url: URL, **kwargs: Any) -> CallbackResult:
        """Answer 200 first, then hold back the 304 until the test releases it."""
        if kwargs["headers"].get("If-None-Match") != etag:
            return CallbackResult(body=SERVER_ABOUT_BODY, headers={"ETag": etag})
        received.set()
        await release.wait()
        return CallbackResult(status=304, body=b"", headers={"ETag": etag})

    await _setup(mock_aiointercept, mock_immich, about_callback)

    first = await mock_immich.server.async_get_about_info()
    pending = asyncio.create_task(mock_immich.server.async_get_about_info())
    await received.wait()
    # the entry is pushed out while its revalidation is still in flight
    await _browse(mock_immich, 0, MANY)
    release.set()

    assert await pending == first
