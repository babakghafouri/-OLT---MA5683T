import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import app

class DeviceCatalogSafetyTests(unittest.TestCase):
    def test_invalid_catalog_is_not_treated_as_empty(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "devices.json"
            for raw in ("{broken", "{}", "null"):
                path.write_text(raw, encoding="utf-8")
                with patch.object(app, "DEVICE_FILE", path):
                    with self.assertRaises(app.OLTError):
                        app.load_devices()
                self.assertEqual(path.read_text(encoding="utf-8"), raw)

    def test_missing_catalog_is_empty(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(app, "DEVICE_FILE", Path(directory) / "devices.json"):
                self.assertEqual(app.load_devices(), [])
