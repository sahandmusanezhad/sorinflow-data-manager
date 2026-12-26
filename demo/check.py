"""python -m demo.check: opens the built site in a real browser and looks for anything wrong.

The site is served as GitHub Pages would, under the name of a repository that
isn't this one. Visitors in Berlin go through every page, at a dark desk and
with a phone in daylight, and the questions the application answered while it was
being recorded are put to the site. One fault, and nothing is published.
"""
import argparse
import asyncio
import json
import os
import re
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import unquote, urlsplit

from playwright.async_api import async_playwright, Error

from demo.record import SERVER

NAME = "/some-fork/"
LOST = "no/such/page"
THREE = "https://cdn.jsdelivr.net/npm/three@"        # the landing page's stars; it does without them
INSIDE = {"dashboard/": ("#main-app", "doLogout()"), "portal/": ("#portal-view", "portalLogout()")}      # what is seen there, and the way out
TITLE, REFUSED = "نسخهٔ نمایشی", "این نسخهٔ نمایشی است و چیزی ذخیره یا فرستاده نمی‌شود"
BROKEN = re.compile(r"\bundefined\b|\bNaN\b|\[object \w+\]|\{\{\w+\}\}")
VISITORS = {
    "desk": {"viewport": {"width": 1440, "height": 900}, "color_scheme": "dark"},
    "phone": {"viewport": {"width": 390, "height": 844}, "color_scheme": "light", "is_mobile": True, "has_touch": True},
}


class _LikePages(SimpleHTTPRequestHandler):
    """The site is a folder of the host, and what isn't in it is answered with 404.html."""

    def translate_path(self, path):
        path = unquote(urlsplit(path).path)
        return str(Path(self.directory, path.removeprefix(NAME))) if path.startswith(NAME) else "/no such file"

    def send_error(self, code, message=None, explain=None):
        page = Path(self.directory, "404.html").read_text(encoding="utf-8")         # the only page that knows its address
        page = re.sub('<base href="[^"]*"', f'<base href="{NAME}"', page).encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(page)))
        self.end_headers()
        self.wfile.write(page)

    def log_message(self, *_):
        pass


class Visitor:
    """A browser window that writes down whatever goes wrong in it."""

    def __init__(self, who: str, base: str, faults: list):
        self.who, self.base, self.faults, self.page = who, base, faults, None

    def fault(self, what: str):
        line = f"{self.who}: {what}"
        if line not in self.faults:
            self.faults.append(line)

    async def come(self, browser, **looks) -> "Visitor":
        context = await browser.new_context(locale="fa-IR", timezone_id="Europe/Berlin", **looks)
        context.set_default_timeout(12_000)
        await context.route(lambda url: not url.startswith((self.base, "data:", "blob:")), self._outside)
        theme = "light" if looks.get("color_scheme") == "light" else "dark"
        await context.add_init_script(f"localStorage.setItem('sf-theme', '{theme}')")
        self.page = page = await context.new_page()
        page.on("pageerror", lambda error: self.fault(f"an error on {self.place()}: {error}"))
        page.on("console", lambda said: said.type == "error" and self._console(said.text))
        page.on("response", lambda r: r.status >= 400 and not r.url.endswith(LOST) and self.fault(f"{r.status} for {r.url}"))
        return self

    async def _outside(self, route):
        if not route.request.url.startswith(THREE):
            self.fault(f"{self.place()} asked for {route.request.url}")
        await route.fulfill(content_type="text/javascript", body="")

    def _console(self, text: str):
        if REFUSED not in text and "Failed to load resource" not in text:       # said by the page, and counted already
            self.fault(f"the console on {self.place()} says {text[:200]}")

    def place(self) -> str:
        return self.page.url.removeprefix(self.base) or "the first page"

    async def settled(self) -> str:
        """What can be read on the page, once it has stopped changing."""
        text, still = "", 0
        for _ in range(60):
            await self.page.wait_for_timeout(100)
            now = await self.page.evaluate("document.body.innerText")
            still = still + 1 if now == text else 0
            text = now
            if still == 3:
                break
        return text

    async def read(self, where: str, at_least: int = 40):
        """Settle down and look whether the text of the page makes sense."""
        text = await self.settled()
        if len(text) < at_least:
            self.fault(f"{where} is empty")
        for word in set(BROKEN.findall(text)):
            self.fault(f"{where} says «{word}»")
        for question in await self.page.evaluate("window.SorinDemo ? SorinDemo.server.missed : []"):
            self.fault(f"{where} asked {question}, which nobody recorded")


# ── the visits ───────────────────────────────────────────────────────────────

