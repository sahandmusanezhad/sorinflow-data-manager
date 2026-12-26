"""
The live demo's browser side and the folder that is published
(demo/browser/ and demo/build.py).
"""
import json
import os
import re
import shutil
import subprocess
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./_test_demo_site.db")
os.environ.setdefault("SECRET_KEY", "0123456789abcdef0123456789abcdef")
os.environ.setdefault("LOGS_PATH", "/tmp")
os.environ.setdefault("IMAGES_PATH", "/tmp")

import pytest                                               # noqa: E402
from PIL import Image                                       # noqa: E402

from demo import build, questions, record                   # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FRONTEND = ROOT / "frontend"

# Written like an address the page reads, and is not one.
NOT_READ = {
    "/portal",                                                     # a page, not an answer
    "/public/client-error",                                        # sent, never read
    "/ai/embed/run", "/ai/photo/run", "/ai/reader/run",            # handed to a helper that posts them
}


def read_by_the_front_end() -> list:
    """Every address under /api that a script or a page asks for with GET."""
    written = re.compile(
        r"""(?P<quote>['"`])(?:\$\{API(?:_BASE)?\}|/api)?"""
        r"""(?P<address>/(?:ai|auth|backup|crm|email|filing|forwarder|gcp|maintenance|monitoring|portal|properties|proxies|public|scraper|sms|stats|users)"""
        r"""(?:[/?$][^'"`\n]*|(?:(?!(?P=quote)).)*?))(?P=quote)""")
    method = re.compile(r"""^\s*(?:\+[^,;{]*)?,\s*(?:\{[^}]*?)?method\s*:\s*['"](\w+)""", re.S)
    found = set()
    for file in [*FRONTEND.glob("js/*.js"), *FRONTEND.glob("js/ai/*.js"), *FRONTEND.glob("*.html")]:
        source = file.read_text(encoding="utf-8")
        for match in written.finditer(source):
            asked_with = method.search(source[match.end():match.end() + 260])
            if asked_with is None or asked_with[1] == "GET":
                found.add(filled_in(match["address"]))
    return sorted(found - NOT_READ - {"/crm/insights"} | {f"/crm/insights?days={days}" for days in windows()})


def windows() -> list:
    """The one choice that always goes along: how far back the statistics look."""
    box = re.search(r'<select[^>]*id="ins-window".*?</select>', (FRONTEND / "index.html").read_text(encoding="utf-8"), re.S)
    return re.findall(r'value="(\d+)"', box[0])


def filled_in(address: str) -> str:
    """The address with something in place of its ${…} parts: a 1 in the path,
    nothing among the filters, which is what an untouched form sends."""
    path, _, query = address.partition("?")
    path = re.sub(r"\$\{(?:entityType|type)\}", "lead", re.sub(r"\$\{(?!entityType|type)[^}]*\}", "1", path)).split("${")[0]
    query = "&".join(part for part in re.sub(r"\$\{[^}]*\}?", "", query).split("&") if re.fullmatch(r"\w+=[\w:.-]+", part))
    return path + ("?" + query if query else "")


def test_the_browser_answers_like_the_server_does():
    node = shutil.which("node")
    assert node, "node is not on PATH, and demo/browser/answers.js is JavaScript. CI's runner has it; this must not be skipped."
    addresses = read_by_the_front_end()
    asked = {
        "addresses": addresses,
        "fixed": [*questions.FIXED, *questions.OF_THE_VISITOR],
        "one": {address: record.file_name(address) for address in [*questions.ONE, *questions.FOUND_ON_THE_WAY]},
        "texts": {"/backup/relay-worker": "text/relay-worker.txt", "/email/preview/1": "text/email-1.html"},
    }
    done = subprocess.run([node, "tests/js/demo_answers.mjs"], cwd=ROOT, input=json.dumps(asked),
                          capture_output=True, text=True, timeout=30)
    assert done.returncode == 0, done.stderr
    assert "32 checks passed" in done.stdout, done.stdout


# ── the folder that is published ─────────────────────────────────────────────

SITE, REPO = "https://someone.github.io/a-fork/", "https://github.com/someone/a-fork"


