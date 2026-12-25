"""Safety policy for the legacy MA5683T provisioning endpoint.

All commands that modify the OLT are disabled by default until the new
firmware-aware plan/backup/apply pipeline passes lab acceptance. Set the
explicit emergency compatibility flag only on an isolated lab instance.
"""
import os

class ProvisioningDisabled(RuntimeError):
    pass

def legacy_write_enabled() -> bool:
    return os.environ.get("OLT_PRODUCTION") != "1" and os.environ.get("OLT_ENABLE_UNSAFE_LEGACY_APPLY", "").strip() == "1"

def require_legacy_write_enabled() -> None:
    if not legacy_write_enabled():
        raise ProvisioningDisabled(
            "Legacy ONT write commands are disabled: use a verified "
            "firmware-aware provisioning workflow with backup and approval. "
            "OLT_ENABLE_UNSAFE_LEGACY_APPLY=1 is for isolated lab compatibility only."
        )
