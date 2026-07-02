# Ryoreach AI - AI-Powered Adobe Lightroom Classic Plugin

Ryoreach AI is a professional-grade AI assistant for Adobe Lightroom Classic that helps photographers edit faster using Computer Vision, Deep Learning, and Generative AI.

## Features

- AI Auto Edit with scene-aware adjustments
- One-Click Enhancement for any photo
- Specialized enhancements: Portrait, Landscape, Wildlife, Wedding, Product, Night, Street, Travel, Food, Drone, Architecture, Sports, Macro, Real Estate
- AI Scene Detection (29+ scene types)
- AI Masking (Sky, People, Faces, Objects, and more)
- Generative AI: Captions, Keywords, Titles, SEO Metadata
- Photo Culling: Closed eyes, blur, duplicates, best shot selection
- Batch processing: Editing, Export, Caption, Keyword, Metadata, Renaming, Watermark
- Natural Language Search
- GPU acceleration: CUDA, ONNX Runtime, TensorRT, Apple Metal
- Modern Adobe-style UI with Dark/Light mode
- Secure API with JWT Authentication

## Architecture

```
RyoreachAI/
├── LightroomPlugin/          # Adobe Lightroom Classic Lua Plugin
├── Backend/                  # Python FastAPI Backend
│   ├── api/                  # REST API endpoints
│   ├── services/             # Business logic services
│   ├── ai/                   # AI detection, editing, masking, generative
│   ├── models/               # ML model wrappers
│   ├── database/             # SQLite database layer
│   └── utils/               # Utility functions
├── Models/                   # ML model definitions/configs
├── DesktopInstaller/         # Installer for Windows/macOS
├── Tests/                    # Unit, integration, performance tests
└── Documentation/            # Project documentation
```

## Quick Start

1. Install Ryoreach AI using the desktop installer
2. Launch Adobe Lightroom Classic
3. Open the Ryoreach AI panel from Plugins menu
4. Select a photo and click AI Auto Edit

## Requirements

- Adobe Lightroom Classic 2023+
- Windows 10/11 or macOS 12+
- NVIDIA GPU with CUDA (recommended) or Apple Silicon
- 8GB+ RAM
- Python 3.10+ (for development)

## License

Commercial License. All rights reserved.
