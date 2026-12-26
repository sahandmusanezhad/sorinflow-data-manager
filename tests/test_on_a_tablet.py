"""
The panel on a tablet, laid out by a real browser.

A rule meant for phones reached up to 900px, and the layout phones really have
ends at 720: in between, on a tablet held upright, the six controls over the
homes stood in a narrow column beside an empty space. Held sideways, one button
was left over and got a row of its own.

In the lists the columns stood as far apart as on a desk, so what gave way was
the last one: the buttons of a row broke into two or three lines, or were past
the edge of the card.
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
LEADS = [dict(id=home["id"], property_id=home["id"], serial_no=home["serial_no"], property_title=home["title"], city_name=home["city_name"],
              area=home["area"], price=27_800_000_000, price_per_meter=232_000_000, phone_number="09120001200", status="new", notified=True,
              created_at="2026-12-26T13:34:54", scraped_at="2026-12-26T13:33:54") for home in HOMES]
CUSTOMERS = [dict(id=id, full_name=name, mobile1="09120000900", temperature=temperature, source=source, budget_max=29_500_000_000,
                  desired_district="سعادت‌آباد، شهرک غرب", consultant_name="آرمان امینی", followups=[dict(date="1405/10/06", time="16:30")],
                  created_at="2999-01-01T00:00:00") for id, name, temperature, source in ((113, "امید فراهانی", "hot", "in_person"),
                                                                                         (114, "پریسا مهرگان", "warm", "portal"))]
CONTACTS = [dict(id=1, name="ترانه سپهری", phone="09120001317", contact_type="owner", category="normal", city="خمینی‌شهر", tags="مالک,عجله دارد")]
JOBS = [dict(job_id="c5e2037a", category_name="خرید آپارتمان", city_name="تهران", owner_name="نیلوفر راد", divar_phone="09120000011",
             accounts_used=["09120000001", "09120000011"], status=status, progress=64, total_items=150, scraped_items=150, new_items=31,
             updated_items=97, started_at="2026-12-26T13:17:54", can_resume=status == "failed") for status in ("running", "failed", "completed")]
PROXIES = [dict(id=1, address="203.0.113.20", port=3128, is_working=True, success_count=140, fail_count=0, avg_response_time=0.42)]

SERVER = {"api/properties": HOMES, "api/crm/leads": LEADS, "api/crm/customers": CUSTOMERS, "api/crm/contacts": CONTACTS,
          "api/scraper/jobs": JOBS, "api/proxies": PROXIES}
LISTS = {"homes": "#properties-table", "leads": "#crm-leads-table", "customers": "#crm-customers-table", "contacts": "#contacts-table",
         "jobs": "#jobs-table", "proxies": "#proxies-table"}

SHOWN = """async lists => {
    await Promise.all([loadProperties(), loadLeads(), loadCustomers(), loadContacts(), loadJobs(), loadProxies()]);
    initCityPicker('filter-city-picker', [{ name: 'تهران', province: 'تهران' }], { valueId: 'filter-city' });
    document.getElementById('login-page')?.remove();
    document.head.insertAdjacentHTML('beforeend', `<style>
        *, ::before, ::after { transition: none !important; animation: none !important }
        #main-app, .looked-at { display: block !important; opacity: 1 !important }
    </style>`);
    for (const list of lists)       // the other pages stay closed: to lay them all out took twice the time
        for (let e = document.querySelector(list); e; e = e.parentElement) if (e.matches('.section-content, .tab-pane')) e.classList.add('looked-at');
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
ROWS = """body => {
    let box = document.querySelector(body); const rows = [...box.rows];
    while (!/auto|scroll/.test(getComputedStyle(box).overflowX)) box = box.parentElement;
    return {
        beyond: box.scrollWidth - box.clientWidth,
        rows: rows.map(row => [...row.cells].at(-1)).map(cell => [...cell.querySelectorAll('button, .btn')].filter(e => e.getClientRects().length)
            .map(e => { const r = e.getBoundingClientRect(); return { top: r.top, bottom: r.bottom }; })),
    };
}"""
LINES = """cells => cells.map(selector => [...document.querySelectorAll(selector)].map(e => {
    const text = document.createRange(); text.selectNodeContents(e);
    return new Set([...text.getClientRects()].filter(r => r.width).map(r => Math.round(r.bottom))).size;
}))"""


@pytest.fixture(scope="module")
def panel():
    """The real page with its own scripts. The server behind it knows a row or three of each list and nothing else."""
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
        page.evaluate(SHOWN, list(LISTS.values()))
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


class TestTheRowsOfAList:

    @pytest.mark.parametrize("name", LISTS)
    @pytest.mark.parametrize("width", TABLETS)
    def test_the_buttons_stand_side_by_side_inside_the_card(self, panel, name, width):
        is_ = at(panel, width, ROWS, LISTS[name])
        assert len(is_["rows"]) in (1, 2, 3), "the panel didn't draw the rows"
        assert is_["beyond"] <= 0, "past the edge of the card"
        for buttons in is_["rows"]:
            assert len(buttons) >= 2
            if name == "jobs" and width >= 1024:    # the form stands beside them: two by two
                assert len({round(b["top"]) for b in buttons}) <= 2
            else:
                assert max(b["top"] for b in buttons) < min(b["bottom"] for b in buttons)

    @pytest.mark.parametrize("width", TABLETS)
    def test_a_price_and_an_area_never_break(self, panel, width):
        rents, areas, budgets = at(panel, width, LINES, ["#properties-table .pt-price small", "#properties-table td:nth-child(4)",
                                                         "#crm-customers-table td:nth-child(6)"])
        assert set(rents) == set(areas) == set(budgets) == {1}

    @pytest.mark.parametrize("width", [390, *TABLETS, 1366, 1440])
    def test_an_empty_list_says_so(self, panel, width):
        """The column that steps aside on a small screen took the sentence of an empty list with it."""
        shown = """names => { const bodies = names.map(name => document.querySelector(name)), rows = bodies.map(body => body.innerHTML);
            bodies.forEach(body => body.innerHTML = '<tr><td colspan="10">هیچ چیزی وجود ندارد</td></tr>');
            const seen = bodies.map(body => body.querySelector('td').getClientRects().length); bodies.forEach((body, i) => body.innerHTML = rows[i]); return seen; }"""
        assert at(panel, width, shown, list(LISTS.values())) == [1] * len(LISTS)