async def the_same_answers(visitor: Visitor, recording: Path):
    """Filters, sorting and paging are written twice, in Python and in JavaScript."""
    expected = (recording / "expected.json").read_text(encoding="utf-8")
    expected = re.sub(re.escape(SERVER) + "/?", visitor.base, expected).replace('"/images/', f'"{NAME}images/')
    expected = json.loads(expected)
    await visitor.page.goto(visitor.base + "dashboard/")
    given = await visitor.page.evaluate("""async addresses => Object.fromEntries(await Promise.all(
        addresses.map(async address => [address, await (await fetch('/api' + address)).json()])))""", list(expected))
    for address, answer in expected.items():
        if given[address] != answer:
            visitor.fault(f"the answer to {unquote(address)} isn't the application's")
    if len(expected) < 200:
        visitor.fault(f"only {len(expected)} questions to compare")


async def every_page(visitor: Visitor, listing: int):
    """From the landing page through the whole panel, and into a listing with its photos."""
    page = visitor.page
    await page.goto(visitor.base)
    await visitor.read("the landing page")
    beyond = await page.evaluate("document.querySelector('.hero').getBoundingClientRect().bottom - innerHeight")
    if beyond >= 1:
        visitor.fault(f"the first screen of the landing page is {beyond:.0f} px higher than the window")
    await page.click(".hero-ctas [href='dashboard/']:visible")
    await page.wait_for_selector("#main-app", state="visible")
    if not page.url.startswith(visitor.base + "dashboard/"):
        visitor.fault(f"the button on the landing page led to {page.url}")

    sections = await page.evaluate("[...document.querySelectorAll('.section-content')].map(e => e.id.slice('section-'.length))")
    tabs = await page.evaluate("[...document.querySelectorAll('[data-bs-target^=\"#crm-tab-\"]')].map(e => e.dataset.bsTarget)")
    if len(sections) < 15 or len(tabs) < 13:
        visitor.fault(f"only {len(sections)} pages and {len(tabs)} tabs were found")
    for name in sections:
        await page.evaluate("name => showSection(name)", name)
        await visitor.read(f"«{name}»")
        if not await page.locator(f"#section-{name}").is_visible():
            visitor.fault(f"«{name}» didn't open")
    await page.evaluate("showSection('crm')")
    for tab in tabs:
        await page.evaluate("tab => document.querySelector(`[data-bs-target=\"${tab}\"]`).click()", tab)
        await visitor.read(f"the tab {tab}")
        if not await page.locator(tab).is_visible():
            visitor.fault(f"the tab {tab} didn't open")
    await page.evaluate("id => viewProperty(id)", listing)
    await visitor.read("the window of a listing")
    await page.wait_for_function("[...document.querySelectorAll('.modal.show .carousel-item.active img')].some(photo => photo.naturalWidth > 300)")


async def nothing_happens(visitor: Visitor):
    """A button that saves, a number to call and an ad to open: each gets a sentence and no more."""
    page, note = visitor.page, "#toast.show"
    await page.goto(visitor.base + "dashboard/#/crm")
    await page.wait_for_selector("#main-app", state="visible")

    async def press(what: str, tab: str, button: str, sentence: str):
        await page.evaluate("tab => goCrm(tab)", tab)
        await page.wait_for_selector(f"#crm-tab-{tab} {button}")
        await visitor.settled()
        await page.locator(f"#crm-tab-{tab} {button}").locator("visible=true").first.click()
        try:
            await page.wait_for_selector(note)
            title, text = await page.inner_text("#toast-title"), await page.inner_text("#toast-message")
        except Error:
            title = text = ""
        if title != TITLE or sentence not in text:
            visitor.fault(f"{what} was followed by «{title}» «{text}»")
        await page.evaluate("bootstrap.Toast.getInstance('#toast')?.hide()")
        await page.wait_for_selector(note, state="hidden")

    await press("finishing a task", "tasks", "[onclick^='markTaskDone']", REFUSED)
    await press("calling somebody", "calls", "a[href^='tel:']", "ساختگی")
    await press("opening an ad", "calls", "a[href*='divar.ir']", "ساختگی")
    if len(page.context.pages) > 1 or not page.url.startswith(visitor.base):
        visitor.fault("a link that should have stayed shut was followed")


async def the_clock(visitor: Visitor, moment: str):
    """In Berlin, and whenever it is opened, the page is in Tehran at the moment of the recording."""
    await visitor.page.goto(visitor.base + "dashboard/")
    late = await visitor.page.evaluate("moment => (new Date() - new Date(moment)) / 1000", moment)
    if not 0 <= late < 60:
        visitor.fault(f"the clock is {late:.0f} seconds off")


