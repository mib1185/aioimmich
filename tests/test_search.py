"""Tests for aioimmich."""

from __future__ import annotations

import json

import pytest
from syrupy.assertion import SnapshotAssertion

from aioimmich.assets.models import AssetType

from .const import MOCK_DATA_ALBUM_1_ASSETS, MOCK_IMMICH_HOST


async def test_get_all_assets(
    mock_immich_with_data, mock_aiointercept, snapshot: SnapshotAssertion
):
    """Test async_get_all."""
    api = await mock_immich_with_data()
    assets = await api.search.async_get_all()
    mock_aiointercept.assert_called_with(
        "https://localhost:2283/api/search/metadata",
        "post",
        headers={"Accept": "application/json", "x-api-key": "abcdef1234567890"},
        params=None,
        json={"size": 100, "page": 1},
    )
    assert len(assets) == 4
    assert assets == snapshot


async def test_get_all_assets_v4(mock_immich_with_data, mock_aiointercept):
    """Test async_get_all with api v4 (no `resized` property)."""
    mock_aiointercept.get(
        f"https://{MOCK_IMMICH_HOST}:2283/api/server/version",
        status=200,
        body=json.dumps({"major": 4, "minor": 0, "patch": 0}),
        repeat=2,
    )
    mock_aiointercept.post(
        f"https://{MOCK_IMMICH_HOST}:2283/api/search/metadata",
        body=json.dumps(
            {
                "assets": {
                    "items": [
                        {k: v for k, v in asset.items() if k != "resized"}
                        for asset in MOCK_DATA_ALBUM_1_ASSETS
                    ],
                    "nextPage": None,
                }
            }
        ),
    )
    api = await mock_immich_with_data()
    assets = await api.search.async_get_all()
    assert len(assets) == 4
    assert all(asset.resized is None for asset in assets)


async def test_get_all_assets_v4_nullable_fields(
    mock_immich_with_data, mock_aiointercept
):
    """Test async_get_all with api v4 (duration in ms, nullable thumbhash)."""
    mock_aiointercept.post(
        f"https://{MOCK_IMMICH_HOST}:2283/api/search/metadata",
        body=json.dumps(
            {
                "assets": {
                    "items": [
                        {**MOCK_DATA_ALBUM_1_ASSETS[0], "duration": 5500},
                        {
                            **MOCK_DATA_ALBUM_1_ASSETS[1],
                            "duration": None,
                            "thumbhash": None,
                        },
                    ],
                    "nextPage": None,
                }
            }
        ),
    )
    api = await mock_immich_with_data()
    assets = await api.search.async_get_all()
    assert len(assets) == 2
    assert assets[0].duration == 5500
    assert assets[1].duration is None
    assert assets[1].thumbhash is None


async def test_get_all_favorite_assets(
    mock_immich_with_data, mock_aiointercept, snapshot: SnapshotAssertion
):
    """Test async_get_all_favorites."""
    api = await mock_immich_with_data()
    assets = await api.search.async_get_all_favorites()
    mock_aiointercept.assert_called_with(
        "https://localhost:2283/api/search/metadata",
        "post",
        headers={"Accept": "application/json", "x-api-key": "abcdef1234567890"},
        params=None,
        json={"size": 100, "isFavorite": True, "page": 1},
    )
    assert len(assets) == 4
    assert assets == snapshot


async def test_get_all_by_tag_ids(
    mock_immich_with_data, mock_aiointercept, snapshot: SnapshotAssertion
):
    """Test async_get_all_by_tag_ids."""
    api = await mock_immich_with_data()
    assets = await api.search.async_get_all_by_tag_ids(
        ["14ce3af3-67be-41c6-b77c-b25abddaf546"]
    )
    mock_aiointercept.assert_called_with(
        "https://localhost:2283/api/search/metadata",
        "post",
        headers={"Accept": "application/json", "x-api-key": "abcdef1234567890"},
        params=None,
        json={
            "size": 100,
            "tagIds": ["14ce3af3-67be-41c6-b77c-b25abddaf546"],
            "page": 1,
        },
    )
    assert len(assets) == 4
    assert assets == snapshot


