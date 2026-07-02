"""Load and performance tests for the API."""

import pytest
import asyncio
import time
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_concurrent_requests(client: AsyncClient, test_user_data: dict):
    """Test handling of concurrent requests."""
    response = await client.post("/api/v1/auth/register", json=test_user_data)
    token = response.json()["access_token"]
    auth_headers = {"Authorization": f"Bearer {token}"}

    async def register_photo(i: int):
        return await client.post("/api/v1/photos", json={
            "filename": f"perf_photo_{i}.jpg",
            "file_path": f"/test/photos/perf_{i}.jpg",
        }, headers=auth_headers)

    start_time = time.time()
    tasks = [register_photo(i) for i in range(20)]
    responses = await asyncio.gather(*tasks)
    total_time = time.time() - start_time

    success_count = sum(1 for r in responses if r.status_code == 201)
    assert success_count >= 18
    print(f"Created {success_count} photos in {total_time:.2f}s ({success_count/total_time:.1f} req/s)")


@pytest.mark.asyncio
async def test_response_times(client: AsyncClient, test_user_data: dict):
    """Test API response times."""
    response = await client.post("/api/v1/auth/register", json=test_user_data)
    token = response.json()["access_token"]
    auth_headers = {"Authorization": f"Bearer {token}"}

    endpoints = [
        ("GET", "/health", None),
        ("GET", "/api/v1/photos", auth_headers),
        ("GET", "/api/v1/license/status", auth_headers),
    ]

    for method, endpoint, headers in endpoints:
        start = time.time()
        if method == "GET":
            resp = await client.get(endpoint, headers=headers or {})
        else:
            resp = await client.post(endpoint, headers=headers or {})

        elapsed = (time.time() - start) * 1000
        assert resp.status_code < 500, f"{method} {endpoint} failed"
        print(f"{method} {endpoint}: {elapsed:.1f}ms")
