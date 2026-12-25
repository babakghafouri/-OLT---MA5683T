import tempfile
import unittest
from pathlib import Path
from cryptography.fernet import Fernet
from state_backup import make_backup,read_backup,restore_new
class StateBackupTests(unittest.TestCase):
    def test_roundtrip_no_overwrite_and_bad_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/"state";source.mkdir()
            raw=b'[{"id":"device-1","password_enc":"ciphertext"}]'
            (source/"devices.json").write_bytes(raw)
            c=Fernet(Fernet.generate_key()); target=root/"backup.enc"
            self.assertEqual(make_backup(source,target,c),["devices.json"])
            self.assertNotIn(raw,target.read_bytes())
            with self.assertRaises(FileExistsError): make_backup(source,target,c)
            with self.assertRaises(ValueError): read_backup(target,Fernet(Fernet.generate_key()))
            recovery=root/"restore"
            restore_new(target,recovery,c)
            self.assertEqual((recovery/"devices.json").read_bytes(),raw)
            with self.assertRaises(FileExistsError): restore_new(target,recovery,c)
            self.assertEqual((source/"devices.json").read_bytes(),raw)
    def test_refuses_sidecar(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/"ftth.sqlite3-wal").touch()
            with self.assertRaises(ValueError): make_backup(root,root/"backup.enc",Fernet(Fernet.generate_key()))
