import unittest
from unittest.mock import Mock, patch

import app


class AutofindTests(unittest.TestCase):
    def setUp(self):
        self.client = app.app.test_client()
        with self.client.session_transaction() as session:
            session.update(auth=True, active_olt_id="lab")

    def query(self, output):
        conn = Mock()
        conn.run.return_value = output
        with patch.object(app.MANAGER, "get", return_value=conn) as lookup:
            response = self.client.get("/api/autofind")
        lookup.assert_called_once_with("lab")
        conn.run.assert_called_once_with("display ont autofind all", timeout=60)
        return response

    def test_padded_ports_and_adjacent_records(self):
        raw = ("  F/S/P : 0/ 1/ 2\r\n  ONT SN : 48575443abcdef12 (HWTC)\r\n"
               "  ONT Equipment ID : HG8245H\r\n  Ont autofind time : 2026-01-01\r\n"
               "  F/S/P : 0/2/3\r\n  Ont SN : 4857544301234567\r\n")
        self.assertEqual(self.query(raw).get_json(), {"raw": raw, "items": [
            dict(fsp="0/1/2", sn="48575443ABCDEF12", model="HG8245H", time="2026-01-01"),
            dict(fsp="0/2/3", sn="4857544301234567", model="", time=""),
        ]})

    def test_empty_discovery(self):
        raw = "Failure: There is no ONT autofind"
        self.assertEqual(self.query(raw).get_json(), {"items": [], "raw": raw})

    def test_invalid_or_failed_queries_are_not_empty_successes(self):
        for raw in ("", "Failure: Permission denied", "F/S/P: 0/1/2\nOnt SN: incomplete",
                    "F/S/P: 0/1/2\nOnt SN: 48575443012345678"):
            with self.subTest(raw=raw):
                self.assertEqual(self.query(raw).status_code, 400)

    def test_requires_connected_device(self):
        with patch.object(app.MANAGER, "get", return_value=None):
            self.assertEqual(self.client.get("/api/autofind").status_code, 400)
