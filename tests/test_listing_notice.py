"""
خبر آگهی — the message about one listing, by Telegram and by e-mail.

The panel has a screen for the bot and one for the mail server. The notice read
neither of them: with both set up there, the «اطلاع‌رسانی» button answered that
no channel was configured.
"""
import asyncio
import os
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.api.routes import crm  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.crm import pipeline  # noqa: E402
from app.services import backup_service, email_service, secret_box  # noqa: E402


class Db:
    """Answers each query with the next row it was given."""

    def __init__(self, *rows):
        self.rows = list(rows)

    async def execute(self, _query):
        row = self.rows.pop(0)
        return SimpleNamespace(scalar_one_or_none=lambda: row)

    async def commit(self):
        pass


@pytest.fixture
def office(monkeypatch):
    """A lead on a listing, a panel nobody has filled in, and an outbox."""
    saved, telegram, mail = {}, [], []

    async def get_many(_db, keys):
        return {k: saved[k] for k in keys if k in saved}

    async def tg_request(token, method, route=None, *, json=None, **_):
        telegram.append({"token": token, "route": route, **json})
        return SimpleNamespace(status_code=200, text=""), "direct"

    def sync_send(cfg, to, subject, html, text=""):
        mail.append({"cfg": cfg, "to": to, "subject": subject, "html": html})
        return "<id@example.com>"

    monkeypatch.setattr(secret_box, "get_many", get_many)
    monkeypatch.setattr(backup_service, "tg_request", tg_request)
    monkeypatch.setattr(email_service, "_sync_send", sync_send)
    prop = SimpleNamespace(id=7, title="آپارتمان <نوساز> & دلباز", listing_type="sale", rent_price=None,
                           total_price=9_000_000_000, price=None, city_name="تهران", category_name="آپارتمان",
                           area=90, rooms=2, phone_number=None, url="https://divar.ir/v/x", tag_number="1")
    lead = SimpleNamespace(id=3, property_id=7, notified=False, notified_at=None, notification_channel=None)

    def bot(token="123:abc", chats="100200300, 400500600"):
        saved.update({backup_service.KEY_TOKEN: secret_box.encrypt(token), backup_service.KEY_CHAT: chats})

    return SimpleNamespace(saved=saved, telegram=telegram, mail=mail, prop=prop, lead=lead, bot=bot,
                           press=lambda: asyncio.run(crm.notify_lead(3, db=Db(lead, prop))))


class TestTheButton:

    def test_it_uses_the_bot_of_the_panel(self, office):
        office.bot()
        office.saved.update({backup_service.KEY_PROXY_MODE: "relay",
                             backup_service.KEY_RELAY: "https://tg.example.com"})
        assert office.press() == {"success": True, "channel": "telegram"}
        assert [m["chat_id"] for m in office.telegram] == ["100200300", "400500600"]
        assert {m["token"] for m in office.telegram} == {"123:abc"}
        assert office.telegram[0]["route"]["api_base"] == "https://tg.example.com", "the panel's way out as well"

    def test_it_uses_the_mail_server_of_the_panel(self, office, monkeypatch):
        monkeypatch.setattr(get_settings(), "notification_email", "boss@example.com")
        office.saved.update({email_service.KEY_HOST: "smtp.example.com", email_service.KEY_USER: "office@example.com",
                             email_service.KEY_PASSWORD: secret_box.encrypt("trial-only"),
                             email_service.KEY_SECURITY: "ssl"})
        assert office.press() == {"success": True, "channel": "email"}
        [sent] = office.mail
        assert sent["to"] == "boss@example.com" and sent["cfg"]["host"] == "smtp.example.com"
        assert sent["cfg"]["security"] == "ssl"

    def test_nothing_set_up_is_said(self, office):
        assert office.press() == {"success": False, "channel": "none"}

    def test_a_title_is_text_and_nothing_else(self, office, monkeypatch):
        """Anybody can write «<» or «&» into a title. Telegram refused the whole
        message, because it was announced as HTML, and the e-mail took it over."""
        monkeypatch.setattr(get_settings(), "notification_email", "boss@example.com")
        monkeypatch.setattr(get_settings(), "smtp_host", "smtp.example.com")
        monkeypatch.setattr(get_settings(), "smtp_user", "office@example.com")
        monkeypatch.setattr(get_settings(), "smtp_password", "trial-only")
        office.bot()
        assert office.press()["channel"] == "telegram,email"
        assert "آپارتمان <نوساز> & دلباز" in office.telegram[0]["text"] and "parse_mode" not in office.telegram[0]
        assert "آپارتمان &lt;نوساز&gt; &amp; دلباز" in office.mail[0]["html"] and "<نوساز>" not in office.mail[0]["html"]


class TestEveryNewListing:

    @pytest.fixture
    def scraped(self, office, monkeypatch):
        async def create(_db, _prop):
            return office.lead
        monkeypatch.setattr(pipeline, "create_lead_from_property", create)
        return lambda: asyncio.run(pipeline.process_new_property(Db(), office.prop))

    def test_a_chat_from_the_environment_hears_of_it(self, office, scraped, monkeypatch):
        monkeypatch.setattr(get_settings(), "telegram_bot_token", "9:env")
        monkeypatch.setattr(get_settings(), "telegram_chat_id", "@office")
        scraped()
        assert [m["chat_id"] for m in office.telegram] == ["@office"]
        assert office.lead.notified and office.lead.notification_channel == "telegram"

    def test_the_backup_chat_is_not_flooded(self, office, scraped):
        """Whoever entered a chat on the backup screen asked for one file a
        night, not for a message with every listing of a scrape."""
        office.bot()
        scraped()
        assert office.telegram == [] and office.lead.notified is False
