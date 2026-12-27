"""
The documentation's own correctness.

A mermaid block that does not parse renders as a red "Unable to render rich
display" box on GitHub: the diagram is replaced by a stack trace, on the page
that is the project's front door. That happened here: a `;` inside a
sequenceDiagram note is a statement separator, so the note ended early and the
rest of the line became a syntax error.

These are static checks, not a mermaid parser. They cover the constructs that
have actually broken a diagram in this repository, every link and picture, and
the claims that the code can confirm: the numbers in the README, the settings
and their defaults, the permissions and the parts of the API.
"""
import os
import re
import sys
import unicodedata
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./_test_docs.db")
os.environ.setdefault("SECRET_KEY", "0123456789abcdef0123456789abcdef")
os.environ.setdefault("LOGS_PATH", "/tmp")
os.environ.setdefault("IMAGES_PATH", "/tmp")

REPO_URL = "https://github.com/sahandmusanezhad/sorinflow-data-manager/blob/main/"
PAGES = sorted([*ROOT.glob("*.md"), *(ROOT / "docs").rglob("*.md"),
                *(ROOT / "deploy").rglob("*.md"), *(ROOT / ".github").rglob("*.md")])


def _name(page: Path) -> str:
    return page.relative_to(ROOT).as_posix()


def _read(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def _mermaid_blocks():
    """(place, kind, lines) for every ```mermaid fence in every page."""
    out = []
    for page in PAGES:
        buf, start = None, 0
        for i, line in enumerate(page.read_text(encoding="utf-8").split("\n"), 1):
            s = line.strip()
            if s == "```mermaid":
                buf, start = [], i
            elif buf is not None and s == "```":
                kind = next((b.strip().split()[0] for b in buf if b.strip()), "")
                out.append((f"{_name(page)}:{start}", kind, buf))
                buf = None
            elif buf is not None:
                buf.append(line)
    return out


class TestMermaidWillRender:

    def test_there_are_diagrams_at_all(self):
        places = [place.split(":")[0] for place, _, _ in _mermaid_blocks()]
        assert {"README.md", "README.fa.md"} <= set(places)
        assert places.count("docs/architecture.md") >= 4

    @pytest.mark.parametrize("page", PAGES, ids=_name)
    def test_every_fence_is_closed(self, page):
        assert page.read_text(encoding="utf-8").count("```") % 2 == 0

    def test_no_semicolon_inside_a_diagram(self):
        """`;` separates statements in mermaid. Inside a label or a note it
        ends the statement early and everything after it is a parse error."""
        bad = [f"  {place} [{kind}] {line.strip()[:100]}"
               for place, kind, body in _mermaid_blocks() for line in body if ";" in line]
        assert not bad, "semicolon inside a mermaid block:\n" + "\n".join(bad)

    def test_flowchart_labels_with_punctuation_are_quoted(self):
        """`A[foo (bar)]` is a parse error; `A["foo (bar)"]` is not."""
        bad = []
        for place, kind, body in _mermaid_blocks():
            if kind not in ("flowchart", "graph"):
                continue
            for line in body:
                for m in re.finditer(r'\[([^"\]]*)\]', line):
                    # [( … )] is a shape, the database one, not a label
                    if any(c in m.group(1) for c in "()") and not m.group(1).startswith("("):
                        bad.append(f"  near {place} {line.strip()[:100]}")
        assert not bad, "unquoted punctuation in a flowchart label:\n" + "\n".join(bad)

    def test_known_diagram_kinds_only(self):
        """A typo in the kind renders the whole block as an error box."""
        allowed = {"flowchart", "graph", "sequenceDiagram", "erDiagram",
                   "classDiagram", "stateDiagram", "stateDiagram-v2",
                   "gantt", "pie", "journey", "timeline"}
        for place, kind, _ in _mermaid_blocks():
            assert kind in allowed, f"{place}: unknown diagram kind {kind!r}"


def _prose(text: str) -> str:
    """The page without its code, where a bracket is not a link."""
    text = re.sub(r"^\s*(```|~~~).*?^\s*\1\s*$", "", text, flags=re.S | re.M)
    return re.sub(r"`[^`\n]*`", "", text)


def _anchors(page: Path) -> set:
    """The #anchors GitHub gives a page's headings: lower case, spaces become
    hyphens, and everything is dropped that is not a letter, a mark, a digit, a
    connector or a hyphen. The Persian half-space stays, so a link without it
    leads nowhere."""
    text = re.sub(r"^\s*(```|~~~).*?^\s*\1\s*$", "", page.read_text(encoding="utf-8"), flags=re.S | re.M)
    found, seen = set(re.findall(r'\bid="([^"]+)"', text)), {}
    for heading in re.findall(r"^#{1,6} +(.+?) *#* *$", text, re.M):
        heading = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", re.sub(r"<[^>]+>", "", heading))
        slug = "".join(c for c in heading.lower() if c in " -\u200c"
                       or unicodedata.category(c)[0] in "LM"
                       or unicodedata.category(c) in ("Nd", "Nl", "Pc")).replace(" ", "-")
        n = seen.get(slug, 0)
        seen[slug] = n + 1
        found.add(f"{slug}-{n}" if n else slug)
    return found


def _links(page: Path):
    text = _prose(page.read_text(encoding="utf-8"))
    for target in re.findall(r"\]\(\s*<?([^)\s>]+)>?[^)]*\)", text):
        yield target
    for target in re.findall(r'\b(?:href|src|srcset)="([^"]+)"', text):
        yield target


class TestEveryLinkGoesSomewhere:

    @pytest.mark.parametrize("page", PAGES, ids=_name)
    def test_files_and_headings_exist(self, page):
        bad = []
        for link in _links(page):
            target = link.replace(REPO_URL, "/")
            if re.match(r"[a-z][a-z0-9+.-]*:", target):
                continue                                    # another site, an address
            path, _, anchor = target.partition("#")
            base = ROOT if path.startswith("/") else page.parent
            file = (base / path.lstrip("/")).resolve() if path else page
            if not file.exists():
                bad.append(f"{link}: no such file")
            elif anchor and file.suffix == ".md" and anchor not in _anchors(file):
                bad.append(f"{link}: no such heading")
        assert not bad, f"dead links in {_name(page)}:\n  " + "\n  ".join(bad)

    def test_every_page_can_be_reached_from_the_readme(self):
        """A page nobody links to is a page nobody reads."""
        seen, todo = set(), [ROOT / "README.md"]
        while todo:
            page = todo.pop()
            if page in seen:
                continue
            seen.add(page)
            for link in _links(page):
                path = link.replace(REPO_URL, "/").partition("#")[0]
                if not path.endswith(".md") or "://" in path:
                    continue
                todo.append(((ROOT if path.startswith("/") else page.parent) / path.lstrip("/")).resolve())
        lost = [_name(p) for p in PAGES if p not in seen and p.parent.name != ".github"]
        assert not lost, f"nothing links to {lost}"

    @pytest.mark.parametrize("name", ["README.md", "README.fa.md"])
    def test_the_demo_is_linked_where_it_is_published(self, name):
        """GitHub Pages puts it at https://<owner>.github.io/<repository>/."""
        owner, repository = REPO_URL.split("/")[3:5]
        site = f"https://{owner}.github.io/{repository}/"
        links = {link for link in _links(ROOT / name) if ".github.io" in link}
        assert site in links, "the front page doesn't lead to the demo"
        assert links <= {site, site + "dashboard/", site + "portal/"}

    @pytest.mark.parametrize("page", PAGES, ids=_name)
    def test_a_picture_keeps_its_dark_version(self, page):
        """GitHub ends a paragraph where a line starts with <source>. After
        `<a href="…"><picture>` it shows an empty picture, then the light one in
        both themes. A tag alone on its line starts a block, which stays whole."""
        torn = [line[:100] for line in page.read_text(encoding="utf-8").split("\n")
                if "<picture>" in line and "</picture>" not in line and line.strip() != "<picture>"]
        assert not torn, "put <picture> on a line of its own:\n  " + "\n  ".join(torn)

    def test_no_picture_is_left_over(self):
        """Pictures are the heaviest thing in the repository."""
        used = {link.rsplit("/", 1)[-1] for page in PAGES for link in _links(page)}
        left = [p.name for p in (ROOT / "docs/readme").iterdir() if p.name not in used]
        assert not left, f"no page shows {left}"


def _persian(n: int) -> str:
    return f"{n:,}".replace(",", "٬").translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


class TestTheReadmeDoesNotLie:
    """Each of these was false for long enough to mislead someone reading it.
    They are cheap to assert and the assertion is the reason they stay fixed."""

    def test_the_numbers_are_the_codes_numbers(self):
        from app.auth.permissions import PERMISSIONS
        from app.config import CATEGORIES, CITIES
        from app.database import Base
        from app.main import app
        verbs = {"get", "post", "put", "patch", "delete"}
        counted = {
            ("API operations", "عملیات API"): sum(
                len(verbs & set(ops)) for ops in app.openapi()["paths"].values()),
            ("database tables", "جدول پایگاه داده"): len(Base.metadata.tables),
            ("background jobs", "کار پس‌زمینه"): _read("app/main.py").count("= asyncio.create_task"),
            ("cities", "شهر"): len(CITIES),
            ("listing categories", "دستهٔ آگهی"): len(CATEGORIES),
            ("separate permissions", "دسترسی جداگانه"): len(PERMISSIONS),
        }
        for (english, persian), n in counted.items():
            assert f"<h3>{n:,}</h3><sub>{english}</sub>" in _read("README.md"), f"{english}: the code has {n}"
            assert f"<h3>{_persian(n)}</h3><sub>{persian}</sub>" in _read("README.fa.md"), f"{persian}: the code has {n}"
        for page in ("README.md", "README.fa.md"):
            assert f"PostgreSQL-{len(Base.metadata.tables)}%20tables" in _read(page), f"the badge in {page}"

    def test_the_number_of_tests_is_not_inflated(self, request):
        """Counted only when the whole suite is collected, as it is in CI."""
        collected = request.session.items
        if {p.name for p in (ROOT / "tests").glob("test_*.py")} - {i.path.name for i in collected}:
            pytest.skip("only part of the suite was selected")
        claimed = int(re.search(r"<h3>([\d,]+)\+</h3><sub>automated tests</sub>", _read("README.md"))[1].replace(",", ""))
        assert claimed <= len(collected) < claimed + 500, f"the README says {claimed:,}+, the suite has {len(collected):,}"
        assert f"<h3>{_persian(claimed)}+</h3><sub>آزمون خودکار</sub>" in _read("README.fa.md")

    def test_it_says_that_the_tests_guard_the_image(self):
        assert "nothing reaches the registry unless they pass" in " ".join(_read("docs/development.md").split())

    def test_every_role_is_explained(self):
        from app.auth.permissions import VALID_ROLES
        text = _read("docs/architecture.md")
        assert not [r for r in VALID_ROLES if f"| `{r}` |" not in text]

    def test_every_permission_key_is_documented(self):
        from app.auth.permissions import PERMISSIONS
        text = _read("docs/api.md")
        missing = [k for k in PERMISSIONS if f"`{k}`" not in text]
        assert not missing, f"permission keys absent from docs/api.md: {missing}"

    def test_every_part_of_the_api_is_in_the_table(self):
        """The table once went eight routers out of date, including all three
        of the newest panels: someone reading it would not know they existed."""
        from app.main import app
        text = _read("docs/api.md")
        parts = {"/".join(p.split("/")[:3]) for p in app.openapi()["paths"] if p.startswith("/api/")}
        assert len(parts) > 15
        missing = sorted(p for p in parts if f"`{p}" not in text)
        assert not missing, f"absent from docs/api.md: {missing}"

    def test_the_advice_for_a_leaked_secret_survives(self):
        """Purging the history un-publishes nothing. Rotating comes first."""
        text = _read("docs/SECRETS.md")
        assert text.index("**Rotate first.**") < text.index("purge it from history")

    def test_it_says_where_the_pace_of_a_run_is_set(self):
        """The throttle an operator reaches for after a ban was read by nothing
        for months, and the page has to name the place that reads it now."""
        assert "StealthConfig.__post_init__" in _read("docs/architecture.md")

    def test_the_per_run_event_log_is_documented(self):
        """A feature nobody knows exists is a feature nobody uses, and this one
        is the answer to the question the owner asks most."""
        assert "/jobs/{id}/events" in _read("docs/api.md")
        assert "scraping_logs" in _read("docs/architecture.md")


def test_no_link_leads_to_somebody_elses_account():
    """The panel's download button and the foot of the landing page did, and what stands there is not ours to change."""
    ours, tools = "sahandmusanezhad", {"bogkonstantin", "docker", "actions"}
    pages = [p for folder in ("app", "demo", "docs", "frontend", "k8s", "scripts", ".github") for p in (ROOT / folder).rglob("*")
             if p.suffix in {".py", ".js", ".html", ".css", ".md", ".sh", ".yml", ".yaml"} and ".min." not in p.name and "vendor" not in p.parts]
    found = {(owner, str(p.relative_to(ROOT))) for p in [*pages, *ROOT.glob("*.md")]
             for owner in re.findall(r"//github\.com/([\w-]+)", p.read_text(encoding="utf-8"))}
    assert ours in {owner for owner, _ in found}
    assert sorted((owner, page) for owner, page in found if owner not in {ours, *tools}) == []


def test_there_is_one_python_everywhere():
    """The image had 3.10 while the tests ran on 3.11. So the tests said nothing
    about the image, and a fixed Pillow, which left 3.10 behind, never got in."""
    places = {
        "Dockerfile": r"uv venv --python (\d+\.\d+)",
        "Dockerfile.local": r"uv venv --python (\d+\.\d+)",
        ".github/workflows/ci.yml": r'python-version: "([\d.]+)"',
        ".github/workflows/deploy.yml": r'python-version: "([\d.]+)"',
        ".github/workflows/pages.yml": r'python-version: "([\d.]+)"',
        "requirements.lock": r"--python-version ([\d.]+)",
        "requirements-dev.lock": r"--python-version ([\d.]+)",
        "docs/development.md": r"[Pp]ython(?:-version)? ?(3\.\d+)",
        "README.md": r"badge/Python-([\d.]+)",
        "README.fa.md": r"badge/Python-([\d.]+)",
    }
    found = {place: set(re.findall(pattern, _read(place))) for place, pattern in places.items()}
    assert all(v == found["Dockerfile"] and len(v) == 1 for v in found.values()), found


class TestEverySettingIsOnThePage:
    """docs/configuration.md is where a setting is looked up. A setting that is
    not there does not exist for the reader, and a wrong default is worse."""

    NEVER_A_DEFAULT = {"SECRET_KEY", "DATABASE_URL", "REDIS_URL", "SUPER_ADMIN_PASSWORD"}

    def _rows(self):
        table = _read("docs/configuration.md").split("## All settings")[1]
        return dict(re.findall(r"^\| `([A-Z0-9_]+)` \| (.+?) \|", table, re.M))

    def _expected(self):
        from app.config import Settings
        out = {}
        for name, field in Settings.model_fields.items():
            key, v = (field.validation_alias.choices[0] if field.validation_alias else name.upper()), field.default
            v = float(v) if field.annotation is float else v
            if key in self.NEVER_A_DEFAULT:
                out[key] = "none that works"
            elif v == "":
                out[key] = "empty"
            else:
                out[key] = f"`{str(v).lower() if isinstance(v, bool) else v}`"
        return out

    def test_none_is_missing_and_none_is_invented(self):
        rows, expected = self._rows(), self._expected()
        assert not set(expected) - set(rows), "settings the page never mentions"
        assert not set(rows) - set(expected), "the page names settings the code does not have"

    def test_the_defaults_are_the_real_ones(self):
        rows = self._rows()
        wrong = {k: (rows.get(k), v) for k, v in self._expected().items() if rows.get(k) != v}
        assert not wrong, f"page, code: {wrong}"


class TestOptionalSecretsReachTheContainer:
    """A secretKeyRef that is not in the manifest is a value that sits in the
    Secret and never reaches the process — `kubectl patch secret` for it is a
    silent no-op. The manifest's own comment says so, and LLM_* was missing
    anyway. Every optional key config.py reads must be listed."""

    def test_every_llm_setting_is_in_the_backend_manifest(self):
        text = _read("k8s/04-backend.yaml")
        for key in ("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL"):
            assert f"key: {key}, optional: true" in text, \
                f"{key} is read by app/config.py but never reaches the pod"


class TestThePersianGuide:
    """docs/guide.fa.md is for the people who use the panel. It has to name
    every section they can open and every permission a manager can tick: a
    guide that skips a section is how «what is this menu item» questions start."""

    def _fa(self):
        return _read("docs/guide.fa.md")

    def test_it_exists_and_is_linked_from_both_readmes(self):
        assert "docs/guide.fa.md" in _read("README.md")
        assert "docs/guide.fa.md" in _read("README.fa.md")
        assert len(self._fa()) > 8000

    def test_the_readmes_link_to_each_other(self):
        assert "(README.fa.md)" in _read("README.md")
        assert "(README.md)" in _read("README.fa.md")

    def test_every_dashboard_section_is_described(self):
        js = _read("frontend/js/app.js")
        meta = js[js.index("const SECTION_META = {"):js.index("};", js.index("const SECTION_META = {"))]
        titles = re.findall(r"(?<![a-z])title: '([^']+)'", meta)   # not subtitle:
        assert len(titles) >= 12
        fa = self._fa()
        # the guide may use the short form of a title (e.g. «اسکرپر» for «اسکرپر دیوار»)
        missing = [t for t in titles if t not in fa and t.split(" — ")[0].split(" ")[0] not in fa]
        assert not missing, f"sections the Persian guide never mentions: {missing}"

    def test_every_permission_label_is_named(self):
        from app.auth.permissions import PERMISSIONS
        fa = self._fa()
        missing = [v for v in PERMISSIONS.values() if v.split(" ")[0] not in fa]
        assert not missing, f"permissions the Persian guide never names: {missing}"

    def test_it_covers_the_things_people_ask_about(self):
        fa = self._fa()
        for needle in ("تأیید هویت", "فقط چت", "Add to Home Screen", "دوباره زنگ بزن", "@BotFather"):
            assert needle in fa, needle

    def test_code_reads_the_right_way_round(self):
        """In a right-to-left page a `.env` in backticks is drawn as env. with
        the dot on the wrong side, and a command block starts from the right."""
        for page in PAGES:
            text = page.read_text(encoding="utf-8")
            if '<div dir="rtl">' not in text:
                continue
            inline = [c for c in re.findall(r"(?<!`)`([^`\n]+)`(?!`)", re.sub(r"```.*?```", "", text, flags=re.S))
                      if re.search(r"^[^A-Za-z0-9؀-ۿ]|[^A-Za-z0-9؀-ۿ]$", c)]
            assert not inline, f'{_name(page)}: write <code dir="ltr"> for {inline}'
            loose = [m.group(1) for m in re.finditer(r"([^\n]*)\n\n```(?!mermaid)\w+\n", text)
                     if m.group(1).strip() != '<div dir="ltr">']
            assert not loose, f'{_name(page)}: a code block outside <div dir="ltr"> after {loose}'

    def test_no_paragraph_starts_in_the_other_alphabet(self):
        """GitHub lets the first letter of a paragraph, heading or list decide
        its side. A Persian paragraph that opens with an English word is drawn
        from the left, and so is everything after that word."""
        for page in PAGES:
            text = re.sub(r"```.*?```", "", page.read_text(encoding="utf-8"), flags=re.S)
            persian = '<div dir="rtl">' in text
            text = re.sub(r'<(code|span) dir="\w+">.*?</\1>|!\[[^\]]*\]\([^)]*\)|\]\([^)]*\)', "", text)
            for block in re.split(r"\n\s*\n|\n(?=#+ )", text):
                if block.lstrip().startswith(("|", "<")):
                    continue
                first = re.search(r"[A-Za-zء-يٱ-ی]", block)
                assert not first or (first[0] > "z") == persian, \
                    f"{_name(page)}: this starts in the other alphabet: {block.strip()[:80]}"
