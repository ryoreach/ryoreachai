# Ryoreach AI Installation Guide

## System Requirements

### Minimum Requirements
- **OS**: Windows 10/11, macOS 12+, or Linux (Ubuntu 20.04+)
- **CPU**: Intel Core i5 or AMD Ryzen 5 (quad-core)
- **RAM**: 8 GB
- **Storage**: 2 GB free space
- **Python**: 3.10 or higher
- **Adobe Lightroom Classic**: 2023 or later

### Recommended Requirements
- **CPU**: Intel Core i7/i9 or AMD Ryzen 7/9
- **RAM**: 16 GB or more
- **GPU**: NVIDIA GPU with 6GB+ VRAM (CUDA support)
- **Storage**: 10 GB free space (for models and cache)
- **Adobe Lightroom Classic**: Latest version

## Installation Steps

### Method 1: Automatic Installer (Recommended)

#### Windows
```powershell
python installer.py
```

#### macOS / Linux
```bash
python3 installer.py
```

The installer will:
1. Check system prerequisites
2. Create installation directories
3. Install Python dependencies
4. Install the Lightroom Classic plugin
5. Configure auto-start
6. Create desktop shortcuts

### Method 2: Manual Installation

#### 1. Clone/Download the Repository
```bash
git clone https://github.com/ryoreachai/ryoreach-ai.git
cd ryoreach-ai
```

#### 2. Create Virtual Environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

#### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

#### 4. Configure Environment
```bash
cp .env.example .env
# Edit .env with your settings
```

#### 5. Start the Backend
```bash
uvicorn Backend.app:app --host 127.0.0.1 --port 8765 --reload
```

#### 6. Install Lightroom Plugin
Copy the `LightroomPlugin/` folder to:
- **Windows**: `%LOCALAPPDATA%\Adobe\Lightroom\Modules\`
- **macOS**: `~/Library/Application Support/Adobe/Lightroom/Modules/`
- **Linux**: `~/.local/share/Adobe/Lightroom/Modules/`

#### 7. Restart Lightroom Classic
Open Lightroom Classic and you should see "Ryoreach AI Panel" under Plugins menu.

## Verifying Installation

1. Open Lightroom Classic
2. Go to Plugins > Ryoreach AI Panel
3. Click the Settings (gear) icon
4. Click "Check" to verify backend connection
5. Status should show "Connected"

## Troubleshooting

### Backend won't start
- Check Python version: `python --version` (must be 3.10+)
- Verify port 8765 is not in use
- Check the log file at `~/.ryoreachai/logs/`

### Plugin not showing in Lightroom
- Ensure the plugin folder is in the correct location
- Restart Lightroom completely
- Check Lightroom's Plugin Manager

### Connection refused
- Ensure the backend server is running
- Check firewall settings
- Verify the backend URL in plugin settings

## Updating

### Automatic Update
```bash
python installer.py
```

### Manual Update
```bash
git pull origin main
pip install -r requirements.txt --upgrade
```