@pytest.fixture(scope="module")
def recording(tmp_path_factory):
    """A recording with nothing in it but the pages, as the application sends them."""
    from fastapi.testclient import TestClient

    from app.config import get_settings
    from app.main import app
    folder = tmp_path_factory.mktemp("recording")
    (folder / "pages").mkdir()
    (folder / "lists").mkdir()
    client = TestClient(app)
    with pytest.MonkeyPatch.context() as setting:
        setting.setattr(get_settings(), "public_auth_enabled", True)         # as in demo/stage.py; the portal is shut without it
        for name, address in record.PAGES.items():
            (folder / "pages" / name).write_text(client.get(address).text, encoding="utf-8")
    (folder / "meta.json").write_text('{"moment": "2026-12-25T17:00:00"}', encoding="utf-8")
    (folder / "lists" / "leads.json").write_text('{"rows": []}', encoding="utf-8")
    (folder / "expected.json").write_text("{}", encoding="utf-8")
    return folder


@pytest.fixture(scope="module")
def site(recording, tmp_path_factory):
    out = tmp_path_factory.mktemp("out") / "site"
    build.build(FRONTEND, recording, out, SITE, REPO)
    return out


class _Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.links, self.scripts, self.metas = [], [], {}
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        found = dict(attrs)
        self.links += [found[a] for a in ("href", "src") if found.get(a)]
        if tag == "script":
            self.scripts.append(found.get("src"))
        if tag == "meta":
            self.metas[found.get("name") or found.get("property")] = found.get("content")


PAGES = {"index.html": "", "dashboard/index.html": "dashboard/", "portal/index.html": "portal/", "404.html": "wherever/it/was"}


@pytest.mark.parametrize("page", PAGES)
def test_every_link_of_a_page_leads_to_a_file_of_the_site_or_outside(site, page):
    text = (site / page).read_text(encoding="utf-8")
    base = re.search(r'<base href="([^"]+)"', text)
    for link in _Page(text).links:
        address = urljoin(base[1] if base else SITE + PAGES[page], link)
        if link.startswith(("#", "data:")) or not address.startswith(("https://someone.github.io/", "http://", "/")):
            continue
        assert address.startswith(SITE), f"{link} leaves the folder of the site"
        file = site / unquote(urlsplit(address).path).removeprefix("/a-fork/")
        assert (file / "index.html" if file.is_dir() else file).is_file(), f"{link} leads nowhere"


@pytest.mark.parametrize("page", ["index.html", "dashboard/index.html", "portal/index.html"])
def test_the_stand_in_for_the_server_is_there_before_anything_asks(site, page):
    text = (site / page).read_text(encoding="utf-8")
    first, second = _Page(text).scripts[:2]
    assert first.split("?")[0].endswith("demo/answers.js") and second.split("?")[0].endswith("demo/demo.js")
    assert 'data-moment="2026-12-25T17:00:00"' in text
    assert 'class="demo-strip"' in text and REPO in text


def test_no_address_of_a_server_or_a_company_is_left(site):
    """A page under /a-fork/ has no root to point at, and nobody at sorinflow.com
    answers for a demo of somebody's fork."""
    pages = [f for f in site.rglob("*") if f.suffix in (".html", ".js", ".css") and ".min." not in f.name and f.parent.name not in ("vendor", "demo")]
    assert len(pages) > 8
    for file in pages:
        text = file.read_text(encoding="utf-8")
        assert not re.findall(r"""(?:href|src|action)=["']/(?!/)[^"']*|url\(["']?/[^)]*|["'`]/(?:(?:dashboard|images)(?:/[\w./-]*)?|portal/?)["'`?]""", text), file.name
        assert not re.findall(r"(?<!«)sorinflow\.com|kavenegar\.com/sdk|tel:09120000000|@sorinflow\b", text), file.name


