"""Tests for aioimmich."""

from __future__ import annotations

import json

from syrupy.assertion import SnapshotAssertion

from aioimmich.users.models import ImmichUserObject

from .const import MOCK_DATA, MOCK_IMMICH_HOST


async def test_get_my_user(mock_immich_with_data, snapshot: SnapshotAssertion):
    """Test async_get_my_user."""
    api = await mock_immich_with_data()
    user = await api.users.async_get_my_user()

    assert isinstance(user, ImmichUserObject)
    assert user == snapshot


async def test_get_my_user_v4(mock_immich_with_data, mock_aiointercept):
    """Test async_get_my_user with api v4 (nullable fields)."""
    user_data = json.loads(MOCK_DATA["users/me"]["body"])
    mock_aiointercept.get(
        f"https://{MOCK_IMMICH_HOST}:2283/api/users/me",
        status=200,
        body=json.dumps(
            {
                **user_data,
                "name": None,
                "profileImagePath": None,
                "oauthId": None,
                "storageLabel": None,
            }
        ),
    )
    api = await mock_immich_with_data()
    user = await api.users.async_get_my_user()

    assert isinstance(user, ImmichUserObject)
    assert user.name is None
    assert user.profile_image_path is None
    assert user.oauth_id is None
    assert user.storage_label is None
