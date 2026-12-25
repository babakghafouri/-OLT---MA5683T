import unittest
from unittest.mock import Mock, patch

import app


class TelnetLoginTests(unittest.TestCase):
    def setUp(self):
        self.conn = app.Conn("192.0.2.1", 2323, "telnet", "operator", " lab-only! ")
        self.sock = self.conn.sock = Mock()
        self.prompts = [b">>User na", b"me:", b"\r\n>>User password:"]

    def test_fragmented_history_banner_is_not_a_second_login(self):
        self.sock.recv.side_effect = self.prompts + [
            b"\r\nLast login:", b" yesterday\r\nUser fail login information:\r\n",
            b"\x1b[32mMA5683T>\x1b[0m",
        ]
        self.conn._login_telnet()
        self.assertEqual(self.conn.prompt, "MA5683T>")
        self.assertEqual([x.args[0] for x in self.sock.sendall.call_args_list],
                         [b"operator\r\n", b" lab-only! \r\n"])

    def test_no_retry_or_secret_in_errors(self):
        for response, expected in [(b"Login:", "دوباره"), (b"Password:", "دوباره"),
                                   (b"Login incorrect", "رد کرد"),
                                   (b"Reached upper limit", "محدودیت")]:
            with self.subTest(response=response):
                self.sock.reset_mock()
                self.sock.recv.side_effect = [b"Username:", b"Password:", b" lab-only! \r\n" + response]
                with self.assertRaisesRegex(app.OLTError, expected) as error:
                    self.conn._login_telnet()
                self.assertNotIn("lab-only", str(error.exception))
                self.assertEqual(self.sock.sendall.call_count, 2)

    def test_connect_reports_limit_before_requesting_password(self):
        self.sock.recv.side_effect = [b"Too many users"]
        with patch.object(app.socket, "create_connection", return_value=self.sock), \
             patch.object(app, "UI_PASSWORD", ""):
            response = app.app.test_client().post("/api/connect", json=dict(
                host="192.0.2.1", proto="telnet", port=2323, user="operator", password="lab-only"))
        self.assertEqual(response.status_code, 400)
        self.assertIn("محدودیت", response.get_json()["error"])
        self.sock.sendall.assert_not_called()
        self.sock.close.assert_called_once()
