"""
The invented agency behind the live demo (demo/office.py).

Filling it needs a database of its own, so the whole move is exercised by the
Pages workflow. What is checked here is what must hold before a single row is
written: that it can never be pointed at a database somebody works in.
"""
import re
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest
from PIL import Image

from app.config import CATEGORIES, CITIES
from demo import office, stage

ROOT = Path(__file__).resolve().parent.parent
PG = "postgresql+asyncpg://sorinflow:secret@db:5432/"


@pytest.mark.parametrize("name", ["sorinflow", "sorinflow_test", "demo", "sorinflow_demo_old", ""])
def test_a_database_that_is_not_the_demos_is_refused(name):
    with pytest.raises(SystemExit) as stop:
        stage.check_database(PG + name)
    assert "_demo" in str(stop.value)
    assert "secret" not in str(stop.value), "the password must not reach the terminal"


@pytest.mark.parametrize("name", ["sorinflow_demo", "sorinflow_demo?ssl=disable"])
def test_a_database_named_for_the_demo_is_accepted(name):
    stage.check_database(PG + name)


async def test_an_office_that_already_has_listings_is_left_alone():
    class Database:
        async def scalar(self, _):
            return 3

        def __getattr__(self, name):
            raise AssertionError(f"it reached for {name}() after finding listings")

    with pytest.raises(SystemExit) as stop:
        await office.Office(Database()).move_in()
    assert "--fresh" in str(stop.value)


def test_every_phone_number_in_the_office_is_an_invented_one():
    """0912000…, so a row from the demo can be recognised wherever it turns up."""
    source = (ROOT / "demo" / "office.py").read_text(encoding="utf-8")
    numbers = re.findall(r"09\d{9}", source)
    assert numbers and all(n.startswith("0912000") for n in numbers)
    dice = office.Office(None)
    assert re.fullmatch(r"0912000\d{4}", dice.phone())


@pytest.mark.parametrize("hour, minute", [(0, 10), (9, 0), (23, 55)])
def test_the_hour_it_is_filled_at_changes_nothing_but_the_times_of_today(hour, minute):
    """The workflow may run at any hour. A listing more or a lead less than the
    day before would only confuse whoever compares two builds."""
    def filled_at(*clock):
        agency = office.Office(None, datetime(2026, 12, 25, *clock, tzinfo=stage.TEHRAN))
        times = agency.arrival_times(120)
        return agency, times, agency.dice.random()

    agency, times, next_throw = filled_at(hour, minute)
    _, _, at_five = filled_at(17, 0)
    assert next_throw == at_five
    assert len(set(times)) == 120 and times == sorted(times) and times[-1] < agency.now


# ── the homes and their photos ───────────────────────────────────────────────

PHOTOS = ROOT / "demo" / "images"


@pytest.fixture
async def listings():
    class Database:
        def add_all(self, rows):
            pass

        async def flush(self):
            pass

    agency = office.Office(Database(), datetime(2026, 12, 25, 17, tzinfo=stage.TEHRAN))
    agency.cities = {slug: SimpleNamespace(id=n, name=CITIES[slug]["name"]) for n, slug in enumerate(office.CITIES)}
    agency.categories = {slug: SimpleNamespace(id=n, name=slug) for n, slug in enumerate(CATEGORIES)}
    await agency.collect_listings()
    return agency.listings


def test_every_home_has_its_four_photos_and_no_photo_is_left_over():
    wanted = {f"{home}-{shot}.webp" for home in office.FLATS + office.HOUSES for shot in office.SHOTS}
    assert {file.name for file in PHOTOS.glob("*.webp")} == wanted
    for name in wanted:
        with Image.open(PHOTOS / name) as photo:
            assert photo.size == (1200, 800), name
        assert (PHOTOS / name).stat().st_size < 200_000, f"{name} is too heavy for a page full of them"


def test_every_photo_says_where_it_comes_from():
    credits = (PHOTOS / "README.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| `([\w-]+\.webp)` \| \[.*?\]\((https://images\.unsplash\.com/photo-[\w-]+)\)", credits, re.M)
    assert {name for name, _ in rows} == {file.name for file in PHOTOS.glob("*.webp")}
    assert len({address for _, address in rows}) == len(rows), "the same photo is used twice"


async def test_a_house_shows_a_house_and_a_flat_shows_a_flat(listings):
    houses = [p for p in listings if p.property_type == "ویلایی"]
    assert 20 < len(houses) < 60 and listings[-1] not in houses
    for p in listings:
        homes = {re.fullmatch(r"/images/demo/(\w+)-\w+\.webp", picture)[1] for picture in p.images}
        assert homes <= set(office.HOUSES if p in houses else office.FLATS) and len(homes) == 1, p.title
        assert p.thumbnail_url == p.images[0] and 3 <= len(p.images) <= 4


async def test_a_house_is_described_as_one(listings):
    for p in (p for p in listings if p.property_type == "ویلایی"):
        assert p.city_name != "تهران" and p.category_name == ("rent-villa" if p.listing_type == "rent" else "buy-villa")
        assert "ویلا" in p.title and "آپارتمان" not in p.title + p.description and office.fa(p.area) in p.title
        assert p.floor is None and p.ai_facts["floor"] is None and p.ai_facts["kind"] == "house"
        assert p.area >= 200 and p.land_area > p.area / 2 and p.rooms >= 3
        if p.listing_type == "buy":
            assert p.total_price == p.price == pytest.approx(p.price_per_meter * p.area, rel=.01)
        else:
            assert p.total_price is None and p.deposit > 0 and p.rent_price > 0


async def test_neighbours_in_a_list_do_not_look_alike(listings):
    """A page of the panel holds twenty of them."""
    covers = [p.thumbnail_url for p in listings]
    for start in range(0, len(covers) - 20, 5):
        assert len(set(covers[start:start + 20])) >= 16
    leading = [cover.split("-")[1] for cover in covers]
    assert leading.count("living.webp") > leading.count("facade.webp") > leading.count("bedroom.webp") > 0