async def test_get_all_by_person_ids(
    mock_immich_with_data, mock_aiointercept, snapshot: SnapshotAssertion
):
    """Test async_get_all_by_person_ids."""
    api = await mock_immich_with_data()
    assets = await api.search.async_get_all_by_person_ids(
        ["14ce3af3-67be-41c6-b77c-b25abddaf546"]
    )
    mock_aiointercept.assert_called_with(
        "https://localhost:2283/api/search/metadata",
        "post",
        headers={"Accept": "application/json", "x-api-key": "abcdef1234567890"},
        params=None,
        json={
            "size": 100,
            "personIds": ["14ce3af3-67be-41c6-b77c-b25abddaf546"],
            "page": 1,
        },
    )
    assert len(assets) == 4
    assert assets == snapshot


async def test_get_all_by_album_ids(
    mock_immich_with_data, mock_aiointercept, snapshot: SnapshotAssertion
):
    """Test async_get_all_by_album_ids."""
    api = await mock_immich_with_data()
    assets = await api.search.async_get_all_by_album_ids(
        ["14ce3af3-67be-41c6-b77c-b25abddaf546"]
    )
    mock_aiointercept.assert_called_with(
        "https://localhost:2283/api/search/metadata",
        "post",
        headers={"Accept": "application/json", "x-api-key": "abcdef1234567890"},
        params=None,
        json={
            "size": 100,
            "albumIds": ["14ce3af3-67be-41c6-b77c-b25abddaf546"],
            "page": 1,
        },
    )
    assert len(assets) == 4
    assert assets == snapshot


async def test_get_all_by_album_ids_v2(
    mock_immich_with_data, mock_aiointercept, snapshot: SnapshotAssertion
):
    """Test async_get_all_by_album_ids with api v2."""
    mock_aiointercept.get(
        f"https://{MOCK_IMMICH_HOST}:2283/api/server/version",
        status=200,
        body=json.dumps({"major": 2, "minor": 7, "patch": 0}),
        repeat=2,
    )
    api = await mock_immich_with_data()
    assets = await api.search.async_get_all_by_album_ids(
        ["14ce3af3-67be-41c6-b77c-b25abddaf546"]
    )
    mock_aiointercept.assert_called_with(
        "https://localhost:2283/api/albums/14ce3af3-67be-41c6-b77c-b25abddaf546",
        "get",
        headers={"Accept": "application/json", "x-api-key": "abcdef1234567890"},
        params=None,
        json=None,
    )
    assert len(assets) == 4
    assert assets == snapshot


async def test_search_persons(mock_immich_with_data):
    """Test async_search_persons."""
    api = await mock_immich_with_data()
    persons = await api.search.async_search_persons("some person")
    assert len(persons) == 3


@pytest.mark.parametrize(
    ("search_kwargs", "expected_call_data"),
    [
        ({}, {"size": 100, "query": "my search string", "page": 1}),
        ({"page_size": 10}, {"size": 10, "query": "my search string", "page": 1}),
        (
            {"asset_type": AssetType.IMAGE},
            {"size": 100, "query": "my search string", "page": 1, "type": "IMAGE"},
        ),
        (
            {"album_ids": ["abcdef-1234-aabbccddeeff"]},
            {
                "size": 100,
                "query": "my search string",
                "page": 1,
                "albumIds": ["abcdef-1234-aabbccddeeff"],
            },
        ),
        (
            {"person_ids": ["abcdef-1234-aabbccddeeff"]},
            {
                "size": 100,
                "query": "my search string",
                "page": 1,
                "personIds": ["abcdef-1234-aabbccddeeff"],
            },
        ),
        (
            {"tag_ids": ["abcdef-1234-aabbccddeeff"]},
            {
                "size": 100,
                "query": "my search string",
                "page": 1,
                "tagIds": ["abcdef-1234-aabbccddeeff"],
            },
        ),
        (
            {"is_favorite": True, "is_not_in_album": True},
            {
                "isFavorite": True,
                "isNotInAlbum": True,
                "size": 100,
                "query": "my search string",
                "page": 1,
            },
        ),
        (
            {"is_favorite": False, "is_not_in_album": False},
            {
                "isFavorite": False,
                "isNotInAlbum": False,
                "size": 100,
                "query": "my search string",
                "page": 1,
            },
        ),
    ],
)
async def test_smart_search(
    mock_immich_with_data, mock_aiointercept, search_kwargs, expected_call_data
):
    """Test async_smart_search."""
    api = await mock_immich_with_data()
    assets = await api.search.async_smart_search("my search string", **search_kwargs)
    mock_aiointercept.assert_called_with(
        "https://localhost:2283/api/search/smart",
        "post",
        headers={"Accept": "application/json", "x-api-key": "abcdef1234567890"},
        params=None,
        json=expected_call_data,
    )
    assert len(assets) == 4
