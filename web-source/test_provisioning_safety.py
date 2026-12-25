import os
import unittest
from unittest.mock import patch

import app as app_module
from provisioning_safety import ProvisioningDisabled, require_legacy_write_enabled


class LegacyProvisioningSafetyTests(unittest.TestCase):
    def setUp(self):
        self.old_password = app_module.UI_PASSWORD
        app_module.UI_PASSWORD = ""
        self.client = app_module.app.test_client()

    def tearDown(self):
        app_module.UI_PASSWORD = self.old_password

    def test_write_guard_is_disabled_by_default(self):
        with patch.dict(os.environ, {"OLT_ENABLE_UNSAFE_LEGACY_APPLY": "0"}):
            with self.assertRaises(ProvisioningDisabled):
                require_legacy_write_enabled()

    def test_write_guard_requires_exact_opt_in(self):
        with patch.dict(os.environ, {"OLT_ENABLE_UNSAFE_LEGACY_APPLY": "true"}):
            with self.assertRaises(ProvisioningDisabled):
                require_legacy_write_enabled()
        with patch.dict(os.environ, {"OLT_ENABLE_UNSAFE_LEGACY_APPLY": "1"}):
            require_legacy_write_enabled()

    def test_legacy_apply_does_not_run_commands_when_disabled(self):
        with patch.dict(os.environ, {"OLT_ENABLE_UNSAFE_LEGACY_APPLY": "0"}), \
             patch.object(app_module.MANAGER, "get", return_value=object()), \
             patch.object(app_module.MANAGER, "lock_for", return_value=__import__("threading").RLock()), \
             patch.object(app_module, "build_plan") as build:
            with self.client.session_transaction() as sess:
                sess["active_olt_id"] = "mock-olt"
            response = self.client.post("/api/apply", json={"fsp": "0/0/0"})
            self.assertEqual(response.status_code, 403)
            build.assert_not_called()


if __name__ == "__main__":
    unittest.main()
