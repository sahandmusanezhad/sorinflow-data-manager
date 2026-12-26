"""
Letters painted by a background.

A title in the colours of the brand is no coloured text. It is a background that
shows only where there are letters, and it ends where the box of the line ends.
Dots, tails and a kasra hang lower than that, and «آ» stands higher. Where the
lines are set close they were cut off flat: in the title of the landing page and
in the cards of the panel.
"""
from pathlib import Path
from urllib.parse import urlsplit

import pytest

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
WORDS = "آماده، سالم، تنظیم"

FILL_IN = """([theme, words]) => {
    document.documentElement.dataset.theme = theme;
    for (const value of document.querySelectorAll('.stat-card .stat-value')) {
        value.textContent = words;
        for (let e = value; e !== document.body; e = e.parentElement)
            if (getComputedStyle(e).display === 'none') e.style.setProperty('display', 'block', 'important');
    }
}"""
# An empty inline-block stands on the same line as the letters, and a canvas knows how far they reach from it.
CUT_OFF = """async () => {
    document.body.getBoundingClientRect();
    await document.fonts.ready;
    const painted = [...document.querySelectorAll('body *')].filter(e => getComputedStyle(e).webkitBackgroundClip === 'text' && e.checkVisibility());
    return { painted: painted.length, cut: painted.flatMap(e => {
        const { font, direction } = getComputedStyle(e), pen = document.createElement('canvas').getContext('2d');
        Object.assign(pen, { font, direction });
        const letters = pen.measureText(e.textContent), stand = e.appendChild(document.createElement('i'));
        stand.style.display = 'inline-block';
        const line = stand.getBoundingClientRect().bottom, box = e.getBoundingClientRect();
        stand.remove();
        const beyond = { top: letters.actualBoundingBoxAscent - (line - box.top), bottom: letters.actualBoundingBoxDescent - (box.bottom - line) };
        return Object.entries(beyond).filter(([side, by]) => by > 0).map(([side, by]) => `«${e.textContent}»: ${Math.ceil(by)} px at the ${side}`);
    }) };
}"""


@pytest.fixture
def opened(chrome):
    """A page as it is written, with its styles and its font and without its scripts."""
    def answer(route):
        file = FRONTEND / urlsplit(route.request.url).path.removeprefix("/dashboard").strip("/")
        if file.is_file() and file.suffix != ".js":
            route.fulfill(path=file)
        else:
            route.abort()

    page = chrome.new_page()
    page.route("**/*", answer)

    def open_page(name: str, width: int):
        page.set_viewport_size({"width": width, "height": 900})
        page.goto(f"http://site.test/{name}")
        return page
    yield open_page
    page.close()


@pytest.mark.parametrize("width", [390, 820, 1440])
def test_the_titles_of_the_landing_page_are_whole(opened, width):
    letters = opened("landing.html", width).evaluate(CUT_OFF)
    assert letters["painted"] > 10 and letters["cut"] == []


@pytest.mark.parametrize("theme", ["dark", "light"])
@pytest.mark.parametrize("width", [390, 1440])
def test_the_cards_of_the_panel_are_whole(opened, width, theme):
    page = opened("index.html", width)
    page.evaluate(FILL_IN, [theme, WORDS])
    letters = page.evaluate(CUT_OFF)
    assert letters["painted"] > 20 and letters["cut"] == []
