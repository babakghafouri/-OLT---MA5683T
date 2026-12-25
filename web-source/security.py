"""Fail-closed production policy; no credentials or device addresses in source."""
import ipaddress
import os
import re
from datetime import timedelta
from urllib.parse import urlsplit
from cryptography.fernet import Fernet

def production():
    return os.environ.get("OLT_PRODUCTION") == "1"

def networks():
    return [ipaddress.ip_network(x.strip(), strict=True)
            for x in os.environ.get("OLT_ALLOWED_NETWORKS", "").split(",") if x.strip()]

def validate_target(host, proto, port):
    if not production():
        return
    try:
        addr = ipaddress.ip_address(host)
    except ValueError:
        raise ValueError("Production OLT target must be an allowlisted IP address") from None
    if addr.is_loopback or addr.is_link_local or addr.is_multicast or addr.is_unspecified or not any(addr in n for n in networks()):
        raise ValueError("OLT target is outside the management allowlist")
    if proto != "ssh" and not (proto == "telnet" and os.environ.get("OLT_ALLOW_TELNET") == "1"):
        raise ValueError("Telnet is disabled; use verified SSH")
    if port not in (22, 23) and str(port) not in os.environ.get("OLT_ALLOWED_PORTS", "").split(","):
        raise ValueError("OLT port is outside the management allowlist")

def credentials(user, password):
    if not user or not password or any(ord(c) < 32 or ord(c) == 127 for c in user + password):
        raise ValueError("Invalid OLT credentials")

def configure(app):
    app.config.update(MAX_CONTENT_LENGTH=2 * 1024 * 1024,
                      SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Strict",
                      PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
                      SESSION_REFRESH_EACH_REQUEST=False)
    if not production():
        return
    for name in ("UI_PASSWORD", "SECRET_KEY", "OLT_DEVICE_FILE", "OLT_KNOWN_HOSTS", "OLT_PUBLIC_ORIGIN", "OLT_BACKUP_KEY"):
        if not os.environ.get(name):
            raise RuntimeError(f"Missing production setting: {name}")
    if len(os.environ["SECRET_KEY"]) < 32 or len(os.environ["UI_PASSWORD"]) < 12:
        raise RuntimeError("Use a strong panel password and persistent secret key")
    origin = urlsplit(os.environ["OLT_PUBLIC_ORIGIN"])
    if origin.scheme != "https" or not origin.hostname or origin.path or origin.query or origin.fragment or origin.username:
        raise RuntimeError("OLT_PUBLIC_ORIGIN must be an HTTPS origin without a path")
    if not networks():
        raise RuntimeError("Set OLT_ALLOWED_NETWORKS to the management subnets")
    if os.environ.get("OLT_ENABLE_UNSAFE_LEGACY_APPLY") == "1":
        raise RuntimeError("Unsafe provisioning forbidden in production")
    Fernet(os.environ["OLT_BACKUP_KEY"].encode())
    app.config.update(SESSION_COOKIE_SECURE=True, TRUSTED_HOSTS=[origin.hostname, "127.0.0.1"])
