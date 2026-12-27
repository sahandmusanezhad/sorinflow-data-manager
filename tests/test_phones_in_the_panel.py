"""
«فرستندهٔ پیامک» — the page where somebody connects a phone.
"""
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from app.models.forwarder import ForwarderDevice
from app.services import forwarder

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"


@pytest.fixture
def panel(chrome):
    """The real page with its own scripts, and a server that knows nothing but what the test puts into `says`."""
    says = {}

    def answer(route):
        path = route.request.url.partition("//panel.test/")[2].partition("?")[0]
        if path in says:
            route.fulfill(json=says[path])
        elif (FRONTEND / path).is_file():
            route.fulfill(path=FRONTEND / path)
        else:
            route.abort()

    page = chrome.new_page()
    page.says = says
    page.route("**/*", answer)
    page.goto("http://panel.test/index.html")
    yield page
    page.close()


def phone(**what) -> ForwarderDevice:
    return ForwarderDevice(**{"id": 1, "device_id": "0123456789abcdef", "secret": "s" * 64, "is_active": True, "label": "گوشی دفتر",
                              "sim_phone": "09120000001", "codes_forwarded": 0, **what})


@pytest.mark.parametrize("battery, says", [(80, "آفلاین"), (None, "آخرین پیام ۳۰ دقیقه پیش")])
def test_a_phone_without_a_heartbeat_shows_when_it_was_last_heard(panel, battery, says):
    """Nobody knows whether it is on. That it was heard half an hour ago is known."""
    seen = datetime.now(timezone.utc) - timedelta(minutes=30)
    device = phone(battery=battery, last_seen_at=seen, last_code_at=seen, codes_forwarded=3)
    panel.says["api/forwarder/devices"] = {"devices": [{**device.to_dict(), "health": forwarder.health(device)}]}
    panel.evaluate("loadForwarders()")
    assert panel.evaluate("document.querySelector('#forwarder-table .badge').textContent") == says
