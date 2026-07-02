"""Tests for photo management endpoints."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_photo(
    client: AsyncClient, auth_headers: dict, test_user_data: dict
):
    """Test creating a photo record."""
    response = await client.post("/api/v1/photos", json={
        "filename": "test_photo.jpg",
        "file_path": "/path/to/test_photo.jpg",
        "format": "jpg",
    }, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["filename"] == "test_photo.jpg"
    assert data["format"] == "jpg"
    assert "id" in data


@pytest.mark.asyncio
async def test_list_photos(
    client: AsyncClient, auth_headers: dict
):
    """Test listing photos."""
    for i in range(3):
        await client.post("/api/v1/photos", json={
            "filename": f"photo_{i}.jpg",
            "file_path": f"/path/to/photo_{i}.jpg",
        }, headers=auth_headers)

    response = await client.get("/api/v1/photos", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 3
    assert len(data["photos"]) >= 3


@pytest.mark.asyncio
async def test_get_photo(
    client: AsyncClient, auth_headers: dict
):
    """Test getting a specific photo."""
    create_resp = await client.post("/api/v1/photos", json={
        "filename": "my_photo.jpg",
        "file_path": "/path/to/my_photo.jpg",
    }, headers=auth_headers)
    photo_id = create_resp.json()["id"]

    response = await client.get(f"/api/v1/photos/{photo_id}", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["filename"] == "my_photo.jpg"


@pytest.mark.asyncio
async def test_update_photo(
    client: AsyncClient, auth_headers: dict
):
    """Test updating a photo."""
    create_resp = await client.post("/api/v1/photos", json={
        "filename": "update_me.jpg",
        "file_path": "/path/to/update_me.jpg",
    }, headers=auth_headers)
    photo_id = create_resp.json()["id"]

    response = await client.patch(f"/api/v1/photos/{photo_id}", json={
        "rating": 5,
        "caption": "Beautiful photo",
    }, headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["rating"] == 5
    assert response.json()["caption"] == "Beautiful photo"


@pytest.mark.asyncio
async def test_delete_photo(
    client: AsyncClient, auth_headers: dict
):
    """Test deleting a photo."""
    create_resp = await client.post("/api/v1/photos", json={
        "filename": "delete_me.jpg",
        "file_path": "/path/to/delete_me.jpg",
    }, headers=auth_headers)
    photo_id = create_resp.json()["id"]

    response = await client.delete(f"/api/v1/photos/{photo_id}", headers=auth_headers)
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_photo_not_found(
    client: AsyncClient, auth_headers: dict
):
    """Test 404 for non-existent photo."""
    response = await client.get("/api/v1/photos/non-existent-id", headers=auth_headers)
    assert response.status_code == 404
