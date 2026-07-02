# Ryoreach AI Testing Guide

## Test Structure

```
Tests/
├── conftest.py              # Shared fixtures
├── fixtures/                # Test data and images
├── unit/                    # Unit tests
│   ├── test_auth.py        # Authentication tests
│   ├── test_photos.py      # Photo management tests
│   └── test_ai_services.py # AI service tests
├── integration/             # Integration tests
│   └── test_api_workflow.py # End-to-end workflows
└── performance/             # Performance tests
    └── test_load.py        # Load testing
```

## Running Tests

### All Tests
```bash
pytest Tests/ -v
```

### With Coverage
```bash
pytest Tests/ --cov=Backend --cov-report=term --cov-report=html
```

### Specific Test File
```bash
pytest Tests/unit/test_auth.py -v
pytest Tests/integration/test_api_workflow.py -v
pytest Tests/performance/test_load.py -v
```

### Test by Keyword
```bash
pytest -k "photo and not auth" -v
```

## Writing Tests

### Unit Test Example
```python
import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_create_photo(client: AsyncClient, auth_headers: dict):
    response = await client.post("/api/v1/photos", json={
        "filename": "test.jpg",
        "file_path": "/path/to/test.jpg",
    }, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["filename"] == "test.jpg"
```

### Mocking AI Models
```python
from unittest.mock import AsyncMock, patch

@pytest.mark.asyncio
async def test_ai_service():
    with patch("Backend.ai.detection.scene_detector.SceneDetector.detect_scene",
               new_callable=AsyncMock) as mock:
        mock.return_value = {"primary_scene": "portrait", "scenes": []}
        # Test your code
```

## Test Fixtures

The `conftest.py` provides:
- `event_loop` - async event loop
- `setup_database` - in-memory SQLite database
- `db_session` - database session
- `app` - FastAPI application
- `client` - async HTTP test client
- `auth_headers` - authenticated request headers

## Performance Testing

### Load Test
```bash
pytest Tests/performance/test_load.py -v --benchmark
```

### Manual Load Testing with Locust
```python
# locustfile.py
from locust import HttpUser, task, between

class RyoreachAIUser(HttpUser):
    wait_time = between(1, 5)

    @task
    def health_check(self):
        self.client.get("/health")

    @task(3)
    def list_photos(self):
        self.client.get("/api/v1/photos")
```

```bash
locust -f locustfile.py --host=http://127.0.0.1:8765
```

## Continuous Integration

### GitHub Actions
```yaml
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - run: pip install -r requirements.txt
      - run: pytest Tests/ --cov=Backend
```

## Code Quality Checks

```bash
# Run all quality checks
black --check Backend/ Tests/
ruff check Backend/ Tests/
mypy Backend/
pytest Tests/ --cov=Backend
```
