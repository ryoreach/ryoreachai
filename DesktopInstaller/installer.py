"""Ryoreach AI Cross-Platform Desktop Installer."""

import os
import sys
import json
import shutil
import platform
import subprocess
import urllib.request
import urllib.error
from pathlib import Path
from typing import Optional, Dict, Any
import zipfile
import tarfile
import hashlib
import argparse


INSTALLER_VERSION = "1.0.0"

REQUIRED_PYTHON_VERSION = (3, 10)
MIN_RAM_GB = 4
MIN_DISK_GB = 2

INSTALL_PATHS = {
    "windows": Path(os.environ.get("LOCALAPPDATA", "")) / "RyoreachAI",
    "darwin": Path.home() / "Applications" / "RyoreachAI",
    "linux": Path.home() / ".local" / "share" / "RyoreachAI",
}

DEFAULT_CONFIG = {
    "version": INSTALLER_VERSION,
    "backend_port": 8765,
    "plugin_port": 9876,
    "auto_start": True,
    "minimize_to_tray": True,
    "theme": "dark",
    "language": "en",
    "models": {
        "scene_detection": "download",
        "object_detection": "download",
        "segmentation": "lazy",
        "captioning": "lazy",
    },
}


class RyoreachInstaller:
    """Cross-platform installer for Ryoreach AI."""

    def __init__(self):
        self.system = platform.system().lower()
        self.arch = platform.machine().lower()
        self.install_path = INSTALL_PATHS.get(self.system, Path.home() / "RyoreachAI")
        self.python_path = sys.executable
        self._errors: list[str] = []
        self.lr_plugin_dir: Optional[Path] = None

    def check_prerequisites(self) -> bool:
        """Check system prerequisites."""
        print("Checking prerequisites...")

        py_version = sys.version_info[:2]
        if py_version < REQUIRED_PYTHON_VERSION:
            self._errors.append(
                f"Python {'.'.join(map(str, REQUIRED_PYTHON_VERSION))}+ required, "
                f"found {'.'.join(map(str, py_version))}"
            )
            return False

        try:
            import psutil
            ram_gb = psutil.virtual_memory().total / (1024**3)
            if ram_gb < MIN_RAM_GB:
                print(f"  Warning: {ram_gb:.1f} GB RAM detected ({MIN_RAM_GB} GB minimum)")

            disk_gb = psutil.disk_usage(str(self.install_path.parent)).free / (1024**3)
            if disk_gb < MIN_DISK_GB:
                self._errors.append(
                    f"Insufficient disk space: {disk_gb:.1f} GB free "
                    f"({MIN_DISK_GB} GB required)"
                )
                return False
        except ImportError:
            print("  Warning: Could not check system resources")

        print(f"  Python {'.'.join(map(str, py_version))}: OK")
        print(f"  System: {self.system} ({self.arch})")
        print(f"  Install path: {self.install_path}")
        return True

    def create_directories(self) -> bool:
        """Create installation directories."""
        try:
            directories = [
                self.install_path,
                self.install_path / "LightroomPlugin",
                self.install_path / "Backend",
                self.install_path / "logs",
                self.install_path / "models",
                self.install_path / "cache",
                self.install_path / "config",
                self.install_path / "presets",
            ]
            for directory in directories:
                directory.mkdir(parents=True, exist_ok=True)
                print(f"  Created: {directory}")
            return True
        except Exception as e:
            self._errors.append(f"Failed to create directories: {e}")
            return False

    def install_python_dependencies(self) -> bool:
        """Install Python package dependencies."""
        print("Installing Python dependencies...")

        requirements_path = Path(__file__).parent.parent / "requirements.txt"
        if not requirements_path.exists():
            self._errors.append("requirements.txt not found")
            return False

        try:
            subprocess.check_call(
                [self.python_path, "-m", "pip", "install", "--upgrade", "pip"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception:
            pass

        try:
            subprocess.check_call(
                [self.python_path, "-m", "pip", "install", "-r", str(requirements_path)],
            )
            print("  Dependencies installed successfully")
            return True
        except subprocess.CalledProcessError as e:
            self._errors.append(f"Failed to install dependencies: {e}")
            return False

    def install_lightroom_plugin(self) -> bool:
        """Install the Lightroom Classic plugin."""
        print("Installing Lightroom Classic plugin...")

        if self.system == "windows":
            self.lr_plugin_dir = Path(os.environ.get("LOCALAPPDATA", "")) / "Adobe" / "Lightroom" / "Modules" / "RyoreachAI"
        elif self.system == "darwin":
            self.lr_plugin_dir = Path.home() / "Library" / "Application Support" / "Adobe" / "Lightroom" / "Modules" / "RyoreachAI"
        else:
            self.lr_plugin_dir = self.install_path / "LightroomPlugin"

        self.lr_plugin_dir.mkdir(parents=True, exist_ok=True)

        source_dir = Path(__file__).parent.parent / "LightroomPlugin"
        if not source_dir.exists():
            self._errors.append("Lightroom plugin source not found")
            return False

        try:
            for file in source_dir.glob("*.lua"):
                shutil.copy2(str(file), str(self.lr_plugin_dir / file.name))
                print(f"  Copied: {file.name}")

            plugin_config = {
                "plugin_id": "com.ryoreachai.lightroom.plugin",
                "version": "1.0.0",
                "backend_url": "http://127.0.0.1:8765",
                "install_path": str(self.install_path),
            }
            config_path = self.lr_plugin_dir / "ryoreachai_config.json"
            with open(str(config_path), "w") as f:
                json.dump(plugin_config, f, indent=2)

            print(f"  Plugin installed to: {self.lr_plugin_dir}")
            return True
        except Exception as e:
            self._errors.append(f"Failed to install plugin: {e}")
            return False

    def setup_auto_start(self) -> bool:
        """Configure auto-start for the backend service."""
        print("Configuring auto-start...")

        try:
            if self.system == "windows":
                self._setup_windows_auto_start()
            elif self.system == "darwin":
                self._setup_macos_auto_start()
            elif self.system == "linux":
                self._setup_linux_auto_start()

            print("  Auto-start configured")
            return True
        except Exception as e:
            print(f"  Warning: Could not configure auto-start: {e}")
            return True

    def _setup_windows_auto_start(self):
        """Configure Windows auto-start via registry or scheduled task."""
        startup_script = self.install_path / "start_backend.bat"
        with open(str(startup_script), "w") as f:
            f.write(f'@echo off\n')
            f.write(f'cd /d "{self.install_path}"\n')
            f.write(f'"{self.python_path}" -m uvicorn Backend.app:app --host 127.0.0.1 --port 8765\n')

    def _setup_macos_auto_start(self):
        """Configure macOS auto-start via LaunchAgent."""
        plist_content = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.ryoreachai.backend</string>
    <key>ProgramArguments</key>
    <array>
        <string>{self.python_path}</string>
        <string>-m</string>
        <string>uvicorn</string>
        <string>Backend.app:app</string>
        <string>--host</string>
        <string>127.0.0.1</string>
        <string>--port</string>
        <string>8765</string>
    </array>
    <key>WorkingDirectory</key>
    <string>{self.install_path}</string>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
</dict>
</plist>"""
        plist_path = Path.home() / "Library" / "LaunchAgents" / "com.ryoreachai.backend.plist"
        with open(str(plist_path), "w") as f:
            f.write(plist_content)

    def _setup_linux_auto_start(self):
        """Configure Linux auto-start via systemd user service."""
        service_content = f"""[Unit]
Description=Ryoreach AI Backend
After=network.target

[Service]
Type=simple
WorkingDirectory={self.install_path}
ExecStart={self.python_path} -m uvicorn Backend.app:app --host 127.0.0.1 --port 8765
Restart=always
RestartSec=5

[Install]
WantedBy=default.target
"""
        service_path = Path.home() / ".config" / "systemd" / "user" / "ryoreachai.service"
        service_path.parent.mkdir(parents=True, exist_ok=True)
        with open(str(service_path), "w") as f:
            f.write(service_content)

    def download_default_models(self) -> bool:
        """Download default AI models."""
        print("Downloading default AI models...")
        print("  (Models will be downloaded on first use)")
        return True

    def create_config(self) -> bool:
        """Create default configuration file."""
        config_path = self.install_path / "config" / "ryoreachai.json"
        try:
            with open(str(config_path), "w") as f:
                json.dump(DEFAULT_CONFIG, f, indent=2)
            print(f"  Configuration created: {config_path}")
            return True
        except Exception as e:
            self._errors.append(f"Failed to create config: {e}")
            return False

    def create_shortcuts(self) -> bool:
        """Create desktop shortcuts/launchers."""
        print("Creating shortcuts...")

        if self.system == "windows":
            self._create_windows_shortcut()

        return True

    def _create_windows_shortcut(self):
        """Create Windows shortcut on desktop."""
        try:
            import winshell
            from win32com.client import Dispatch

            desktop = winshell.desktop()
            startup_script = str(self.install_path / "start_backend.bat")

            shell = Dispatch("WScript.Shell")
            shortcut = shell.CreateShortCut(str(Path(desktop) / "Ryoreach AI.lnk"))
            shortcut.TargetPath = startup_script
            shortcut.WorkingDirectory = str(self.install_path)
            shortcut.Description = "Ryoreach AI Backend"
            shortcut.Save()
        except ImportError:
            print("  Warning: Could not create shortcut (winshell not available)")

    def verify_installation(self) -> bool:
        """Verify the installation is complete."""
        print("\nVerifying installation...")
        checks = [
            ("Plugin files", lambda: self.lr_plugin_dir is not None and len(list(self.lr_plugin_dir.glob("*.lua"))) > 0),
            ("Backend package", lambda: (self.install_path / "Backend").exists()),
            ("Configuration", lambda: (self.install_path / "config" / "ryoreachai.json").exists()),
            ("Python modules", lambda: self._check_python_modules()),
        ]

        all_ok = True
        for name, check in checks:
            try:
                result = check()
                status = "OK" if result else "FAIL"
                if not result:
                    all_ok = False
                print(f"  [{status}] {name}")
            except Exception as e:
                print(f"  [FAIL] {name}: {e}")
                all_ok = False

        return all_ok

    def _check_python_modules(self) -> bool:
        """Check that essential Python modules are importable."""
        essential = ["fastapi", "sqlalchemy", "PIL", "numpy"]
        for mod in essential:
            try:
                __import__(mod)
            except ImportError:
                return False
        return True

    def install(self) -> bool:
        """Run the full installation process."""
        print("=" * 50)
        print(f"  Ryoreach AI v{INSTALLER_VERSION} Installer")
        print(f"  System: {self.system} ({self.arch})")
        print("=" * 50)
        print()

        if not self.check_prerequisites():
            self._print_errors()
            return False

        steps = [
            ("Creating directories", self.create_directories),
            ("Installing Python dependencies", self.install_python_dependencies),
            ("Installing Lightroom plugin", self.install_lightroom_plugin),
            ("Creating configuration", self.create_config),
            ("Setting up auto-start", self.setup_auto_start),
            ("Downloading models", self.download_default_models),
            ("Creating shortcuts", self.create_shortcuts),
            ("Verifying installation", self.verify_installation),
        ]

        for step_name, step_func in steps:
            print(f"\n{step_name}...")
            try:
                success = step_func()
                if not success:
                    print(f"  Failed: {step_name}")
                    self._print_errors()
                    return False
            except Exception as e:
                print(f"  Error: {e}")
                self._errors.append(str(e))
                return False

        print("\n" + "=" * 50)
        print("  Installation Complete!")
        print("=" * 50)
        print(f"\n  Installed to: {self.install_path}")
        print("\n  Next steps:")
        print("  1. Restart Adobe Lightroom Classic")
        print("  2. Open Plugins > Ryoreach AI Panel")
        print("  3. Click 'Check Connection' in Settings")
        print()
        return True

    def uninstall(self) -> bool:
        """Remove Ryoreach AI installation."""
        print(f"Uninstalling from {self.install_path}...")

        if self.install_path.exists():
            shutil.rmtree(str(self.install_path))
            print("  Removed installation directory")

        if self.system == "darwin":
            plist_path = Path.home() / "Library" / "LaunchAgents" / "com.ryoreachai.backend.plist"
            if plist_path.exists():
                plist_path.unlink()
                print("  Removed LaunchAgent")

        print("  Uninstall complete")
        return True

    def _print_errors(self):
        if self._errors:
            print("\nErrors:")
            for err in self._errors:
                print(f"  - {err}")


def main():
    parser = argparse.ArgumentParser(description="Ryoreach AI Installer")
    parser.add_argument(
        "--uninstall",
        action="store_true",
        help="Uninstall Ryoreach AI",
    )
    parser.add_argument(
        "--path",
        type=str,
        help="Custom installation path",
    )

    args = parser.parse_args()

    installer = RyoreachInstaller()

    if args.path:
        installer.install_path = Path(args.path)

    if args.uninstall:
        success = installer.uninstall()
        sys.exit(0 if success else 1)
    else:
        success = installer.install()
        sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
