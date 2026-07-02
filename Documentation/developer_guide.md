# Ryoreach AI Developer Guide

## Project Structure

```
RyoreachAI/
├── LightroomPlugin/          # Adobe Lightroom Classic Lua Plugin
│   ├── Info.lua             # Plugin metadata and registration
│   ├── PluginManager.lua    # Core plugin logic
│   ├── UI.lua              # Panel user interface
│   ├── HTTP.lua            # HTTP client for backend communication
│   ├── Settings.lua        # User preferences management
│   ├── Export.lua          # Export hooks
│   └── Import.lua          # Import hooks
├── Backend/                  # Python FastAPI Backend
│   ├── app.py              # Application entry point
│   ├── core/               # Configuration and settings
│   │   └── config.py       # Pydantic settings management
│   ├── api/                # REST API endpoints
│   │   └── v1/
│   │       ├── router.py   # API route aggregation
│   │       └── endpoints/  # Endpoint implementations
│   ├── schemas/            # Pydantic request/response models
│   ├── services/           # Business logic layer
│   ├── ai/                 # AI engine modules
│   │   ├── detection/      # Scene and object detection
│   │   ├── editing/        # Image editing engine
│   │   ├── masking/        # AI mask generation
│   │   ├── generative/     # Content generation
│   │   └── culling/        # Photo culling
│   ├── database/           # Database models and session
│   ├── security/           # Authentication and licensing
│   └── utils/              # Logging, error handling
├── Models/                  # ML model configurations
├── DesktopInstaller/        # Cross-platform installer
├── Tests/                   # Test suites
│   ├── unit/               # Unit tests
│   ├── integration/        # Integration tests
│   └── performance/        # Performance tests
└── Documentation/           # Project documentation
```

## Development Setup

### Prerequisites
```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Environment Variables
Copy `.env.example` to `.env` and configure:
```bash
SECRET_KEY=your-secure-random-key
AI_USE_GPU=false
```

### Running in Development
```bash
uvicorn Backend.app:app --host 127.0.0.1 --port 8765 --reload
```

## Adding New Features

### 1. New API Endpoint

1. Create schema in `Backend/schemas/`
2. Create endpoint file in `Backend/api/v1/endpoints/`
3. Register route in `Backend/api/v1/router.py`

Example:
```python
# Backend/schemas/photo.py
class NewFeatureRequest(BaseModel):
    param1: str
    param2: int

# Backend/api/v1/endpoints/new_feature.py
from fastapi import APIRouter
router = APIRouter()

@router.post("/process")
async def process_feature(request: NewFeatureRequest):
    return {"result": "success"}
```

### 2. New AI Model

1. Add model config in `Models/<model_name>/`
2. Create module in `Backend/ai/<category>/`
3. Implement model loading and inference
4. Add API endpoint for new capability

### 3. New Scene Category

1. Add category to `SCENE_CATEGORIES` in `scene_detector.py`
2. Add keyword mappings in detection logic
3. Add editing preset in `auto_edit.py`
4. Add caption templates in `content_generator.py`

## Testing

```bash
# Run all tests
pytest Tests/

# Run with coverage
pytest Tests/ --cov=Backend --cov-report=html

# Run specific test file
pytest Tests/unit/test_auth.py -v

# Run integration tests
pytest Tests/integration/ -v
```

## Code Style

This project follows strict coding standards:
- **Python**: Black, Ruff, isort
- **Lua**: Follow Lua 5.1 conventions used by Lightroom SDK
- **Type hints**: Required for all Python functions
- **Documentation**: Docstrings for all modules and public functions

```bash
# Format code
black Backend/ Tests/
isort Backend/ Tests/

# Lint
ruff check Backend/ Tests/

# Type check
mypy Backend/
```

## API Documentation

When running, visit:
- Swagger UI: `http://127.0.0.1:8765/api/docs`
- ReDoc: `http://127.0.0.1:8765/api/redoc`

## Building for Distribution

```bash
# Create installer package
python DesktopInstaller/installer.py

# Run tests before release
pytest Tests/ --cov=Backend
```
