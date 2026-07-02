"""Integration tests for complete API workflows."""

import pytest
from httpx import AsyncClient
from fastapi import FastAPI


@pytest.mark.asyncio
async def test_full_workflow(client: AsyncClient, test_user_data: dict):
    """Test complete user workflow: register -> create photo -> AI edit -> search."""
    response = await client.post("/api/v1/auth/register", json=test_user_data)
    assert response.status_code == 201
    token = response.json()["access_token"]
    auth_headers = {"Authorization": f"Bearer {token}"}

    create_resp = await client.post("/api/v1/photos", json={
        "filename": "sunset_beach.jpg",
        "file_path": "/test/photos/sunset_beach.jpg",
        "format": "jpg",
        "width": 1920,
        "height": 1080,
    }, headers=auth_headers)
    assert create_resp.status_code == 201
    photo_id = create_resp.json()["id"]

    ai_edit_resp = await client.post(f"/api/v1/ai/auto/{photo_id}", headers=auth_headers)
    assert ai_edit_resp.status_code == 200
    ai_data = ai_edit_resp.json()
    assert "scene_type" in ai_data
    assert "applied_parameters" in ai_data

    update_resp = await client.patch(f"/api/v1/photos/{photo_id}", json={
        "rating": 4,
        "caption": "Beautiful sunset at the beach",
    }, headers=auth_headers)
    assert update_resp.status_code == 200

    get_resp = await client.get(f"/api/v1/photos/{photo_id}", headers=auth_headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["rating"] == 4

    search_resp = await client.post("/api/v1/search/photos", json={
        "query": "sunset beach",
        "page": 1,
        "page_size": 10,
    }, headers=auth_headers)
    assert search_resp.status_code == 200
    assert search_resp.json()["total"] >= 1


@pytest.mark.asyncio
async def test_batch_workflow(client: AsyncClient, test_user_data: dict):
    """Test batch processing workflow."""
    response = await client.post("/api/v1/auth/register", json=test_user_data)
    token = response.json()["access_token"]
    auth_headers = {"Authorization": f"Bearer {token}"}

    photo_ids = []
    for i in range(5):
        resp = await client.post("/api/v1/photos", json={
            "filename": f"batch_photo_{i}.jpg",
            "file_path": f"/test/photos/batch_{i}.jpg",
        }, headers=auth_headers)
        photo_ids.append(resp.json()["id"])

    batch_resp = await client.post("/api/v1/batch/edit", json={
        "photo_ids": photo_ids,
        "parameters": {"exposure": 0.3, "contrast": 10},
    }, headers=auth_headers)

    assert batch_resp.status_code == 200
    job_id = batch_resp.json()["job_id"]

    job_status = await client.get(f"/api/v1/batch/jobs/{job_id}", headers=auth_headers)
    assert job_status.status_code == 200
