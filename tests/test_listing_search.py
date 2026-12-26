"""
The box over the list of homes, and the files made from that list.

The code and the phone number of a home stand in the list itself, and the box
found neither. The files had filters of their own: the Excel one looked for
«پونک» in the title and the text but not in the district, and the JSON one
didn't look at the box at all. Whatever is asked here is asked of all of them.
"""
import csv
import io
import os
import re
import shutil
import subprocess
from pathlib import Path

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./_test_listings.db")
os.environ.setdefault("SECRET_KEY", "0123456789abcdef0123456789abcdef")
os.environ.setdefault("LOGS_PATH", "/tmp")
os.environ.setdefault("IMAGES_PATH", "/tmp")

import openpyxl                                             # noqa: E402
import pytest                                               # noqa: E402
from fastapi.testclient import TestClient                   # noqa: E402
from sqlalchemy import create_engine                        # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine  # noqa: E402
from sqlalchemy.orm import Session                          # noqa: E402
from sqlalchemy.pool import NullPool                        # noqa: E402

from app.auth.dependencies import get_current_user          # noqa: E402
from app.database import Base, get_db                       # noqa: E402
from app.main import app                                    # noqa: E402
from app.models.crm_models import Binder, Cabinet, Contact, Customer  # noqa: E402
from app.models.lead import Lead                            # noqa: E402
from app.models.property import Property                    # noqa: E402
from app.models.user import User                            # noqa: E402
from app.schemas import PropertyFilter                      # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
INDEX = (ROOT / "frontend/index.html").read_text(encoding="utf-8")

SOLD = dict(title="آپارتمان ۱۲۰ متری", description="نورگیر و بازسازی‌شده", district="پونک", city_name="تهران", category_name="فروش آپارتمان",
            listing_type="buy", total_price=9000, area=120, rooms=2, phone_number="09120001143", owner_phone="09121112233")
HOMES = {
    1001: SOLD,
    # entered by hand, so its number is written the way somebody typed it
    1002: dict(title="ویلا باغ", neighborhood="پونک جنوبی", city_name="کرج", category_name="اجاره ویلا",
               listing_type="rent", deposit=500, rent_price=20, area=300, rooms=4, phone_number="۰۹۳۵۱۲۰۴۴۵۵"),
    1003: dict(title="واحد دوخوابه", district="نیاوران", city_name="تهران", category_name="اجاره آپارتمان",
               listing_type="rent", deposit=900, rent_price=5, area=80, rooms=2),
    1004: SOLD | dict(is_active=False),
}


@pytest.fixture(scope="module")
def panel(tmp_path_factory):
    """The application with these homes behind it, for somebody who may see them."""
    path = tmp_path_factory.mktemp("listings") / "homes.db"
    engine = create_engine(f"sqlite:///{path}")
    Base.metadata.create_all(engine, tables=[model.__table__ for model in (Property, Lead, Customer, Contact, Cabinet, Binder)])
    with Session(engine) as session:
        homes = {code: Property(serial_no=code, tag_number=f"T-{code}", divar_id=f"d{code}", url="", **home) for code, home in HOMES.items()}
        session.add_all(homes.values())
        session.flush()
        for code in (1001, 1002):
            number = HOMES[code]["phone_number"]
            session.add_all([Lead(property_id=homes[code].id, property_title="", phone_number=number),
                             Customer(full_name="مشتری", mobile1=number), Customer(full_name="مشتری", mobile2=number),
                             Contact(name="مخاطب", phone=number), Contact(name="مخاطب", phone2=number)])
        session.commit()
    engine.dispose()

    async def homes():
        async with AsyncSession(create_async_engine(f"sqlite+aiosqlite:///{path}", poolclass=NullPool)) as session:
            yield session

    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(app.dependency_overrides, get_db, homes)
        patch.setitem(app.dependency_overrides, get_current_user, lambda: User(id=1, role="super_admin", is_active=True))
        yield TestClient(app)


def on_the_screen(panel, asked):
    return {home["serial_no"] for home in panel.get("/api/properties", params=asked).raise_for_status().json()["items"]}


def in_excel(panel, asked):
    sheet = openpyxl.load_workbook(io.BytesIO(panel.get("/api/properties/export/excel", params=asked).raise_for_status().content)).active
    return {row[0] for row in sheet.iter_rows(min_row=2, values_only=True)}


def in_json(panel, asked):
    return {home["serial_no"] for home in panel.post("/api/properties/export", json=asked).raise_for_status().json()["data"]}


def in_csv(panel, asked):
    text = panel.post("/api/properties/export?format=csv", json=asked).raise_for_status().json()["data"]
    return {int(row["شناسه"].removeprefix("T-")) for row in csv.DictReader(io.StringIO(text))}


LISTS = {"screen": on_the_screen, "Excel": in_excel, "JSON": in_json, "CSV": in_csv}


