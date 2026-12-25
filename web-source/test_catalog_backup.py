import tempfile
import unittest
from pathlib import Path
from catalog_backup import backup

class CatalogBackupTests(unittest.TestCase):
    def test_backup_preserves_bytes_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "devices.json"
            target = Path(directory) / "backup.json"
            source.write_bytes(b'[{"id":"test"}]')
            backup(source, target)
            self.assertEqual(source.read_bytes(), target.read_bytes())
            self.assertEqual(target.stat().st_mode & 0o777, 0o600)
            source.write_bytes(b'[]')
            with self.assertRaises(FileExistsError):
                backup(source, target)
            self.assertEqual(target.read_bytes(), b'[{"id":"test"}]')

    def test_invalid_source_creates_no_backup(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "devices.json"
            target = Path(directory) / "backup.json"
            source.write_bytes(b'{}')
            with self.assertRaises(ValueError):
                backup(source, target)
            self.assertFalse(target.exists())