def test_the_links_of_a_fork_lead_to_the_fork(site):
    landing = (site / "index.html").read_text(encoding="utf-8")
    assert f'href="{REPO}"' in landing and f'href="{REPO}/issues"' in landing
    metas = _Page(landing).metas
    assert metas["og:url"] == SITE and metas["robots"] == "noindex"
    assert f'href="{REPO}/blob/main/docs/api.md"' in (site / "dashboard" / "index.html").read_text(encoding="utf-8")


def test_the_first_page_shows_the_program_and_the_picture_opens_it(site):
    landing = (site / "index.html").read_text(encoding="utf-8")
    link = re.search(r'</header>\s*<a class="demo-picture rv" href="dashboard/">(<img [^>]+>)</a>\s*<!-- ═══ product', landing)
    assert link, "the picture belongs between the opening and the product"
    picture = {k: v for k, v in re.findall(r'(\w+)="([^"]*)"', link[1])}
    file = site / picture["src"]
    assert file.read_bytes() == (ROOT / "docs" / "readme" / "hero-dark.webp").read_bytes()
    with Image.open(file) as shown:
        assert (int(picture["width"]), int(picture["height"])) == shown.size, "a wrong size makes the page jump while it loads"
    assert "پنل" in picture["alt"] and len(picture["alt"]) > 40


def test_a_pasted_link_shows_the_demo_and_not_the_company(site):
    """The application's own card says sorinflow.com."""
    metas = _Page((site / "index.html").read_text(encoding="utf-8")).metas
    assert metas["og:image"] == metas["twitter:image"] == SITE + "demo/card.jpg"
    assert not (site / "og.png").exists()
    card = site / "demo" / "card.jpg"
    assert card.stat().st_size < 300_000, "WhatsApp leaves a heavier picture out"
    with Image.open(card) as shown:
        assert (str(shown.width), str(shown.height)) == (metas["og:image:width"], metas["og:image:height"])


def test_the_recording_is_published_without_what_only_the_check_needs(site):
    names = {str(f.relative_to(site / "demo" / "data")) for f in (site / "demo" / "data").rglob("*") if f.is_file()}
    assert names == {"meta.json", "lists/leads.json"}


def test_no_service_worker_and_no_app_to_install(site):
    names = {f.name for f in site.rglob("*")}
    assert not names & {"sw.js", "kvn-push-sw.js", "manifest.webmanifest", "landing.html", "portal.html"}
    assert 'rel="manifest"' not in (site / "dashboard" / "index.html").read_text(encoding="utf-8")


def test_a_page_that_has_changed_stops_the_build():
    """Replacing nothing would publish a page that points at a server that isn't there."""
    assert build.swap("a b a", "a", "c", 2) == "c b c"
    with pytest.raises(SystemExit, match="1 time.*found 2"):
        build.swap("a b a", "a", "c")


def test_a_folder_that_is_not_its_own_is_not_emptied(recording, tmp_path):
    (tmp_path / "thesis.txt").write_text("three years of work")
    with pytest.raises(SystemExit, match="thesis.txt"):
        build.build(FRONTEND, recording, tmp_path, SITE, REPO)
    assert (tmp_path / "thesis.txt").exists()


def test_the_site_can_be_put_together_twice(recording, site):
    build.build(FRONTEND, recording, site, SITE, REPO)
    assert (site / "index.html").is_file()


def test_a_changed_script_gets_a_new_address(recording, site, tmp_path):
    """Pages lets a browser keep a file for ten minutes. Under its old address
    the new page would run with the old script behind it."""
    def addresses(folder: Path) -> set:
        return {link for page in ("dashboard/index.html", "portal/index.html")
                for link in re.findall(r'(?:src|href)="([^"]+\.(?:js|css)\?v=[^"]+)"', (folder / page).read_text(encoding="utf-8"))}

    changed = shutil.copytree(FRONTEND, tmp_path / "frontend")
    with (changed / "js" / "app.js").open("a", encoding="utf-8") as script:
        script.write("// one more line\n")
    build.build(changed, recording, tmp_path / "site", SITE, REPO)

    before, after = addresses(site), addresses(tmp_path / "site")
    assert {"js/app.js", "css/style.css", "../dashboard/js/portal.js"} <= {link.partition("?")[0] for link in before}
    assert not before & after
