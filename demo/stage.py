"""The surroundings the application gets while the demo is being made.

What is recorded here ends up on a public page, so nothing of the machine's own
settings may find its way in: the application is told everything it could show,
and its .env file is left unread.
"""
import os
import re
import secrets
import time
from datetime import timedelta, timezone
from pathlib import Path

TEHRAN = timezone(timedelta(hours=3, minutes=30))

# What the panel could show of these is invented; the rest switches off work
# that would reach for the network.
SURROUNDINGS = {
    "TZ": "Asia/Tehran",
    "ENVIRONMENT": "development",
    "DEBUG": "false",
    "DOMAIN": "panel.example.com",
    "SERVER_IP": "203.0.113.10",
    "SUPER_ADMIN_USERNAME": "owner",
    "ROOT_PASSWORD": "",
    "API_KEY": "",
    "METRICS_TOKEN": "",
    "PUBLIC_AUTH_ENABLED": "true",
    "LLM_API_KEY": "sample-not-a-real-key",
    "LLM_BASE_URL": "http://127.0.0.1:9/api/000000000000000000000000/v1",
    "LIARA_API_TOKEN": "",
    "KAVENEGAR_API_KEY": "",
    "KAVENEGAR_PUSH_APP_ID": "",
    "MELIPAYAMAK_API_KEY": "",
    "SMTP_HOST": "",
    "SMTP_USER": "",
    "SMTP_PASSWORD": "",
    "TELEGRAM_BOT_TOKEN": "",
    "TELEGRAM_CHAT_ID": "",
    "TELEGRAM_PROXY": "",
    "TELEGRAM_API_BASE": "",
    "PROXY_ENABLED": "false",
    "PROXY_LIST": "",
    "GCP_ENABLED": "false",
}


def check_database(url: str) -> None:
    """Stop unless this database is the demo's own, by name."""
    name = re.split(r"[?/]", url.rsplit("@", 1)[-1].partition("/")[2])[0]
    if not name.endswith("_demo"):
        raise SystemExit(
            f"DATABASE_URL points at «{name or 'no database'}». The demo fills a database with an "
            "invented agency, so it only works in one whose name ends in _demo.")


def prepare(work: Path) -> None:
    """Set the stage. Has to run before anything imports `app`, in every process."""
    check_database(os.environ.get("DATABASE_URL", ""))
    os.environ.update(SURROUNDINGS)
    # The same two in the processes that record as in the one that filled the
    # database, and different on every run: nobody needs to know them.
    os.environ.setdefault("SECRET_KEY", secrets.token_hex(32))
    os.environ.setdefault("SUPER_ADMIN_PASSWORD", secrets.token_urlsafe(24))
    for name in ("images", "logs", "cookies", "downloads"):
        (work / name).mkdir(parents=True, exist_ok=True)
        os.environ[f"{name.upper()}_PATH"] = str((work / name).resolve())
    os.environ["SORINFLOW_DATA_DIR"] = str((work / "data").resolve())
    time.tzset()

    from app.config import Settings
    Settings.model_config["env_file"] = None
