"""Automatic update checker for Ryoreach AI."""

import json
import hashlib
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import urllib.request
import urllib.error

from Backend.core.config import settings
from Backend.utils.logger import get_logger

logger = get_logger(__name__)


class UpdateChecker:
    """Checks for and manages application updates."""

    def __init__(self):
        self.update_url = settings.UPDATE_CHECK_URL
        self.check_interval = timedelta(hours=settings.UPDATE_CHECK_INTERVAL_HOURS)
        self._last_check_file = Path(settings.CACHE_DIR) / "last_update_check.json"

    def _get_last_check_time(self) -> Optional[datetime]:
        """Get the timestamp of the last update check."""
        if not self._last_check_file.exists():
            return None
        try:
            data = json.loads(self._last_check_file.read_text())
            return datetime.fromisoformat(data.get("last_check", ""))
        except Exception:
            return None

    def _save_check_time(self):
        """Save the timestamp of this update check."""
        self._last_check_file.parent.mkdir(parents=True, exist_ok=True)
        data = {"last_check": datetime.utcnow().isoformat()}
        self._last_check_file.write_text(json.dumps(data))

    def should_check(self) -> bool:
        """Determine if it's time to check for updates."""
        last_check = self._get_last_check_time()
        if last_check is None:
            return True
        return datetime.utcnow() - last_check > self.check_interval

    async def check_for_updates(self) -> Dict[str, Any]:
        """Check for available updates."""
        if not self.should_check():
            return {"check_required": False}

        try:
            req = urllib.request.Request(
                self.update_url,
                headers={"User-Agent": f"RyoreachAI/{settings.VERSION}"},
            )
            with urllib.request.urlopen(req, timeout=10) as response:
                data = json.loads(response.read().decode())

            self._save_check_time()

            latest_version = data.get("version", "")
            download_url = data.get("download_url", "")
            release_notes = data.get("release_notes", "")

            has_update = self._compare_versions(latest_version, settings.VERSION) > 0

            return {
                "check_required": True,
                "has_update": has_update,
                "current_version": settings.VERSION,
                "latest_version": latest_version,
                "download_url": download_url,
                "release_notes": release_notes,
                "checked_at": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.warning("Update check failed: %s", e)
            return {
                "check_required": True,
                "has_update": False,
                "error": str(e),
            }

    def _compare_versions(self, v1: str, v2: str) -> int:
        """Compare two version strings. Returns >0 if v1 is newer."""
        try:
            parts1 = [int(x) for x in v1.split(".")]
            parts2 = [int(x) for x in v2.split(".")]
            for a, b in zip(parts1, parts2):
                if a > b:
                    return 1
                if a < b:
                    return -1
            return len(parts1) - len(parts2)
        except Exception:
            return 0

    def verify_download(self, file_path: Path, expected_hash: str) -> bool:
        """Verify the integrity of a downloaded update file."""
        try:
            sha256 = hashlib.sha256()
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(65536), b""):
                    sha256.update(chunk)
            return sha256.hexdigest() == expected_hash
        except Exception as e:
            logger.error("Download verification failed: %s", e)
            return False


update_checker = UpdateChecker()
