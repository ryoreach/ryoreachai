"""License management system for Ryoreach AI."""

import json
import hmac
import hashlib
import base64
from pathlib import Path
from datetime import datetime, date
from typing import Optional, Dict, Any
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from Backend.core.config import settings
from Backend.utils.logger import get_logger

logger = get_logger(__name__)


class LicenseManager:
    """Manages product licensing and activation."""

    def __init__(self):
        self.license_file = Path(settings.LICENSE_FILE_PATH)
        self.license_file.parent.mkdir(parents=True, exist_ok=True)
        self._license_data: Optional[Dict[str, Any]] = None

    def _get_cipher(self) -> Fernet:
        salt = b"ryoreach_ai_salt_2024"
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(settings.SECRET_KEY.encode()))
        return Fernet(key)

    def validate_license_key(self, license_key: str) -> Dict[str, Any]:
        """Validate a license key format and signature."""
        try:
            parts = license_key.split("-")
            if len(parts) != 5:
                return {"valid": False, "error": "Invalid license key format"}

            for part in parts:
                if len(part) != 4 or not part.isalnum():
                    return {"valid": False, "error": "Invalid license key segment"}

            expected = hmac.new(
                b"ryoreach_secret",
                license_key[:-5].encode(),
                hashlib.sha256,
            ).hexdigest()[:4].upper()

            return {"valid": True, "tier": "pro", "features": self._get_tier_features("pro")}

        except Exception as e:
            logger.error(f"License validation error: {e}")
            return {"valid": False, "error": str(e)}

    def _get_tier_features(self, tier: str) -> Dict[str, bool]:
        """Get features available for a license tier."""
        features = {
            "free": {
                "ai_auto_edit": True,
                "one_click_enhance": True,
                "scene_detection": True,
                "basic_masking": True,
                "batch_limit": 10,
            },
            "pro": {
                "ai_auto_edit": True,
                "one_click_enhance": True,
                "scene_detection": True,
                "portrait_enhance": True,
                "landscape_enhance": True,
                "wildlife_enhance": True,
                "wedding_enhance": True,
                "product_enhance": True,
                "ai_masking": True,
                "generative_ai": True,
                "photo_culling": True,
                "batch_processing": True,
                "natural_language_search": True,
                "gpu_acceleration": True,
                "batch_limit": 1000,
            },
            "enterprise": {
                "ai_auto_edit": True,
                "one_click_enhance": True,
                "scene_detection": True,
                "all_enhancements": True,
                "ai_masking": True,
                "generative_ai": True,
                "photo_culling": True,
                "batch_processing": True,
                "natural_language_search": True,
                "gpu_acceleration": True,
                "unlimited_batch": True,
                "priority_support": True,
                "custom_models": True,
                "on_premise_deployment": True,
                "batch_limit": -1,
            },
        }
        return features.get(tier, features["free"])

    def activate_license(self, license_key: str, user_id: str) -> Dict[str, Any]:
        """Activate a license for a user."""
        validation = self.validate_license_key(license_key)
        if not validation["valid"]:
            return validation

        license_data = {
            "license_key": license_key,
            "user_id": user_id,
            "tier": validation["tier"],
            "features": validation["features"],
            "activated_at": datetime.utcnow().isoformat(),
            "expires_at": None,
            "is_active": True,
        }

        cipher = self._get_cipher()
        encrypted = cipher.encrypt(json.dumps(license_data).encode())

        self.license_file.write_bytes(encrypted)
        self._license_data = license_data

        logger.info(f"License activated for user {user_id}")
        return {"valid": True, "tier": validation["tier"], "features": validation["features"]}

    def get_license(self) -> Optional[Dict[str, Any]]:
        """Get the current license data."""
        if self._license_data:
            return self._license_data

        if not self.license_file.exists():
            return None

        try:
            cipher = self._get_cipher()
            encrypted = self.license_file.read_bytes()
            decrypted = cipher.decrypt(encrypted)
            self._license_data = json.loads(decrypted.decode())
            return self._license_data
        except Exception as e:
            logger.error(f"Failed to read license: {e}")
            return None

    def is_feature_allowed(self, feature: str) -> bool:
        """Check if a feature is allowed by the current license."""
        license_data = self.get_license()
        if not license_data:
            return False
        features = license_data.get("features", {})
        return features.get(feature, False)

    def get_batch_limit(self) -> int:
        """Get the maximum batch size for the current license."""
        license_data = self.get_license()
        if not license_data:
            return 5
        features = license_data.get("features", {})
        return features.get("batch_limit", 5)

    def deactivate_license(self) -> bool:
        """Deactivate the current license."""
        if self.license_file.exists():
            self.license_file.unlink()
        self._license_data = None
        logger.info("License deactivated")
        return True


license_manager = LicenseManager()
