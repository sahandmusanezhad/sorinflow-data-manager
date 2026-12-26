# Development

How to run SorinFlow on your own machine, test it, and find the file a change
belongs in. The rules for sending a change are in
[CONTRIBUTING.md](../CONTRIBUTING.md).

- [Run it](#run-it)
- [Run the tests](#run-the-tests)
- [Build the live demo](#build-the-live-demo)
- [Where a change belongs](#where-a-change-belongs)
- [Add a database column](#add-a-database-column)
- [Change a dependency](#change-a-dependency)
- [Conventions](#conventions)
- [Counting it yourself](#counting-it-yourself)

## Run it

You need Git and Docker with Compose v2.

```bash
scripts/local_up.sh
```

The script creates `.env.local` from the example, builds the stack, waits until it
answers and fills it with invented data. The panel is at
<http://localhost:8000/dashboard/>, with the accounts listed in the
[README](../README.md#run-it).

| Service | On your machine | Sign in |
|---|---|---|
| Application | `127.0.0.1:8000`, or `BACKEND_PORT` | password `local-pass-1234` |
| PostgreSQL | `127.0.0.1:5433`, database `divar_scraper_local` | `sorinflow` / `local-dev-only-pg` |
| Redis | `127.0.0.1:6380` | `local-dev-only-redis` |

What happens when you save a file:

| You changed | Then |
|---|---|
| Python in `app/` | Uvicorn restarts by itself |
| Anything in `frontend/` | reload the page |
| A model in `app/models/` | write a [migration](#add-a-database-column); the restart applies it |
| `requirements*.txt` or a Dockerfile | run `scripts/local_up.sh` again |

Everyday commands:

```bash
docker compose -f docker-compose.local.yml logs -f backend
```

```bash
docker compose -f docker-compose.local.yml exec db psql -U sorinflow divar_scraper_local
```

```bash
docker compose -f docker-compose.local.yml down
```

The local stack keeps to itself. The scrape scheduler, the Divar session check and
the download of the phone app are switched off in `.env.local`, and no provider has
a key.

## Run the tests

The suite needs a real PostgreSQL and a real Redis, because the models use
PostgreSQL types. The ones in the local stack will do. It also needs Python 3.12,
Node.js 18 or newer, Docker, GnuPG and `jq` on your machine: one test runs the panel's own
JavaScript, another starts the real nginx, and another takes a full backup and restores it.

Install the locked packages once:

```bash
python3.12 -m venv .venv
. .venv/bin/activate
pip install --require-hashes -r requirements-dev.lock
```

Point the suite at a database of its own:

```bash
export DATABASE_URL=postgresql+asyncpg://sorinflow:local-dev-only-pg@127.0.0.1:5433/sorinflow_test
export REDIS_URL=redis://:local-dev-only-redis@127.0.0.1:6380/9
export SECRET_KEY=any-long-string-for-the-tests-0123456789
export LOGS_PATH=/tmp/sorinflow-tests IMAGES_PATH=/tmp/sorinflow-tests
```

Then empty that database and run everything. **Empty it before every run:** the tests
add rows and leave them there, and a second run on the same database fails.

```bash
docker compose -f docker-compose.local.yml exec db sh -c \
  'dropdb --if-exists --force -U sorinflow sorinflow_test && createdb -U sorinflow sorinflow_test'
```

```bash
pytest tests/ -q
```

Two smaller parts run on their own. The relay tests cover the Telegram Worker:

```bash
(cd deploy/telegram-relay && node --test)
```

The tests that drop and rebuild tables are skipped until `PG_TEST_URL` is set. They
check the migrations and compare the schema with the models. Run them last, when
nothing else needs the database:

```bash
PG_TEST_URL=$DATABASE_URL pytest tests/ -q -m live_pg
```

Six more tests open the scraper's own browser. They are skipped where Playwright's
Chromium is not installed, and CI is one of those places.

> [!WARNING]
> Never point `DATABASE_URL` or `PG_TEST_URL` at a database you care about. The
> migration tests drop tables.

[CI](../.github/workflows/ci.yml) runs the same three steps on every push and every
pull request, and the deploy workflow calls the same file. An image is built only
after they pass, so nothing reaches the registry unless they pass.

What the suite covers:

| Area | For example |
|---|---|
| Collection | parsing Persian text and numbers, sale against rent, filters, Divar's own counts, stalls and restarts |
| Sessions and codes | choosing and changing accounts, cookies, code delivery, pacing |
| Accounts | the four roles, every permission, one-time codes, login limits, password reset |
| CRM | matching, the call queue, price watch, digest, calendar, filing |
| AI agents | masking, the spending limit, wrong answers from a model, the assistant's tools |
| Panel | every `onclick` has a function, escaping, no CDN, no browser dialogs, phone layout |
| Live demo | no real address, person or secret in it, the filters written for the browser, every page's links |
| Infrastructure | migrations, backup and restore, log redaction, the deploy workflow itself |
| These pages | every setting and permission is documented, every link and diagram works |

## Build the live demo

The demo on GitHub Pages is the panel itself, with answers recorded from the application
while an invented agency is in its database. [`demo/README.md`](../demo/README.md) has the
commands. Most changes reach it by themselves. Three kinds need a line in `demo/` too:

- **The panel asks the API for something new.** Add the address to `demo/questions.py`. The
  suite fails until you do, and names it.
- **A list gets a new filter or a new order.** Write the same rule in
  `demo/browser/answers.js`. The workflow asks the application and the demo the same
  questions, and publishes nothing while one answer differs.
- **A page gets a link that starts with `/`.** On Pages the site lives in a folder, so
  `demo/build.py` has to make the link relative. The suite fails until it does.

## Where a change belongs

| To | Start in | And check |
|---|---|---|
| Add a field to a listing | `app/models/property.py` | a [migration](#add-a-database-column), `PropertyBase` in `app/schemas/__init__.py`, `app/scraper/parsers.py`, `save_property` in `app/scraper/divar_scraper.py`, the listing window in `frontend/js/app.js` |
| Read a listing's page differently | `app/scraper/parsers.py` | `app/scraper/property_validator.py`, `tests/test_parsers.py` |
| Add a filter to a run | `ScrapingJobCreate` in `app/schemas/__init__.py` | `_launch_job` in `app/api/routes/scraper.py`, `start_scraping_job` in `app/scraper/divar_scraper.py`, the form in `frontend/index.html`. Saved schedules keep the whole form, so old ones must still load |
| Add an endpoint | the module of that area in `app/api/routes/` | the permission on its router in `app/api/routes/__init__.py`, a line in [api.md](api.md) |
| Add an area to the panel | `PERMISSIONS` in `app/auth/permissions.py` | its router, `SECTION_META` in `frontend/js/app.js`, the section in `frontend/index.html`, the [user guide](guide.fa.md) |
| Add a CRM table | `app/models/crm_models.py` | a migration, `app/api/routes/crm.py`, the exports |
| Change how customers are matched | `app/services/match_service.py` | `app/crm/match_engine.py`, `tests/test_match_engine.py` |
| Add an AI agent | `app/ai/` | [the checklist](ai-agents.md#adding-an-agent) |
| Add a background job | `lifespan` in `app/main.py` | cancel it in the same function's clean-up, and list it in [architecture.md](architecture.md#the-parts) |
| Add a setting | `app/config.py` | `.env.example`, [configuration.md](configuration.md), `k8s/04-backend.yaml` |
| Add a credential | [SECRETS.md](SECRETS.md#2-adding-a-new-secret) | its default stays empty |
| Change what a message says | `app/services/email_templates.py`, or the text in the panel's SMS and e-mail screens | the tests of that panel |
| Change the deployment | `k8s/` or `docker-compose.yml` | [operations.md](operations.md), `.github/workflows/deploy.yml` |

## Add a database column

A change to the schema is an Alembic revision, and the application applies it at the
next start. Create it with the Python environment from
[the tests](#run-the-tests): the container has no time zone database, and Alembic
needs one to date the file.

1. Change the model in `app/models/`. Until step 4, screens that read that table fail.
2. Create the revision against the local database. The number is the next free one, and
   Alembic writes the file from the difference between the models and the tables:

   ```bash
   export DATABASE_URL=postgresql+asyncpg://sorinflow:local-dev-only-pg@127.0.0.1:5433/divar_scraper_local
   alembic revision --autogenerate --rev-id 0011 -m "note where a lead came from"
   ```

3. Read what it wrote in `migrations/versions/`, and guard it. A database that was
   created from newer models may already have the column:

   ```python
   def upgrade() -> None:
       insp = sa.inspect(op.get_bind())
       if "source_note" not in {c["name"] for c in insp.get_columns("leads")}:
           op.add_column("leads", sa.Column("source_note", sa.String(80), nullable=True))
   ```

4. Restart the backend, which applies it, and let Alembic compare the two sides:

   ```bash
   docker compose -f docker-compose.local.yml restart backend
   ```

   ```bash
   alembic check
   ```

5. Point `DATABASE_URL` back at `sorinflow_test` before you run the tests.

Keep a revision small, and let it only add: every step gives up on a lock after five
seconds, and a rollback must still be able to read the table. Give a required column
a server default, because the old rows need a value. Leave the older steps in
`app/database.py` alone. They only bring databases from before Alembic up to the
baseline.

## Change a dependency

`requirements.txt` holds the packages by name, and the lock files hold every package
with its hash. Docker and CI install from the locks. Edit the `.txt` file, then
rebuild both locks with [uv](https://docs.astral.sh/uv/):

```bash
uv pip compile requirements.txt --universal --generate-hashes \
  --python-version 3.12 -o requirements.lock
```

```bash
uv pip compile requirements-dev.txt --universal --generate-hashes \
  --python-version 3.12 -o requirements-dev.lock
```

The version is the Python that both Dockerfiles install and CI runs the tests on.
Playwright is pinned to the version of the base image, and the browser's fingerprint is
measured against it, so those two move together.

## Conventions

**Python**

- Everything that waits is `async`. Routes take their session from a FastAPI
  dependency. A scrape opens its own.
- Routes raise `HTTPException` with a message a person can act on. A failed notice or
  a failed provider is logged, and the work that caused it goes on.
- Logs go through Loguru, whose filter in `app/log_redaction.py` hides phone numbers and
  secrets. A `print` goes around it.
- Use the fixed `+03:30` offset for Tehran, never `zoneinfo`. The image has no time
  zone database, and a test keeps it that way.
- Comments explain why. The code already says what.

**Panel**

- There is no build step. The browser gets the files as they are in `frontend/`.
- All scripts share one scope, so a name may exist only once. A test checks that.
- Anything that came from a person or from Divar goes through `esc()`, `html()`,
  `safeUrl()` or `safeTel()` before it reaches the page. The token is in
  `localStorage`, so a script in a listing's title would be a stolen account.
- No `alert`, `confirm` or `prompt`. Use `askInfo()`, `askConfirm()` and `askText()`.
- Nothing loads from a CDN. A new library goes into `frontend/vendor/`.
- After changing `style.css` or a script, raise the `?v=` stamp in
  `frontend/index.html`, so browsers that already have the old file ask again.
- Texts are Persian and the layout runs right to left. Phone numbers, prices and codes
  sit in an element with `dir="ltr"`.

**Tests**

- A fix comes with a test that fails without it. Undo the fix once and watch.
- Name the test after the behaviour, like
  `test_a_code_is_never_handed_to_another_account`.

## Counting it yourself

The numbers in the README come from the code. With the packages installed and the
variables above set, this prints them:

```bash
python - <<'EOF' 2>/dev/null
import re
from pathlib import Path
from app.main import app
from app.config import CITIES, CATEGORIES
from app.database import Base
from app.auth.permissions import PERMISSIONS

paths = app.openapi()["paths"]
verbs = {"get", "post", "put", "patch", "delete"}
main = Path("app/main.py").read_text(encoding="utf-8")
operations = sum(len(verbs & set(ops)) for ops in paths.values())
print("API operations ", operations, "on", len(paths), "paths")
print("Database tables", len(Base.metadata.tables))
print("Background jobs", len(re.findall(r"= asyncio\.create_task", main)))
print("Cities         ", len(CITIES))
print("Categories     ", len(CATEGORIES))
print("Permissions    ", len(PERMISSIONS))
EOF
```

And the tests:

```bash
pytest tests/ --collect-only -q 2>/dev/null | tail -1
```
