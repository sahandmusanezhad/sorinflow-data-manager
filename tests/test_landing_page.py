"""
The ways the first page offers.

Its biggest button invites customers to sign up. Where sign-up is closed, which
is how the application comes, that button led them to the sign-in form of the
staff: it was marked `hidden`, and the style of a button showed it all the same.
Where sign-up is open the page learned of it only after it had been drawn, and
on a slow line the buttons changed in front of the visitor.
"""
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./_test_landing.db")
os.environ.setdefault("SECRET_KEY", "0123456789abcdef0123456789abcdef")
os.environ.setdefault("LOGS_PATH", "/tmp")
os.environ.setdefault("IMAGES_PATH", "/tmp")

import app.main as m  # noqa: E402

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
BUTTONS = {
    "closed": [["شروع کنید ←", "/dashboard/"], ["محصول", "#product"]],
    "open": [["ثبت‌نام / ورود مشتریان ←", "/portal"], ["ورود پنل مدیریت", "/dashboard/"], ["محصول", "#product"]],
}
FROM_THE_START = """
    window.buttons = () => [...document.querySelectorAll('.hero-ctas a')].filter(a => a.checkVisibility()).map(a => [a.textContent, a.getAttribute('href')]);
    document.addEventListener('DOMContentLoaded', () => window.atFirst = buttons());
"""


@pytest.fixture
def opened(chrome, monkeypatch):
    """The page as the application serves it, in a browser."""
    from fastapi.testclient import TestClient
    pages = []

    def open_page(sign_up: str):
        monkeypatch.setattr(m.settings, "public_auth_enabled", sign_up == "open")
        html = TestClient(m.app).get("/").text      # no lifespan: startup wants Postgres

        def answer(route):
            path = urlsplit(route.request.url).path
            file = FRONTEND / path.removeprefix("/dashboard").strip("/")
            if path == "/":
                route.fulfill(content_type="text/html", body=html)
            elif path == "/api/public/auth/status":
                route.fulfill(json={"enabled": sign_up == "open"})
            elif file.is_file():
                route.fulfill(path=file)
            else:
                route.abort()

        page = chrome.new_page(viewport={"width": 1440, "height": 850})
        pages.append(page)
        page.add_init_script(FROM_THE_START)
        page.route("**/*", answer)
        page.goto("http://site.test/", wait_until="networkidle")
        return page
    yield open_page
    for page in pages:
        page.close()


@pytest.mark.parametrize("sign_up", BUTTONS)
def test_customers_are_invited_only_where_they_may_sign_up(opened, sign_up):
    page = opened(sign_up)
    assert page.evaluate("buttons()") == BUTTONS[sign_up]
    ways = page.locator("a[href='/portal']")
    assert [way.is_visible() for way in ways.all()] == [sign_up == "open"] * 3, "in the menu, among the buttons and at the foot"


@pytest.mark.parametrize("sign_up", BUTTONS)
def test_the_buttons_do_not_change_in_front_of_the_visitor(opened, sign_up):
    page = opened(sign_up)
    assert page.evaluate("atFirst") == page.evaluate("buttons()")
