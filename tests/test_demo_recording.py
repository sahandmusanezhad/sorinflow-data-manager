"""
The recording behind the live demo (demo/outside.py, demo/questions.py and
demo/record.py). A demo that is a day off for a visitor in Berlin, or that shows
a panel with a field missing, looks like a broken program, so both are pinned.
"""
import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from demo import outside, questions, record
from demo.stage import TEHRAN

ROOT = Path(__file__).resolve().parent.parent
NOW = datetime(2026, 12, 25, 17, 0, tzinfo=TEHRAN)


# ── what is written down ─────────────────────────────────────────────────────

@pytest.mark.parametrize("sent, kept", [
    ("2026-12-25T16:49:30.971204+00:00", "2026-12-25T20:19:30"),
    ("2026-12-25T21:15:00Z", "2026-12-26T00:45:00"),
    ("2026-12-25T20:19:30+03:30", "2026-12-25T20:19:30"),
])
def test_a_moment_is_kept_as_the_clock_on_the_office_wall(sent, kept):
    """The panel shows times in the visitor's own zone. Without a zone in the
    text, a visitor in Berlin reads the same 20:19 as one in Tehran."""
    assert record.plain({"at": [sent]}) == {"at": [kept]}


@pytest.mark.parametrize("value", [
    "2026-12-25", "2026-12-25T20:19:30", "۱۴۰۵/۱۰/۰۴", "2026-12-25 20:19:30 | INFO | [run] finished",
    "بازدید 2026-12-25T16:49:30Z", 12, 1.5, None, True,
])
def test_everything_that_is_not_a_moment_is_kept_as_it_was_sent(value):
    assert record.plain(value) == value


def test_a_day_in_a_chart_does_not_slip_to_the_day_before():
    """new Date("2026-12-25") is midnight in Greenwich, which is still the 24th
    in New York; noon without a zone is the 25th everywhere."""
    sent = {"daily_scraping": [{"date": "2026-12-25", "count": 4}]}
    assert record.at_noon(sent) == {"daily_scraping": [{"date": "2026-12-25T12:00:00", "count": 4}]}


# ── what the application sees around it ──────────────────────────────────────

@pytest.fixture
def plugged_in(tmp_path, monkeypatch):
    """demo.outside.plug_in replaces things for good; put them back afterwards."""
    import shutil

    import httpx

    from app import metrics
    from app.api.routes import monitoring
    from app.config import get_settings
    from app.services import backup_service, llm, sms_service
    for owner, *names in (
            (httpx.AsyncHTTPTransport, "handle_async_request"), (sms_service, "_call"), (llm, "chat", "embed"),
            (backup_service, "BACKUP_DIR"), (get_settings(), "logs_path"), (metrics, "snapshot"), (shutil, "disk_usage"),
            (monitoring, "_system_info", "_read_resources", "_check_reachability", "_STARTED")):
        for name in names:
            monkeypatch.setattr(owner, name, getattr(owner, name))
    return lambda: outside.plug_in(tmp_path)


def test_the_invented_server_has_every_figure_of_a_real_one(plugged_in):
    """…and none that the program does not know. A real machine leaves some out,
    swap for one, so the names are looked for in the source as well."""
    import inspect

    from app import metrics
    from app.api.routes import monitoring
    read = {monitoring: ("_system_info", "_read_resources"), metrics: ("snapshot",)}
    real = {name: set(getattr(module, name)()) for module, names in read.items() for name in names}
    plugged_in()
    for module, names in read.items():
        for name in names:
            invented = set(getattr(module, name)())
            assert real[name] <= invented
            assert not [key for key in invented if f'"{key}"' not in inspect.getsource(module)]


async def test_nothing_reaches_the_network_and_an_attempt_is_noticed(plugged_in):
    import httpx
    attempts = plugged_in()
    async with httpx.AsyncClient() as client:
        with pytest.raises(httpx.ConnectError):
            await client.get("https://divar.ir/s/tehran")
    assert attempts == ["GET divar.ir"]


async def test_the_explainer_has_a_sentence_for_every_listing_it_is_asked_about(plugged_in, monkeypatch):
    """Asked through the application's own prompt, so a change of its wording shows here."""
    from app.services import llm, match_service
    plugged_in()
    monkeypatch.setattr(llm, "configured", lambda: True)
    rows = [{"id": n, "title": "فروش آپارتمان", "area": 90, "rooms": 2, "price": 9_000_000_000, "district": "پونک",
             "city": "تهران", "score": score} for n, score in ((3, 97), (8, 71), (21, 55), (40, 12))]
    reasons = await match_service._llm_rerank(rows, "آپارتمان دوخوابه در پونک")
    assert sorted(reasons) == [3, 8, 21, 40] and all(reasons.values())


def test_last_nights_backup_is_on_the_disk(tmp_path):
    outside.leave_files(tmp_path, NOW)
    newest = max((tmp_path / "data" / "backups").iterdir(), key=lambda f: f.stat().st_mtime)
    assert outside.offsite(NOW)["file"] == newest.name
    assert NOW - datetime.fromtimestamp(newest.stat().st_mtime, TEHRAN) < timedelta(days=1)


# ── what is asked ────────────────────────────────────────────────────────────

def test_every_question_is_asked_once():
    asked = [*questions.FIXED, *questions.OF_THE_VISITOR, *questions.LISTS.values(), *questions.ONE]
    assert len(asked) == len(set(asked))


def test_the_recorder_never_opens_a_door_that_changes_something():
    """Everything is asked with GET; an export would only be a file nobody downloads."""
    assert not [q for q in questions.FIXED if "export" in q or "/run" in q]


def test_no_secret_of_the_machine_can_be_recorded(tmp_path):
    """A developer's own keys must not end up on a public page. Asked in a
    process of its own, because the stage sets the time zone and the settings
    of the whole process."""
    (tmp_path / ".env").write_text("SMTP_PASSWORD=a-real-password\n")
    machine = {**os.environ, "PYTHONPATH": str(ROOT), "KAVENEGAR_API_KEY": "a-real-key", "TELEGRAM_BOT_TOKEN": "123:a-real-token",
               "DATABASE_URL": "postgresql+asyncpg://sf:pw@localhost/sorinflow_demo"}

    def settings_seen(*first):
        script = "; ".join((*first, "from app.config import Settings", "s = Settings()",
                            "print(repr([s.smtp_password, s.kavenegar_api_key, s.telegram_bot_token]))"))
        done = subprocess.run([sys.executable, "-c", script], cwd=tmp_path, env=machine, capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
        return done.stdout.splitlines()[-1]

    assert settings_seen() == "['a-real-password', 'a-real-key', '123:a-real-token']"
    assert settings_seen("from pathlib import Path", "from demo import stage", "stage.prepare(Path('work'))") == "['', '', '']"
