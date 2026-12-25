import os
import unittest
import subprocess
import sys
import tempfile
from pathlib import Path
from cryptography.fernet import Fernet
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


    def test_real_wsgi_startup_and_auth(self):
        with tempfile.TemporaryDirectory() as tmp:
            known = Path(tmp)/"known_hosts"
            known.touch()
            env = dict(os.environ, OLT_PUBLIC_ORIGIN="https://olt.admin98.ir",
                       OLT_ALLOWED_NETWORKS="192.0.2.0/24", OLT_ENABLE_UNSAFE_LEGACY_APPLY="0",
                       SECRET_KEY="test-secret-"*4, UI_PASSWORD="test-only-strong-password",
                       OLT_DEVICE_FILE=str(Path(tmp)/"devices.json"), OLT_KNOWN_HOSTS=str(known),
                       OLT_BACKUP_KEY=Fernet.generate_key().decode())
            code = """
from wsgi import app
c = app.test_client()
url = 'https://olt.admin98.ir'
assert c.get('/healthz', base_url='http://127.0.0.1').json['write_enabled'] is False
assert c.get('/api/devices', base_url=url).status_code == 401
assert c.post('/api/login', base_url=url, json={'password':'test-only-strong-password'}).status_code == 403
r = c.post('/api/login', base_url=url, headers={'Origin':url}, json={'password':'test-only-strong-password'})
assert r.status_code == 200
assert all(x in r.headers['Set-Cookie'] for x in ('Secure','HttpOnly','SameSite=Strict'))
assert c.get('/api/devices', base_url=url).status_code == 200
"""
            subprocess.run([sys.executable,"-c",code],cwd=Path(__file__).parent,env=env,check=True)
            env["OLT_ENABLE_UNSAFE_LEGACY_APPLY"]="1"
            result=subprocess.run([sys.executable,"-c","import wsgi"],cwd=Path(__file__).parent,env=env,capture_output=True)
            self.assertNotEqual(result.returncode,0)
