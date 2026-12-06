"""Tests for aioimmich."""

from __future__ import annotations

import pytest

from aioimmich.assets.models import (
    AssetMediaSize,
    ImmichAsset,
    ImmichAssetUploadResponse,
    UploadStatus,
)

from .const import MOCK_DATA_ALBUM_1_ASSETS


async def test_view_asset(mock_immich_with_data):
    """Test async_view_asset."""
    api = await mock_immich_with_data()

    # get asset with default size
    asset_bytes = await api.assets.async_view_asset(
        "2e94c203-50aa-4ad2-8e29-56dd74e0eff4"
    )
    assert isinstance(asset_bytes, bytes)
    assert asset_bytes == b"abcdef"

    # get asset with preview size
    asset_bytes = await api.assets.async_view_asset(
        "2e94c203-50aa-4ad2-8e29-56dd74e0eff4", AssetMediaSize.PREVIEW
    )
    assert isinstance(asset_bytes, bytes)
    assert asset_bytes == b"abcdefabcdef"

    # get asset with fullsize
    asset_bytes = await api.assets.async_view_asset(
        "2e94c203-50aa-4ad2-8e29-56dd74e0eff4", AssetMediaSize.FULLSIZE
    )
    assert isinstance(asset_bytes, bytes)
    assert asset_bytes == b"abcdefabcdefabcdefabcdef"

    # get asset with fullsize given as plain string
    asset_bytes = await api.assets.async_view_asset(
        "2e94c203-50aa-4ad2-8e29-56dd74e0eff4", "fullsize"  # type: ignore[arg-type]
    )
    assert isinstance(asset_bytes, bytes)
    assert asset_bytes == b"abcdefabcdefabcdefabcdef"

    # get the edited asset
    asset_bytes = await api.assets.async_view_asset(
        "2e94c203-50aa-4ad2-8e29-56dd74e0eff4", edited=True
    )
    assert isinstance(asset_bytes, bytes)
    assert asset_bytes == b"abcdefabcdefabcdefabcdefabcdef"


async def test_view_asset_invalid_size(mock_immich_with_data):
    """Test async_view_asset with an invalid size."""
    api = await mock_immich_with_data()

    # `original` is no longer supported since immich v4.0.0
    with pytest.raises(ValueError):
        await api.assets.async_view_asset(
            "2e94c203-50aa-4ad2-8e29-56dd74e0eff4", "original"  # type: ignore[arg-type]
        )


async def test_upload_asset(mock_immich_with_data, mock_aiointercept, tmp_path):
    """Test async_upload_asset."""
    test_file = tmp_path / "image.png"
    test_file.write_bytes(b"abcdef")

    api = await mock_immich_with_data()
    result = await api.assets.async_upload_asset(test_file.as_posix())
    assert isinstance(result, ImmichAssetUploadResponse)
    assert result.asset_id == "abcdef-0123456789"
    assert result.status is UploadStatus.CREATED


@pytest.mark.parametrize(
    ("duration", "expected"),
    [
        # immich v3+ returns milliseconds or `null` for still images
        (5500, 5500),
        (None, None),
        # immich < v3 returns a string
        ("0:00:00.00000", None),
        ("0:00:05.50000", 5500),
        ("00:01:02.345", 62345),
        ("1:00:00.000000", 3600000),
        ("invalid", None),
    ],
)
def test_asset_duration(duration: int | str | None, expected: int | None):
    """Test that the asset duration is converted into milliseconds."""
    asset = ImmichAsset.from_dict({**MOCK_DATA_ALBUM_1_ASSETS[0], "duration": duration})
    assert asset.duration == expected
