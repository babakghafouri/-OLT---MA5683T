import os
import unittest
from unittest.mock import patch
import app
from security import validate_target
from provisioning_safety import require_legacy_write_enabled, ProvisioningDisabled

class ProductionTests(unittest.TestCase):
    def test_origin_guard_and_allowlist(self):
        with patch.dict(os.environ,{"OLT_PRODUCTION":"1","OLT_PUBLIC_ORIGIN":"https://olt.admin98.ir","OLT_ALLOWED_NETWORKS":"192.0.2.0/24","OLT_ENABLE_UNSAFE_LEGACY_APPLY":"1"}):
            self.assertEqual(app.app.test_client().post("/api/login",json={"password":"x"}).status_code,403)
            validate_target("192.0.2.12","ssh",22)
            for args in [("127.0.0.1","ssh",22),("example.org","ssh",22),("192.0.2.12","telnet",23)]:
                with self.assertRaises(ValueError): validate_target(*args)
            with self.assertRaises(ProvisioningDisabled): require_legacy_write_enabled()
            with self.assertRaises(ProvisioningDisabled): app.Conn("192.0.2.1",22,"ssh","test","test").run("save")

    def test_health_and_routes(self):
        c=app.app.test_client()
        self.assertEqual(c.get("/healthz").status_code,200)
        self.assertEqual(c.get("/ftth").status_code,200)
        self.assertIn("/api/chassis-inventory",str(app.app.url_map))
