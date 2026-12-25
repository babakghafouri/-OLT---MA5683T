"""Offline regression: real Flask routes, simulated Huawei CLI, no provisioning."""
import os
import threading
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

import app


class LabDevice:
    host, proto, prompt = "192.0.2.1", "lab", "lab#"
    discovery = "F/S/P : 0/ 1/ 2\nOnt SN : 48575443abcdef12\nOnt EquipmentID : HG8245H"

    def run(self, cmd, timeout=30):
        if cmd == "display ont autofind all":
            return self.discovery
        if cmd == "display ont info 0 1 2 all":
            return "Total number of ONTs : 0"
        raise AssertionError(cmd)


def check():
    device = LabDevice()
    server = make_server("127.0.0.1", 0, app.app)
    origin = f"http://127.0.0.1:{server.server_port}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with patch.object(app.MANAGER, "get", return_value=device), sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
            signer = app.app.session_interface.get_signing_serializer(app.app)
            for width in (1440, 390):
                page = browser.new_page(viewport={"width": width, "height": 900})
                page.context.add_cookies([dict(name=app.app.config["SESSION_COOKIE_NAME"],
                    value=signer.dumps(dict(auth=True, active_olt_id="lab")), url=origin)])
                page.route("**/api/overview**", lambda r: r.fulfill(json={}))
                page.route("**/api/chassis-inventory**", lambda r: r.fulfill(json={}))
                device.discovery = LabDevice.discovery
                page.goto(origin)
                expect(page.locator("#afCount")).to_have_text("1")
                if width == 390:
                    page.locator("#burgerBtn").click()
                page.locator('[data-tab="new"]').click()
                page.locator("#afList button").click()
                expect(page.locator("#sn")).to_have_value("48575443ABCDEF12")
                expect(page.locator("#fsp")).to_have_value("0/1/2")
                expect(page.locator("#ontid")).to_have_value("0")
                if os.getenv("SCREENSHOTS"):
                    page.screenshot(path=f"{os.environ['SCREENSHOTS']}/autofind-{width}.png")
                device.discovery = "Failure: Permission denied"
                page.locator("#refresh").click()
                expect(page.locator("#afList [role=alert]")).to_be_visible()
                expect(page.locator("#afList button")).to_have_count(0)
                device.discovery = "Failure: There is no ONT autofind"
                page.locator("#refresh").click()
                expect(page.locator("#afList")).to_contain_text("ONT جدیدی پیدا نشد")
                # Navigate through the same detail loader used by a port row.
                page.route("**/api/verify?*", lambda r: r.fulfill(json={"details": {
                    "cpu_occupation": "8%", "memory_occupation": "96%",
                    "rx_power_dbm": 0, "tx_power_dbm": "2.38",
                    "olt_rx_power_dbm": "-13.89", "distance_m": 3818,
                }}))
                page.evaluate("setTab('ports'); openDetail('0/1/2', {id: 0})")
                detail = page.locator("#viewOntDetail")
                expect(detail.locator(".gauge-arc-svg path")).to_have_count(56)
                expect(detail.locator(".gauge-val-crit")).to_have_text("96%")
                expect(detail.locator(".power-row strong")).to_have_text(
                    ["0 dBm", "2.38 dBm", "-13.89 dBm", "—"])
                assert page.evaluate("document.body.scrollWidth <= innerWidth")
                page.locator("#ontDetailBack").click()
                expect(page.locator("#viewPorts")).to_be_visible()
                page.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    check()