async def the_doors(visitor: Visitor):
    """Out and in again with any name, in the panel and in the portal, and back from a page that isn't there."""
    page = visitor.page
    await page.goto(visitor.base + "dashboard/")
    await page.wait_for_selector("#main-app", state="visible")
    await page.evaluate("doLogout()")
    await page.fill("#login-username", "anybody")
    await page.fill("#login-password", "anything")
    await page.click("#login-btn")
    await page.wait_for_selector("#main-app", state="visible")

    await page.goto(visitor.base + "portal/")
    await page.wait_for_selector("#portal-view", state="visible")
    await visitor.read("the portal")
    await page.evaluate("portalLogout()")
    await page.fill("#li-id", "09120000000")
    await page.fill("#li-pass", "anything")
    await page.click("#li-btn")
    await page.wait_for_selector("#portal-view", state="visible")

    await page.goto(visitor.base + LOST)
    await visitor.read("the page that isn't there")
    await page.click("nav a:has-text('پنل')")
    await page.wait_for_selector("#main-app", state="visible")

    # who has gone out finds the door open again when they come back
    for place, (inside, leave) in INSIDE.items():
        await page.goto(visitor.base + place)
        await page.wait_for_selector(inside, state="visible")
        await page.evaluate(leave)
        await page.wait_for_selector(inside, state="hidden")
        await page.goto(visitor.base)
        await page.goto(visitor.base + place)
        await page.wait_for_selector(inside, state="visible")


async def a_bad_line(visitor: Visitor):
    """Every answer gets lost the first time it is asked for. That is no reason to show somebody a sign-in page."""
    lost = set()

    async def lose(route):
        if route.request.url in lost:
            return await route.continue_()
        lost.add(route.request.url)
        await route.abort()

    await visitor.page.route("**/demo/data/**", lose)
    for place, (inside, _) in INSIDE.items():
        await visitor.page.goto(visitor.base + place)
        await visitor.page.wait_for_selector(inside, state="visible")
        await visitor.read(f"{place} on a bad line")


def every_photo(site: Path, recording: Path, faults: list):
    """The pages load a photo when somebody gets to it. A missing one would wait for that."""
    named = {name for file in recording.rglob("*.json") for name in re.findall(r'"/images/([^"]+)"', file.read_text(encoding="utf-8"))}
    missing = sorted(name for name in named if not (site / "images" / name).is_file())
    faults += [f"photos: {name} isn't in the site" for name in missing]
    if len(named) < 10:
        faults.append(f"photos: only {len(named)} are named in the recording")


async def check(site: Path, recording: Path) -> list:
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(_LikePages, directory=str(site)))
    Thread(target=server.serve_forever, daemon=True).start()
    base, faults = f"http://127.0.0.1:{server.server_port}{NAME}", []
    moment = json.loads((recording / "meta.json").read_text(encoding="utf-8"))["moment"]
    listings = json.loads((recording / "lists" / "properties.json").read_text(encoding="utf-8"))["rows"]
    listing = next(row["id"] for row in listings if row["thumbnail_url"])
    every_photo(site, recording, faults)

    async with async_playwright() as play:
        browser = await play.chromium.launch(executable_path=os.environ.get("CHROME") or None)

        async def visit(who: str, errand, *more, **looks):
            visitor = await Visitor(who, base, faults).come(browser, **looks)
            try:
                await errand(visitor, *more)
            except Error as error:
                visitor.fault(f"{errand.__name__} stopped on {visitor.place()}: {error.message.splitlines()[0]}")
            await visitor.page.context.close()

        await asyncio.gather(
            visit("answers", the_same_answers, recording), visit("clock", the_clock, moment),
            *[visit(who, every_page, listing, **looks) for who, looks in VISITORS.items()],
            visit("buttons", nothing_happens, **VISITORS["desk"]), visit("doors", the_doors, **VISITORS["phone"]),
            visit("bad line", a_bad_line, **VISITORS["desk"]))
        await browser.close()
    server.shutdown()
    return faults


def main():
    ask = argparse.ArgumentParser(prog="python -m demo.check", description="Looks for faults in the built demo.")
    ask.add_argument("--out", default="_demo", type=Path, help="what python -m demo was given (default: _demo)")
    args = ask.parse_args()
    faults = asyncio.run(check(args.out / "site", args.out / "recording"))
    for line in faults:
        print("✗", line)
    if faults:
        raise SystemExit(f"{len(faults)} fault(s). The site isn't fit to be published.")
    print("The site answers as the application does, and every page opens.")


if __name__ == "__main__":
    main()
