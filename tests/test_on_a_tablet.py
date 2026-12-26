"""
The panel on a tablet, laid out by a real browser.

A rule meant for phones reached up to 900px, and the layout phones really have
ends at 720: in between, on a tablet held upright, the six controls over the
homes stood in a narrow column beside an empty space. Held sideways, one button
was left over and got a row of its own.
"""
import os
import shutil
from pathlib import Path

import pytest
from playwright.sync_api import Error, sync_playwright

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
TABLETS = [744, 768, 800, 834, 900, 901, 912, 1024, 1112, 1180]   # held upright, then sideways; the menu stays open from 901

HOMES = [
    dict(id=1, serial_no=1345, title="فروش آپارتمان ۱۲۰ متری سه‌خوابه، سعادت‌آباد، نورگیر", city_name="تهران", area=120, rooms=3,
         listing_type="buy", total_price=27_800_000_000, phone_number="09120001200"),
    dict(id=2, serial_no=1344, title="رهن و اجارهٔ شیخ صدوق، ۱۴۲ متر سه‌خوابه، بازسازی", city_name="خمینی‌شهر", area=1420, rooms=3,
         listing_type="rent", deposit=1_350_000_000, rent_price=125_000_000, phone_number="09120001303"),
    dict(id=3, serial_no=1343, title="زمین", city_name="اصفهان", area=72, rooms=None, listing_type="buy", total_price=9_000_000_000,
         contact_channel="unavailable", agency_suspected=True),
]
SERVER = {"api/properties": HOMES}

SHOWN = """async () => {
    await loadProperties();
    initCityPicker('filter-city-picker', [{ name: 'تهران', province: 'تهران' }], { valueId: 'filter-city' });
    document.getElementById('login-page')?.remove();
    document.head.insertAdjacentHTML('beforeend', `<style>
        *, ::before, ::after { transition: none !important; animation: none !important }
        #main-app, .section-content, .tab-pane { display: block !important; opacity: 1 !important }
    </style>`);
}"""
PLACES = """() => {
    const head = document.querySelector('#section-properties .card-header'), look = getComputedStyle(head), whole = head.getBoundingClientRect();
    const place = e => { const r = e.getBoundingClientRect(); return { left: r.left, right: r.right, top: r.top, bottom: r.bottom, width: r.width }; };
    const one = selector => place(head.querySelector(selector));
    return {
        title: one(':scope > span'), word: one('#search-properties'), city: one('.city-picker__trigger'), category: one('#filter-category'),
        search: one('[onclick="searchProperties()"]'), excel: one('[onclick="exportPropertiesExcel()"]'), json: one('[onclick="exportProperties()"]'),
        rent: [...head.querySelectorAll('#rent-filters input')].map(place),
        room: { left: whole.left + parseFloat(look.paddingLeft), right: whole.right - parseFloat(look.paddingRight) },
        sideways: document.documentElement.scrollWidth - innerWidth,
    };
}"""


@pytest.fixture(scope="module")
def panel():
    """The real page with its own scripts. The server behind it knows three homes and nothing else."""
    def answer(route):
        asked = route.request.url.partition("//panel.test/")[2].partition("?")[0]
        if asked in SERVER:
            route.fulfill(json={"items": SERVER[asked], "page": 1, "pages": 1, "total": len(SERVER[asked])})
        elif (FRONTEND / asked).is_file():
            route.fulfill(path=FRONTEND / asked)
        else:
            route.abort()

    with sync_playwright() as playwright:
        chrome = os.environ.get("CHROME") or shutil.which("google-chrome")
        try:
            browser = playwright.chromium.launch(executable_path=chrome)
        except Error:
            pytest.skip("neither Chrome nor Playwright's Chromium is installed here")
        page = browser.new_page()
        page.route("**/*", answer)
        page.goto("http://panel.test/index.html")
        page.evaluate(SHOWN)
        yield page
        browser.close()


def at(page, width: int, look: str, *about):
    page.set_viewport_size({"width": width, "height": 900})
    return page.evaluate(look, *about)


def same_row(*controls) -> bool:
    return max(c["top"] for c in controls) - min(c["top"] for c in controls) < 1 and \
        max(c["bottom"] for c in controls) - min(c["bottom"] for c in controls) < 1


class TestTheControlsOverTheHomes:

    @pytest.mark.parametrize("width", TABLETS + [1280])
    def test_the_search_fills_one_row_and_the_files_stand_beside_the_title(self, panel, width):
        is_ = at(panel, width, PLACES)
        row = [is_["word"], is_["city"], is_["category"], is_["search"]]
        assert same_row(*row)
        assert abs(row[0]["right"] - is_["room"]["right"]) < 1 and abs(row[-1]["left"] - is_["room"]["left"]) < 1
        assert all(before["left"] > after["right"] for before, after in zip(row, row[1:])), "two controls overlap"
        assert row[0]["width"] >= 160, "the example in the box is cut off"

        for file in (is_["excel"], is_["json"]):
            assert file["bottom"] < row[0]["top"]
            assert file["top"] < (is_["title"]["top"] + is_["title"]["bottom"]) / 2 < file["bottom"]
            assert file["right"] < is_["title"]["left"]
        assert abs(is_["json"]["left"] - is_["room"]["left"]) < 1
        assert all(box["width"] == 0 for box in is_["rent"]), "nobody asked for a rental"
        assert is_["sideways"] <= 0

    @pytest.mark.parametrize("width", TABLETS + [1280])
    def test_the_four_boxes_of_a_rental_get_a_row_of_their_own(self, panel, width):
        panel.evaluate("document.getElementById('rent-filters').classList.remove('d-none')")
        try:
            is_ = at(panel, width, PLACES)
        finally:
            panel.evaluate("document.getElementById('rent-filters').classList.add('d-none')")
        assert same_row(*is_["rent"]) and is_["rent"][0]["top"] > is_["word"]["bottom"]
        assert abs(is_["rent"][0]["right"] - is_["room"]["right"]) < 1 and abs(is_["rent"][-1]["left"] - is_["room"]["left"]) < 1

    @pytest.mark.parametrize("width", [320, 390, 600, 720])
    def test_a_phone_keeps_its_two_columns_and_no_files(self, panel, width):
        is_ = at(panel, width, PLACES)
        assert is_["excel"]["width"] == is_["json"]["width"] == 0
        assert abs(is_["word"]["width"] - (is_["room"]["right"] - is_["room"]["left"])) < 1
        assert same_row(is_["city"], is_["category"]) and abs(is_["city"]["width"] - is_["category"]["width"]) < 1
        assert is_["sideways"] <= 0

    @pytest.mark.parametrize("width", [1366, 1440, 1920])
    def test_a_desk_keeps_all_six_in_one_row(self, panel, width):
        is_ = at(panel, width, PLACES)
        assert same_row(*(is_[name] for name in ("word", "city", "category", "search", "excel", "json")))
