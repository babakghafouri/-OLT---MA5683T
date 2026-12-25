import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from cryptography.fernet import Fernet
import app
from ftth import validate

class FTTHTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.env = patch.dict(os.environ, {"OLT_FTTH_DB":str(Path(self.temp.name)/"test.sqlite3"),"OLT_BACKUP_KEY":Fernet.generate_key().decode()})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.devices = patch.object(app,"load_devices",return_value=[{"id":"test"},{"id":"other"}])
        self.devices.start()
        self.addCleanup(self.devices.stop)
        self.client = app.app.test_client()
        self.url = "/api/ftth/test"
        self.vlan = {"kind":"vlan","key":"internet","name":"Internet","vlan":150}

    def test_revision_backup_restore_rollback(self):
        r=self.client.put(self.url,json={"revision":0,"items":[self.vlan]})
        self.assertEqual(r.status_code,200)
        first=r.json["revision"]
        token=self.client.get(self.url+"/backup").data.decode()
        r=self.client.put(self.url,json={"revision":first,"items":[]})
        second=r.json["revision"]
        self.assertEqual(self.client.put(self.url,json={"revision":first,"items":[]}).status_code,409)
        self.assertEqual(self.client.post(self.url+"/restore",json={"token":token}).json["items"],[self.vlan])
        self.assertEqual(self.client.get(self.url).json["items"],[])
        r=self.client.post(self.url+"/restore",json={"token":token,"revision":second,"confirm":"RESTORE LOCAL ONLY"})
        self.assertEqual(r.status_code,200)
        self.assertEqual(self.client.get(self.url).json["items"],[self.vlan])
        r=self.client.post(self.url+"/rollback",json={"target":second,"revision":r.json["revision"],"confirm":"ROLLBACK LOCAL ONLY"})
        self.assertEqual(r.status_code,200)
        self.assertEqual(self.client.get(self.url).json["items"],[])
        self.assertEqual(self.client.post("/api/ftth/other/restore",json={"token":token}).status_code,400)

    def test_invalid_references_and_duplicate_numbers(self):
        with self.assertRaises(ValueError): validate([self.vlan,{**self.vlan,"key":"other"}])
        with self.assertRaises(ValueError): validate([{"kind":"plan","key":"p","name":"p","vlan":"x","line":"x","service":"x","traffic":"x"}])
        self.assertEqual(self.client.put(self.url,json={"revision":0,"items":[{**self.vlan,"vlan":4095}]}).status_code,400)
        self.assertEqual(self.client.get(self.url).json["revision"],0)
