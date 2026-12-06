"""aioimmich models."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum

from mashumaro import field_options
from mashumaro.mixins.json import DataClassJSONMixin


class AssetMediaSize(StrEnum):
    """Asset media size."""

    FULLSIZE = "fullsize"
    PREVIEW = "preview"
    THUMBNAIL = "thumbnail"


class AssetType(StrEnum):
    """Asset type."""

    AUDIO = "AUDIO"
    IMAGE = "IMAGE"
    OTHER = "OTHER"
    VIDEO = "VIDEO"


class UploadStatus(StrEnum):
    """Asset upload status."""

    CREATED = "created"
    DUPLICATED = "duplicate"
    REPLACED = "replaced"


def _duration_to_ms(value: int | str | None) -> int | None:
    """Convert an asset duration into milliseconds.

    Immich v3+ returns the duration as milliseconds (`null` for still images),
    while older versions return it as a string like `0:00:05.50000`
    (`0:00:00.00000` for still images).
    """
    if value is None or isinstance(value, int):
        return value
    try:
        hours, minutes, seconds = value.split(":")
        duration = round(
            (int(hours) * 3600 + int(minutes) * 60 + float(seconds)) * 1000
        )
    except ValueError:
        return None
    return duration or None


@dataclass
class ExifInfo(DataClassJSONMixin):
    """Exif info."""

    city: str | None = field(default=None)
    country: str | None = field(default=None)
    date_time_original: datetime | None = field(
        metadata=field_options(alias="dateTimeOriginal"), default=None
    )
    description: str | None = field(default=None)
    exif_image_height: int | None = field(
        metadata=field_options(alias="exifImageHeight"), default=None
    )
    exif_image_width: int | None = field(
        metadata=field_options(alias="exifImageWidth"), default=None
    )
    exposure_time: str | None = field(
        metadata=field_options(alias="exposureTime"), default=None
    )
    file_size_in_byte: int | None = field(
        metadata=field_options(alias="fileSizeInByte"), default=None
    )
    f_number: float | None = field(
        metadata=field_options(alias="fNumber"), default=None
    )
    focal_length: float | None = field(
        metadata=field_options(alias="focalLength"), default=None
    )
    iso: int | None = field(default=None)
    latitude: float | None = field(default=None)
    lens_model: str | None = field(
        metadata=field_options(alias="lensModel"), default=None
    )
    longitude: float | None = field(default=None)
    make: str | None = field(default=None)
    model: str | None = field(default=None)
    modify_date: str | None = field(
        metadata=field_options(alias="modifyDate"), default=None
    )
    orientation: str | None = field(default=None)
    projection_type: str | None = field(
        metadata=field_options(alias="projectionType"), default=None
    )
    rating: str | None = field(default=None)
    state: str | None = field(default=None)
    time_zone: str | None = field(
        metadata=field_options(alias="timeZone"), default=None
    )


@dataclass
class ImmichAsset(DataClassJSONMixin):
    """Representation of an immich asset."""

    # non-default parameters
    asset_id: str = field(metadata=field_options(alias="id"))
    asset_type: AssetType = field(metadata=field_options(alias="type"))
    checksum: str
    duration: int | None = field(
        metadata=field_options(deserialize=_duration_to_ms)
    )  # in milliseconds
    file_created_at: datetime = field(metadata=field_options(alias="fileCreatedAt"))
    file_modified_at: datetime = field(metadata=field_options(alias="fileModifiedAt"))
    has_metadata: bool = field(metadata=field_options(alias="hasMetadata"))
    is_archived: bool = field(metadata=field_options(alias="isArchived"))
    is_favorite: bool = field(metadata=field_options(alias="isFavorite"))
    is_offline: bool = field(metadata=field_options(alias="isOffline"))
    is_trashed: bool = field(metadata=field_options(alias="isTrashed"))
    local_datetime: datetime = field(metadata=field_options(alias="localDateTime"))
    original_file_name: str = field(metadata=field_options(alias="originalFileName"))
    original_path: str = field(metadata=field_options(alias="originalPath"))
    owner_id: str = field(metadata=field_options(alias="ownerId"))
    people: list  # TODO: proper dataclass necessary
    thumbhash: str | None
    updated_at: datetime = field(metadata=field_options(alias="updatedAt"))

    # default parameters
    device_asset_id: str | None = field(
        metadata=field_options(alias="deviceAssetId"), default=None
    )
    device_id: str | None = field(
        metadata=field_options(alias="deviceId"), default=None
    )
    duplicate_id: str | None = field(
        metadata=field_options(alias="duplicateId"), default=None
    )
    exif_info: ExifInfo | None = field(
        metadata=field_options(alias="exifInfo"), default=None
    )
    library_id: str | None = field(
        metadata=field_options(alias="libraryId"), default=None
    )  # This property was deprecated in v1.106.0
    live_photo_video_id: str | None = field(
        metadata=field_options(alias="livePhotoVideoId"), default=None
    )
    original_mime_type: str | None = field(
        metadata=field_options(alias="originalMimeType"), default=None
    )
    resized: bool | None = field(
        default=None
    )  # This property was deprecated in v3 and removed in v4.0.0
    visibility: str | None = field(default=None)


@dataclass
class ImmichAssetUploadResponse(DataClassJSONMixin):
    """Representation of an immich asset upload response."""

    asset_id: str = field(metadata=field_options(alias="id"))
    status: UploadStatus
