"""Asks the application everything the pages can ask, and writes the answers down.

The application runs inside this program, in a few processes at once because
finding matches is slow. There is no port and there are no background jobs; the
routes, the permissions and the database are the real ones.
"""
import asyncio
import json
import os
import re
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from multiprocessing import get_context
from pathlib import Path

from demo import outside, questions, stage
from demo.office import OWNER, VISITOR
from demo.stage import TEHRAN

SERVER = "https://panel.example.com"        # what the application takes itself for
PAGES = {"landing.html": "/", "panel.html": "/dashboard/", "portal.html": "/portal"}
MOMENT = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d(:\d\d(\.\d+)?)?(Z|[+-]\d\d:\d\d)")
SUBJECT, MESSAGE, LABEL, LINK = "{{subject}}", "{{message}}", "{{label}}", "https://example.com/{{link}}"


# ── what is written down ─────────────────────────────────────────────────────

def plain(value):
    """An answer as the demo needs it: every moment as the clock on the office
    wall. A page reads 17:00 without a zone as its own 17:00, in Berlin too."""
    if isinstance(value, dict):
        return {k: plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [plain(v) for v in value]
    if isinstance(value, str) and MOMENT.fullmatch(value):
        return f"{datetime.fromisoformat(value).astimezone(TEHRAN):%Y-%m-%dT%H:%M:%S}"
    return value


def at_noon(answer):
    """The days of a chart. A bare date is midnight in Greenwich to a browser,
    and so the day before in half of the world."""
    if isinstance(answer, dict):
        return {k: f"{v}T12:00:00" if k == "date" and re.fullmatch(r"\d{4}-\d\d-\d\d", str(v)) else at_noon(v)
                for k, v in answer.items()}
    return [at_noon(v) for v in answer] if isinstance(answer, list) else answer


# ── inside each process ──────────────────────────────────────────────────────

class _Application:
    def __init__(self, work: Path):
        stage.prepare(work)
        import httpx
        from loguru import logger

        from app.main import app
        logger.remove()
        self.attempts = outside.plug_in(work)
        self.loop = asyncio.new_event_loop()
        self.client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app, client=(outside.VISITOR_ADDRESS, 51000)),
            base_url=SERVER, timeout=120, follow_redirects=True)
        self.keys = self.loop.run_until_complete(self._keys())

    async def _keys(self) -> dict:
        from sqlalchemy import select

        from app.auth.jwt import TOKEN_ACCESS, access_claims, create_access_token
        from app.database import async_session_maker
        from app.models.user import User
        async with async_session_maker() as db:
            people = (await db.execute(select(User).where(User.username.in_([OWNER, VISITOR])))).scalars()
            return {p.username: create_access_token(access_claims(p), token_type=TOKEN_ACCESS) for p in people}

    async def ask(self, asked: list, who: str) -> dict:
        answers = {}
        for question in asked:
            method, path, options = question if isinstance(question, tuple) else ("GET", f"/api{question}", {})
            got = await self.client.request(method, path, headers={"Authorization": f"Bearer {self.keys[who]}"}, **options)
            answers[path if isinstance(question, tuple) else question] = (got.status_code, got.text)
        return answers


_application = None


def _open(work: str):
    global _application
    _application = _Application(Path(work))


def _ask(asked: list, who: str) -> tuple:
    answers = _application.loop.run_until_complete(_application.ask(asked, who))
    return answers, _application.attempts


# ── the interview ────────────────────────────────────────────────────────────

