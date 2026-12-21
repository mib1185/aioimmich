"""aioimmich users api."""

from ..api import ImmichSubApi
from .models import ImmichUserObject, ImmichUserSession


class ImmichUsers(ImmichSubApi):
    """Immich users api."""

    async def async_get_my_user(self) -> ImmichUserObject:
        """Get my own user info.

        Returns:
            my own user info as `ImmichUserObject`
        """
        result = await self.api.async_do_request("users/me")
        assert isinstance(result, dict)
        return ImmichUserObject.from_dict(result)

    async def async_get_user_sessions_admin(
        self, user_id: str
    ) -> list[ImmichUserSession]:
        """Get a user's sessions as an administrator with adminSession.read."""
        result = await self.api.async_do_request(f"admin/users/{user_id}/sessions")
        if not isinstance(result, list) or not all(
            isinstance(item, dict) for item in result
        ):
            raise ValueError("Expected a list of sessions")
        return [ImmichUserSession.from_dict(item) for item in result]