# ── the box ──────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("typed, found", [
    ("باغ", {1002}), ("نورگیر", {1001}), ("نیاوران", {1003}), ("پونک", {1001, 1002}), (" پونک ", {1001, 1002}), ("فانوس", set()),
    ("1001", {1001}), ("۱۰۰۲", {1002}), (" 1003 ", {1003}), ("1004", set()), ("9999", set()),
])
def test_it_takes_a_word_or_the_code_of_a_home(panel, typed, found):
    assert on_the_screen(panel, {"search": typed}) == found


@pytest.mark.parametrize("typed", [
    "09120001143", "۰۹۱۲۰۰۰۱۱۴۳", "٠٩١٢٠٠٠١١٤٣", "0912 000 1143", "(0912) 000-1143", "9120001143", "1143", "۱۱۴۳",
    "+989120001143", "+98 912 000 1143", "00989120001143", "989120001143", "+98 0912 000 1143",
    "\u202a+98 912 000 1143\u202c",     # copied out of a chat, with the marks that keep it left to right
])
def test_it_takes_a_phone_number_however_it_is_written(panel, typed):
    assert on_the_screen(panel, {"search": typed}) == {1001}


@pytest.mark.parametrize("typed", ["09351204455", "۰۹۳۵۱۲۰۴۴۵۵", "+98 935 120 4455", "4455"])
def test_a_number_somebody_entered_in_persian_digits_is_found_too(panel, typed):
    assert on_the_screen(panel, {"search": typed}) == {1002}


@pytest.mark.parametrize("typed, found", [
    ("۱۲۰", {1001}),                    # the 120 metres of one home, not the 120 inside the other one's number
    ("پلاک ۱۱۴۳", set()), ("09120001144", set()), ("²²²²", set()), ("9" * 5000, set()),
])
def test_what_is_no_phone_number_finds_none(panel, typed, found):
    assert on_the_screen(panel, {"search": typed}) == found


@pytest.mark.parametrize("path, columns", [
    ("/api/crm/leads", ["phone_number"]), ("/api/filing/files", ["phone_number"]),
    ("/api/crm/customers", ["mobile1", "mobile2"]), ("/api/crm/contacts", ["phone", "phone2"]),
])
@pytest.mark.parametrize("stored", ["09120001143", "۰۹۳۵۱۲۰۴۴۵۵"])
def test_the_other_lists_take_a_number_the_same_way(panel, path, columns, stored):
    latin = stored.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))
    for typed in (latin, latin.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")), f"{latin[:4]} {latin[4:7]} {latin[7:]}", f"+98{latin[1:]}"):
        rows = panel.get(path, params={"search": typed}).raise_for_status().json()["items"]
        assert sorted(column for row in rows for column in columns if row[column] == stored) == columns, typed
        assert len(rows) == len(columns), typed


# ── the files ────────────────────────────────────────────────────────────────

QUESTIONS = [
    (dict(search="پونک"), {1001, 1002}), (dict(search="1002"), {1002}), (dict(search="0912 000 1143"), {1001}), (dict(search="فانوس"), set()),
    (dict(city="تهران"), {1001, 1003}), (dict(category="آپارتمان"), {1001, 1003}), (dict(listing_type="rent"), {1002, 1003}),
    (dict(min_price=100), {1001}), (dict(max_price=100), {1002, 1003}),
    (dict(min_deposit=600), {1003}), (dict(max_deposit=600), {1002}), (dict(min_rent_price=10), {1002}), (dict(max_rent_price=10), {1003}),
    (dict(min_area=200), {1002}), (dict(max_area=100), {1003}), (dict(min_rooms=3), {1002}), (dict(max_rooms=3), {1001, 1003}),
    (dict(has_phone=True), {1001, 1002}), (dict(has_phone=False), {1003}), (dict(owner_phone="09121112233"), {1001}),
    (dict(city="تهران", listing_type="rent", search="دوخوابه"), {1003}), ({}, {1001, 1002, 1003}),
]


@pytest.mark.parametrize("asked, found", QUESTIONS, ids=[" ".join(asked) or "nothing" for asked, _ in QUESTIONS])
def test_a_file_holds_what_the_screen_shows(panel, asked, found):
    assert {name: look(panel, asked) for name, look in LISTS.items()} == dict.fromkeys(LISTS, found)


def test_every_filter_there_is_was_asked_about():
    assert {name for asked, _ in QUESTIONS for name in asked} == set(PropertyFilter.model_fields)


# ── the panel ────────────────────────────────────────────────────────────────

def test_the_controls_ask_the_three_of_them_the_same():
    node = shutil.which("node")
    assert node, "node is not on PATH, and the panel is JavaScript. CI's runner has it; this must not be skipped."
    done = subprocess.run([node, "tests/js/listing_search.mjs"], cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert done.returncode == 0, done.stderr
    assert "7 checks passed" in done.stdout, done.stdout


def test_enter_and_the_button_start_a_new_search():
    box = re.search(r'<input[^>]*id="search-properties"[^>]*>', INDEX).group()
    assert "onkeydown=\"if(event.key==='Enter')searchProperties()\"" in box
    assert 'onclick="searchProperties()"' in INDEX and 'onclick="loadProperties()"' not in INDEX