class Interview:
    """`with Interview(work, jobs) as app:` … `app.ask([path, …]) -> {path: answer}`"""

    def __init__(self, work: Path, jobs: int):
        self.pool = ProcessPoolExecutor(jobs, get_context("spawn"), _open, (str(work),))

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.pool.shutdown(cancel_futures=True)

    def raw(self, asked: list, who: str = OWNER, expect: dict = None) -> dict:
        """Question → text of the answer. Stops at the first one that is not what
        it should be: a demo with a hole in it is worse than no new demo."""
        parts = [asked[n:n + 12] for n in range(0, len(asked), 12)]
        texts = {}
        for answers, attempts in self.pool.map(_ask, parts, [who] * len(parts)):
            if attempts:
                raise SystemExit(f"The application tried to reach the network: {', '.join(sorted(set(attempts)))}")
            for path, (status, text) in answers.items():
                if status != (expect or {}).get(path, 200):
                    raise SystemExit(f"{path} was answered with {status}: {text[:300]}")
                texts[path] = text
        return texts

    def ask(self, asked: list, who: str = OWNER, expect: dict = None) -> dict:
        return {path: plain(json.loads(text)) for path, text in self.raw(asked, who, expect).items()}

    def pages(self) -> dict:
        """The three pages as the server sends them: it leaves things out of the
        files that this office has not set up."""
        got = self.raw([("GET", path, {}) for path in PAGES.values()])
        return {name: got[path] for name, path in PAGES.items()}

    def sign_in(self) -> dict:
        """What both doors answer to the right password, without a key that opens anything."""
        password = os.environ["SUPER_ADMIN_PASSWORD"]
        got = self.raw([("POST", "/api/users/token", {"data": {"username": OWNER, "password": password}}),
                        ("POST", "/api/public/auth/login", {"json": {"identifier": VISITOR, "password": password}})])
        return {path.removeprefix("/api"): {**json.loads(text), "access_token": "demo"} for path, text in got.items()}

    def letter(self) -> dict:
        """The mail preview follows what is typed, so it is kept with blanks in it."""
        def filled(**button):
            path = "/api/email/broadcast/preview"
            return self.raw([("POST", path, {"json": {"subject": SUBJECT, "message": MESSAGE, **button}})])[path]
        return {"plain": filled(), "button": filled(cta_label=LABEL, cta_url=LINK)}

    def whole(self, path: str) -> dict:
        """A list with all its rows, however many pages the application cuts it into."""
        answer = self.ask([path])[path]
        rows = next(k for k in ("items", "events", "lines") if k in answer)
        total, step = answer.get("total", 0), len(answer[rows])
        if total > step:
            following = ([f"{path}&page={n}" for n in range(2, answer["pages"] + 1)] if "pages" in answer
                         else [f"{path}&offset={n}" for n in range(step, total, step)])
            rest = self.ask(following)
            for question in following:
                answer[rows] += rest[question][rows]
        if rows != "lines" and "total" in answer and len(answer[rows]) != total:
            raise SystemExit(f"{path} promised {total} rows and gave {len(answer[rows])}")
        return {"rows": answer.pop(rows), "rest": answer}


    def ledger(self) -> dict:
        """The calls to the models: the newest of all, of every agent, and the ones
        that failed. A filter reaches further back than the plain list does."""
        path = questions.LEDGER
        agents = self.ask([path])[path]["agents"]
        answers = self.raw([path, f"{path}&failed_only=true", *(f"{path}&agent={agent}" for agent in agents)])
        rows = {r["id"]: r for text in answers.values() for r in json.loads(text)["items"]}
        return {"rows": plain(sorted(rows.values(), key=lambda r: r["created_at"], reverse=True)), "rest": {"agents": agents}}


def file_name(address: str) -> str:
    """'/crm/leads/{id}' → 'one/crm-leads.json'"""
    return "one/" + re.sub(r"\W+", "-", address.partition("?")[0].replace("{id}", "")).strip("-") + ".json"


def record(work: Path, out: Path, jobs: int, now: datetime) -> dict:
    """Write everything below `out`; returns how many answers there are of each kind."""
    from app.services.property_kind import PROPERTY_KINDS

    def write(name: str, content):
        file = out / name
        file.parent.mkdir(parents=True, exist_ok=True)
        text = content if isinstance(content, str) else json.dumps(content, ensure_ascii=False, separators=(",", ":"))
        file.write_text(text, encoding="utf-8")

    with Interview(work, jobs) as app:
        fixed = app.ask(questions.FIXED, expect=questions.REFUSED) | app.ask(list(questions.OF_THE_VISITOR), VISITOR)
        for path in ("/stats/dashboard", *(p for p in fixed if p.startswith("/crm/insights"))):
            fixed[path] = at_noon(fixed[path])

        lists = {name: app.whole(path) if path != questions.LEDGER else app.ledger()
                 for name, path in (questions.LISTS | {"calendar": questions.calendar(now)}).items()}
        for name, content in lists.items():
            write(f"lists/{name}.json", content)
        rows = {name: content["rows"] for name, content in lists.items()}

        known = {address: [str(r[key]) for r in rows[name]] for address, (name, key) in questions.ONE.items()}
        found = ([r for r in rows["calendar"] if r["kind"] == "event"], fixed["/crm/matches?status=new&limit=40"]["items"],
                 fixed["/forwarder/devices"]["devices"])
        known |= {address: [str(r["id"]) for r in these] for address, these in zip(questions.FOUND_ON_THE_WAY, found)}
        asked = {address: {n: address.replace("{id}", n) for n in ids} for address, ids in known.items()}
        answers = app.ask([path for paths in asked.values() for path in paths.values()])
        for address, paths in asked.items():
            write(file_name(address), {n: answers[path] for n, path in paths.items()})

        texts = {"/backup/relay-worker": "text/relay-worker.txt"} | {
            f"/email/preview/{t['key']}": f"text/email-{t['key']}.html" for t in fixed["/email/templates"]["templates"]}
        for path, text in app.raw(list(texts)).items():
            write(texts[path], text)
        for name, text in app.pages().items():
            write(f"pages/{name}", text)

        asked = questions.to_compare(rows, now)
        write("expected.json", app.ask(asked))
        doors = {"doors": app.sign_in(), "letter": app.letter()}

    write("fixed.json", fixed)
    write("meta.json", {
        "moment": f"{now.astimezone(TEHRAN):%Y-%m-%dT%H:%M:%S}", "refused": questions.REFUSED, "texts": texts,
        "one": {address: file_name(address) for address in known}, "kinds": PROPERTY_KINDS, **doors})
    return {"fixed": len(fixed), "rows": sum(map(len, rows.values())), "one": len(answers), "to compare": len(asked)}
