"""Tests for aioimmich."""

from __future__ import annotations

import json

from syrupy.assertion import SnapshotAssertion

from .const import MOCK_DATA_PEOPLE, MOCK_IMMICH_HOST

UNNAMED_PERSON = {
    "id": "0d8e2c5a-1f3b-4c7d-9e6a-2b4f8a1c3d5e",
    "name": None,
    "birthDate": None,
    "thumbnailPath": None,
    "isHidden": False,
    "isFavorite": False,
    "updatedAt": "2026-12-01T10:00:00.000Z",
}


async def test_get_all_people(mock_immich_with_data, snapshot: SnapshotAssertion):
    """Test async_get_all_tags."""
    api = await mock_immich_with_data()
    people = await api.people.async_get_all_people(page_size=3, max_pages=1)

    assert len(people) == 3
    assert people == snapshot


async def test_get_person_by_id(mock_immich_with_data, snapshot: SnapshotAssertion):
    """Test async_get_person_by_id."""
    api = await mock_immich_with_data()
    person = await api.people.async_get_person_by_id(
        person_id="6176838a-ac5a-4d1f-9a35-91c591d962d8"
    )

    assert person == snapshot


async def test_filter_people_by_name(
    mock_immich_with_data, snapshot: SnapshotAssertion
):
    """Test async_filter_people_by_name."""
    api = await mock_immich_with_data()
    people = await api.people.async_filter_people_by_name(name="Myself")

    assert len(people) == 1
    assert people == snapshot


async def test_get_people_count(mock_immich_with_data):
    """Test async_get_people_count."""
    api = await mock_immich_with_data()
    count = await api.people.async_get_people_count()

    assert count == 3


async def test_get_person_by_id_v4(mock_immich_with_data, mock_aiointercept):
    """Test async_get_person_by_id with api v4 (nullable fields)."""
    mock_aiointercept.get(
        f"https://{MOCK_IMMICH_HOST}:2283/api/people/{UNNAMED_PERSON['id']}",
        status=200,
        body=json.dumps(UNNAMED_PERSON),
    )
    api = await mock_immich_with_data()
    person = await api.people.async_get_person_by_id(person_id=UNNAMED_PERSON["id"])

    assert person.name is None
    assert person.thumbnail_path is None


async def test_get_all_people_unnamed_v4(mock_immich_with_data, mock_aiointercept):
    """Test async_get_all_people with an unnamed person from api v4."""
    body = json.dumps(
        {
            "people": [*MOCK_DATA_PEOPLE, UNNAMED_PERSON],
            "hasNextPage": False,
            "total": 4,
            "hidden": 0,
        }
    )
    for size in (3, 200):
        mock_aiointercept.get(
            f"https://{MOCK_IMMICH_HOST}:2283/api/people?page=1&size={size}",
            status=200,
            body=body,
        )
    api = await mock_immich_with_data()

    people = await api.people.async_get_all_people(
        with_unnamed=True, page_size=3, max_pages=1
    )
    assert len(people) == 4
    assert people[3].name is None

    people = await api.people.async_filter_people_by_name(name="Myself")
    assert len(people) == 1
    assert people[0].name == "Myself"
