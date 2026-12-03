"""Tests for aioimmich."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock

import pytest
from aiohttp import ClientError
from yarl import URL

from aioimmich.exceptions import (
    ImmichError,
    ImmichForbiddenError,
    ImmichMissingSetup,
    ImmichNotFoundError,
    ImmichUnauthorizedError,
)
from aioimmich.server.models import ImmichServerVersion

from .const import MOCK_IMMICH_HOST

MOCK_VERSION_URL = f"https://{MOCK_IMMICH_HOST}:2283/api/server/version"


async def test_missing_setup(mock_immich_with_data, mock_immich):
    """Test missing setup errors."""
    mock_immich.async_setup = AsyncMock()
    api = await mock_immich_with_data()
    with pytest.raises(ImmichMissingSetup):
        await api.server.async_get_about_info()


async def test_errors(mock_immich_with_data):
    """Test api errors."""
    api = await mock_immich_with_data()

    with pytest.raises(ImmichError, match="Not found or no album.read access"):
        await api.albums.async_get_album_info("INVALID_ALBUM_ID")

    with pytest.raises(ImmichUnauthorizedError, match="Invalid API key"):
        await api.albums.async_get_album_info("INVALID_API_KEY")

    with pytest.raises(ImmichForbiddenError, match="Forbidden"):
        await api.albums.async_get_album_info("FORBIDDEN")

    with pytest.raises(ImmichNotFoundError, match="Not Found"):
        await api.albums.async_get_album_info("NOTFOUND")

    with pytest.raises(ClientError):
        await api.albums.async_get_album_info("CLIENT_ERROR")


async def test_etag_updated_from_latest_response(mock_aiointercept, mock_immich):
    """Test that the etag of the latest 200 response is sent with the next request."""
    mock_aiointercept.get(
        MOCK_VERSION_URL,
        body=json.dumps({"major": 1, "minor": 0, "patch": 0}),
        headers={"ETag": '"A"'},
    )
    mock_aiointercept.get(
        MOCK_VERSION_URL,
        body=json.dumps({"major": 2, "minor": 0, "patch": 0}),
        headers={"ETag": '"B"'},
    )
    mock_aiointercept.get(MOCK_VERSION_URL, status=304)

    first = await mock_immich.server.async_get_version()
    second = await mock_immich.server.async_get_version()
    third = await mock_immich.server.async_get_version()

    requests = mock_aiointercept.requests[("GET", URL(MOCK_VERSION_URL))]
    assert [req.headers.get("If-None-Match") for req in requests] == [
        None,
        '"A"',
        '"B"',
    ]
    assert first == ImmichServerVersion(major=1, minor=0, patch=0)
    assert second == ImmichServerVersion(major=2, minor=0, patch=0)
    assert third == second


async def test_etag_cleared_without_etag_header(mock_aiointercept, mock_immich):
    """Test that a 200 response without an etag clears the stored etag."""
    mock_aiointercept.get(
        MOCK_VERSION_URL,
        body=json.dumps({"major": 1, "minor": 0, "patch": 0}),
        headers={"ETag": '"A"'},
    )
    mock_aiointercept.get(
        MOCK_VERSION_URL, body=json.dumps({"major": 2, "minor": 0, "patch": 0})
    )
    mock_aiointercept.get(
        MOCK_VERSION_URL, body=json.dumps({"major": 3, "minor": 0, "patch": 0})
    )

    await mock_immich.server.async_get_version()
    await mock_immich.server.async_get_version()
    third = await mock_immich.server.async_get_version()

    requests = mock_aiointercept.requests[("GET", URL(MOCK_VERSION_URL))]
    assert [req.headers.get("If-None-Match") for req in requests] == [
        None,
        '"A"',
        None,
    ]
    assert third == ImmichServerVersion(major=3, minor=0, patch=0)
