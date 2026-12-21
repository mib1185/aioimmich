"""Tests for aioimmich."""

from __future__ import annotations

import json
from datetime import UTC, datetime

import pytest
from syrupy.assertion import SnapshotAssertion

from aioimmich.exceptions import ImmichForbiddenError
from aioimmich.users.models import ImmichUserObject, ImmichUserSession

from .const import MOCK_DATA, MOCK_IMMICH_HOST

SESSIONS_URL = f"https://{MOCK_IMMICH_HOST}:2283/api/admin/users/user-id/sessions"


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


async def test_user_sessions_admin(mock_immich_with_data, mock_aiointercept):
    """Read native app and browser sessions, including legacy responses."""
    mock_aiointercept.get(
        SESSIONS_URL,
        payload=[
            {
                "id": "app",
                "updatedAt": "2026-03-01T10:00:00.123Z",
                "appVersion": "4.0.0",
            },
            {"id": "web", "updatedAt": "2026-03-01T11:00:00Z", "appVersion": None},
            {"id": "legacy", "updatedAt": "2026-03-01T12:00:00+00:00"},
        ],
    )
    api = await mock_immich_with_data()
    assert await api.users.async_get_user_sessions_admin("user-id") == [
        ImmichUserSession("app", datetime(2026, 3, 1, 10, 0, 0, 123000, UTC), "4.0.0"),
        ImmichUserSession("web", datetime(2026, 3, 1, 11, tzinfo=UTC)),
        ImmichUserSession("legacy", datetime(2026, 3, 1, 12, tzinfo=UTC)),
    ]


async def test_user_sessions_forbidden(mock_immich_with_data, mock_aiointercept):
    """Report a missing permission separately from a user with no sessions."""
    mock_aiointercept.get(
        SESSIONS_URL,
        status=403,
        payload={"message": "Forbidden", "correlationId": "test"},
    )
    api = await mock_immich_with_data()
    with pytest.raises(ImmichForbiddenError):
        await api.users.async_get_user_sessions_admin("user-id")


@pytest.mark.parametrize(
    "invalid", [{}, [None], [{"id": "app", "updatedAt": "2026-03-01T11:00:00"}]]
)
async def test_invalid_user_sessions(mock_immich_with_data, mock_aiointercept, invalid):
    """Reject malformed responses and naive timestamps."""
    mock_aiointercept.get(SESSIONS_URL, payload=invalid)
    api = await mock_immich_with_data()
    with pytest.raises(ValueError):
        await api.users.async_get_user_sessions_admin("user-id")
