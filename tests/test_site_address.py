"""
نشانی سایت — every link in a message opens the office's own site.

DOMAIN says where that is. Some links followed it. The others had sorinflow.com
written into them, so on any other domain the «پنل» button in an e-mail opened
somebody else's site.
"""
import asyncio
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config import get_settings  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
HERE = "panel.example.com"


@pytest.fixture
def own_domain(monkeypatch):
    monkeypatch.setattr(get_settings(), "domain", HERE)


@pytest.mark.parametrize("name", ["login_code", "welcome", "ticket_decision",
                                  "request_received", "notification", "test"])
def test_every_email_leads_to_it(name, own_domain):
    from app.api.routes.email import _SAMPLES
    _, html, text = _SAMPLES[name]()
    assert f'href="https://{HERE}/dashboard/"' in html
    assert "sorinflow.com" not in html + text


def test_a_message_id_is_made_in_its_name(own_domain, monkeypatch):
    from app.services import email_service

    class Server:
        __enter__ = lambda self: self
        __exit__ = lambda self, *_: None
        sendmail = lambda self, *_: None

    monkeypatch.setattr(email_service, "_connect", lambda _cfg: Server())
    mid = email_service._sync_send({"user": "office@example.com", "from_name": "دفتر"},
                                   "sara@example.com", "سلام", "<p>سلام</p>")
    assert mid.endswith(f"@{HERE}>")


def test_the_forwarder_app_comes_from_the_server_that_shows_the_button(own_domain, monkeypatch, tmp_path):
    """A path, so it also works where the panel is opened by address and port."""
    from app.api.routes import forwarder
    from app.models.forwarder import ForwarderDevice

    async def mine(*_):
        return ForwarderDevice(device_id="0123456789abcdef", secret="s" * 32, sim_phone="09120000000")

    (tmp_path / "sorinflow-forwarder.apk").write_bytes(b"PK")
    monkeypatch.setattr(get_settings(), "downloads_path", str(tmp_path))
    monkeypatch.setattr(forwarder, "_mine", mine)
    guide = asyncio.run(forwarder.device_config(1, db=None, user=SimpleNamespace(divar_phone="")))
    assert guide["android_apk_url"] == "/downloads/sorinflow-forwarder.apk"
    assert guide["endpoints"]["inbound"] == f"https://{HERE}/api/scraper/otp-inbound"


def test_no_other_link_is_written_down():
    """One place knows the address, app/config.py. The rest ask it."""
    assert [f"{p.relative_to(ROOT)}:{n}" for p in sorted((ROOT / "app").rglob("*.py"))
            for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
            if "sorinflow.com" in line.partition("#")[0]
            and p.name != "config.py" and "ایمیل info@" not in line] == []
