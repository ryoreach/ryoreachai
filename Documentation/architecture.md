# Ryoreach AI Architecture

## System Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    Adobe Lightroom Classic                   │
│  ┌──────────────────────────────────────────────────────┐   │
│  │              Ryoreach AI Lua Plugin                  │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌────────┐  │   │
│  │  │PluginMgr │ │   UI     │ │ Settings │ │ HTTP   │  │   │
│  │  └──────────┘ └──────────┘ └──────────┘ └────────┘  │   │
│  └──────────────────────┬───────────────────────────────┘   │
└─────────────────────────┼───────────────────────────────────┘
                          │ HTTP REST (JSON)
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                   FastAPI Backend Server                     │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│  │  Auth    │ │  Photos  │ │   AI     │ │  Batch   │       │
│  │  API     │ │  API     │ │  API     │ │  API     │       │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘       │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│  │ Search   │ │ Presets  │ │ License  │ │ Health   │       │
│  │  API     │ │  API     │ │  API     │ │  API     │       │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘       │
│                           │                                 │
│  ┌────────────────────────┴──────────────────────────┐      │
│  │                  Services Layer                    │      │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌───────┐│      │
│  │  │Auto Edit │ │Batch Proc│ │  Search  │ │License││      │
│  │  └──────────┘ └──────────┘ └──────────┘ └───────┘│      │
│  └────────────────────────┬──────────────────────────┘      │
│                           │                                 │
│  ┌────────────────────────┴──────────────────────────┐      │
│  │                  AI Engine Layer                   │      │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌───────┐│      │
│  │  │Detection │ │ Editing  │ │ Masking  │ │Gener. ││      │
│  │  │          │ │          │ │          │ │ AI    ││      │
│  │  └──────────┘ └──────────┘ └──────────┘ └───────┘│      │
│  │  ┌──────────────────────────────────────────────┐ │      │
│  │  │            Culling Engine                    │ │      │
│  │  └──────────────────────────────────────────────┘ │      │
│  └────────────────────────┬──────────────────────────┘      │
│                           │                                 │
│  ┌────────────────────────┴──────────────────────────┐      │
│  │                  Data Layer                        │      │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌───────┐│      │
│  │  │ SQLite   │ │  Models  │ │  Cache   │ │ Config││      │
│  │  └──────────┘ └──────────┘ └──────────┘ └───────┘│      │
│  └───────────────────────────────────────────────────┘      │
└─────────────────────────────────────────────────────────────┘
```

## Architecture Principles

- **Clean Architecture**: Separation of concerns across layers
- **Dependency Injection**: Loose coupling between components
- **Repository Pattern**: Data access abstraction
- **Async-First**: Non-blocking I/O throughout
- **SOLID Principles**: Single responsibility, Open-closed, Liskov substitution, Interface segregation, Dependency inversion

## Component Details

### Lightroom Plugin (Lua)
- Communicates with backend via REST API
- Provides modern Adobe-style UI panel
- Handles photo selection, batch operations, and settings
- Implements export/import hooks

### Backend API (FastAPI)
- RESTful endpoints with OpenAPI documentation
- JWT-based authentication
- Request validation via Pydantic schemas
- Background task processing for batch jobs

### AI Engine
- Modular design with pluggable model backends
- Supports both ONNX Runtime and PyTorch
- GPU acceleration via CUDA, TensorRT, or Apple Metal
- Graceful fallback to rule-based algorithms

### Database
- SQLite for local deployments
- Async SQLAlchemy for non-blocking access
- Migration support via Alembic
- Efficient querying with indexes

## Security Architecture

- JWT tokens with short expiration
- Refresh token rotation
- bcrypt password hashing
- Encrypted license storage
- Input validation at API layer
- HTTPS support for production

## Deployment Options

1. **Local**: Backend runs on user's machine
2. **Cloud**: Backend deployed on cloud infrastructure
3. **Hybrid**: Local processing with optional cloud AI
