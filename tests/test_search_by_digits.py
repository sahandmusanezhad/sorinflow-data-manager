"""
A phone number in the search box.

The boxes over the homes, the leads and the files take a word, a phone number
or a کد ملک. Digits were compared with the listing code whatever they
were, and eleven of them don't fit that column: PostgreSQL refused the whole
query, so the commonest search of all, a mobile number, ended in a 500. SQLite
doesn't mind, which is why the query itself is read here.
"""
import os

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./_test_digits.db")
os.environ.setdefault("SECRET_KEY", "0123456789abcdef0123456789abcdef")
os.environ.setdefault("LOGS_PATH", "/tmp")
os.environ.setdefault("IMAGES_PATH", "/tmp")

import pytest                                               # noqa: E402
from fastapi.testclient import TestClient                   # noqa: E402

from app.auth.dependencies import get_current_user          # noqa: E402
from app.database import get_db                             # noqa: E402
from app.main import app                                    # noqa: E402
from app.models.property import typed_serial                # noqa: E402
from app.models.user import User                            # noqa: E402


class _Asked(Exception):
    pass


@pytest.fixture
def compared_with(monkeypatch):
    """path, what was typed → the numbers the first query compares something with."""
    class Listening:
        async def execute(self, statement, *_):
            raise _Asked(statement)

    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: Listening())
    monkeypatch.setitem(app.dependency_overrides, get_current_user, lambda: User(id=1, role="super_admin", is_active=True))

    def ask(path, typed):
        with pytest.raises(_Asked) as asked:
            TestClient(app).get(path, params={"search": typed})
        values = asked.value.args[0].compile().params.values()
        return [v for v in values if isinstance(v, int) and not isinstance(v, bool)]
    return ask


@pytest.mark.parametrize("path", ["/api/properties", "/api/crm/leads", "/api/filing/files"])
class TestTheThreeLists:

    @pytest.mark.parametrize("typed", ["09120001143", "00989120001143", "2147483648", "9" * 5000, "²"])
    def test_digits_that_cannot_be_a_code_are_only_looked_for_as_text(self, compared_with, path, typed):
        assert compared_with(path, typed) == []

    @pytest.mark.parametrize("typed", ["1345", " ۱۳۴۵ "])
    def test_a_code_still_finds_its_listing(self, compared_with, path, typed):
        assert compared_with(path, typed) == [1345]


@pytest.mark.parametrize("typed, code", [
    ("1345", 1345), (1345, 1345), ("۱۳۴۵", 1345), ("2147483647", 2147483647),
    ("2147483648", None), ("09120001143", None), ("²", None), ("13.5", None), ("-5", None), ("پونک", None), ("", None), (None, None),
])
def test_what_counts_as_a_code(typed, code):
    assert typed_serial(typed) == code


async def test_an_appointment_with_a_phone_number_for_a_code_is_told_so():
    """The same column, from the «کد ملک» box of the appointment form."""
    from fastapi import HTTPException

    from app.api.routes.crm import _resolve_property_serial
    with pytest.raises(HTTPException) as said:
        await _resolve_property_serial(None, {"property_serial": 9120001143})
    assert said.value.status_code == 400
