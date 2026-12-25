"""Production entry point. Keep one worker for the in-memory OLT manager."""
import os

for name in ("UI_PASSWORD", "SECRET_KEY", "OLT_DEVICE_FILE", "OLT_KNOWN_HOSTS"):
    if not os.environ.get(name):
        raise RuntimeError(f"Missing production setting: {name}")
if os.environ.get("OLT_ENABLE_UNSAFE_LEGACY_APPLY") == "1":
    raise RuntimeError("Unsafe provisioning is forbidden in production")

from app import app

app.config.update(SESSION_COOKIE_SECURE=True, SESSION_COOKIE_HTTPONLY=True,
                  SESSION_COOKIE_SAMESITE="Strict")
