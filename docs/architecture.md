# Architecture

SorinFlow is one FastAPI process with a PostgreSQL database and a Redis cache
beside it. This page follows a request, a scrape and a sign-up through the code,
then covers the data, the roles and the rules the parts keep between them.

- [The parts](#the-parts)
- [A request's path](#a-requests-path)
- [From a scrape to a lead](#from-a-scrape-to-a-lead)
- [Sign-up and verification](#sign-up-and-verification)
- [Data model](#data-model)
- [Roles and permissions](#roles-and-permissions)
- [Schema changes](#schema-changes)
- [What lives in memory](#what-lives-in-memory)
- [Who may import whom](#who-may-import-whom)

## The parts

| Part | Where | What it does |
|---|---|---|
| API | [`app/api/routes/`](../app/api/routes/__init__.py) | 299 operations on 248 paths. Each panel area has its own router and its own permission. |
| Collection | [`app/scraper/`](../app/scraper) | Drives Chromium with Playwright, reads the listing, checks it, saves it. |
| CRM | [`app/crm/`](../app/crm) | Makes a lead from every new listing, matches listings to customers, runs the call queue, watches prices, writes the morning digest. |
| AI agents | [`app/ai/`](../app/ai) | Read, tag, embed and answer. See [AI agents](ai-agents.md). |
| Services | [`app/services/`](../app/services) | Everything shared: the model gateway, valuation, backups, SMS, e-mail, verification codes, monitoring. |
| Accounts | [`app/auth/`](../app/auth) | Tokens, roles and permissions. |
| Data | [`app/models/`](../app/models), [`migrations/`](../migrations) | 33 tables. |
| Pages | [`frontend/`](../frontend) | Three separate documents, served as they are written: the staff panel, the customer portal and the landing page. |

Sixteen background jobs start with the application, in `lifespan` in
[`app/main.py`](../app/main.py):

| Job | How often it looks |
|---|---|
| Reminders, and SMS notes before a visit | every minute |
| Nightly database snapshot | once a day |
| Leases that ran out come back as fresh files | every 6 hours |
| Are the Divar sessions still alive | `DIVAR_SESSION_CHECK_MINUTES` |
| Do the proxies still answer | `PROXY_REFRESH_HOURS` |
| Has an office phone gone quiet | `FORWARDER_WATCH_MINUTES` |
| A fresh copy of the office's own forwarder app | `APK_MIRROR_HOURS`, if it has one |
| Saved scrapes whose hour has come | every minute |
| New listings against every customer | every 5 minutes |
| Prices that came down | every 5 minutes |
| The morning digest | at `DIGEST_HOUR` |
| Listing reader, embeddings, photo tagger | every 2, 3 and 5 minutes |
| The Telegram assistant | waits for messages |
| Google Cloud export | off unless `GCP_ENABLED` is set |

## A request's path

Starlette runs the middleware that was added last first, so the order below is
the reverse of the order in [`app/main.py`](../app/main.py).

```mermaid
flowchart TD
    B["Browser or script"] --> GZ["Compression"]
    GZ --> MET["Metrics<br/>counts and times the request"]
    MET -->|"path is /metrics"| MT["Prometheus text<br/>needs METRICS_TOKEN"]
    MET --> LOG["Request log<br/>and the panel's cache headers"]
    LOG --> KEY["API key check<br/>only for calls with no bearer token"]
    KEY -->|"no key"| K401["401"]
    KEY --> MNT["Maintenance check"]
    MNT -->|"site closed"| M503["503 with Retry-After"]
    MNT --> RT["Router under /api"]
    RT --> PERM["Permission of that area<br/>require_permission"]
    PERM -->|"visitor, or not allowed"| P403["403"]
    PERM --> H["Route handler"]
    H --> SV["Services"]
    H --> DB[("PostgreSQL")]
    SV --> DB
    SV --> RD[("Redis")]
```

Three things are worth knowing before changing this chain.

- **The permission sits on the router.** A handler that looks unguarded usually is
  not. Look at [`app/api/routes/__init__.py`](../app/api/routes/__init__.py) first.
- **`API_KEY` is an outer gate for calls without a login.** Any `Authorization:
  Bearer` header passes it, and the token is then judged by the router.
- **`/metrics` is answered inside the middleware.** Without `METRICS_TOKEN` it
  returns 404, as if it did not exist.

## From a scrape to a lead

```mermaid
flowchart TD
    A["Somebody presses start,<br/>or a saved run is due"] --> L["_launch_job<br/>checks city and account,<br/>and the limit of 3 runs"]
    L --> J[("scraping_jobs<br/>the run and its settings")]
    L --> T["A task in the same process"]
    T --> S["Sign in to Divar<br/>with the owner's account"]
    S -->|"a code is needed"| O["Ask the panel, or take it<br/>from the office phone"]
    O --> S
    S --> C["Collect the list of ads"]
    C --> F{"Passes the<br/>filters?"}
    F -->|"no"| K[("skipped_listings<br/>with the reason")]
    F -->|"yes"| P["Read and check the page<br/>parsers.py<br/>property_validator.py"]
    P --> D[("properties")]
    D --> LD["process_new_property<br/>app/crm/pipeline.py"]
    LD --> Q[("leads")]
    LD --> N["Telegram or e-mail notice"]
```

- **A run belongs to a person.** It uses that person's own Divar accounts, and a
  schedule fires as its owner. Nobody can start a run on somebody else's number,
  the root account included.
- **A run explains itself.** `scraping_logs` keeps its story, and the panel reads
  it from `GET /api/scraper/jobs/{id}/events`. The events are written in a
  separate session, so a logging error can never undo saved listings.
- **A notice that fails never fails the scrape.** The CRM step catches its own
  errors.
- **The pace is a setting.** `SCRAPER_DELAY_MIN` and `SCRAPER_DELAY_MAX` feed
  `StealthConfig.__post_init__` in
  [`stealth.py`](../app/scraper/stealth.py). The defaults are 2 and 5 seconds.
  Leave them slow.

After a listing is saved, the background jobs take over: the reader extracts its
facts, the match engine scores it against every customer, and anything that fits
appears in the call queue.

## Sign-up and verification

The customer portal is off until `PUBLIC_AUTH_ENABLED` is set. A visitor gives a
phone number and an e-mail address, and proves one of them with a code.

```mermaid
sequenceDiagram
    participant V as Visitor
    participant A as public_auth.py
    participant C as verification.py
    participant R as Redis
    participant D as PostgreSQL

    V->>A: register
    A->>C: hourly budget left?
    A->>D: save, role visitor
    A->>C: issue a code
    C->>R: code, channel, expiry
    C-->>V: the code, by SMS or e-mail
    A-->>V: which channel was used
    V->>A: verify
    A->>C: is it right?
    C-->>A: yes, by this channel
    A->>D: mark that channel
    A-->>V: a visitor's token
```

Only the channel that carried the code is marked. A code read from an inbox proves
the address and says nothing about the phone, so `phone_verified` and
`email_verified` are two columns. The SMS audience is built from the first one.

Staff never sign in here. The portal refuses their accounts, because this door
would skip their second factor.

## Data model

A listing, and what it leads to:

```mermaid
erDiagram
    cities |o--o{ properties : "contains"
    categories |o--o{ properties : "classifies"
    crm_binders |o--o{ properties : "files"
    crm_cabinets ||--o{ crm_binders : "holds"
    properties ||--o{ leads : "becomes"
    properties ||--o{ crm_price_alerts : "got cheaper"
    properties ||--o{ crm_customer_matches : "fits"
    crm_customers ||--o{ crm_customer_matches : "wants"
```

A deal, and the work around it:

```mermaid
erDiagram
    properties |o--o{ crm_deals : "sold in"
    crm_contacts |o--o{ crm_deals : "buyer or seller"
    crm_deals |o--o{ crm_tasks : "needs"
    crm_deals |o--o{ crm_notes : "has"
    crm_deals |o--o{ crm_reminders : "has"
    crm_deals |o--o{ crm_calendar_events : "meets at"
```

A person, and what is theirs:

```mermaid
erDiagram
    users |o--o{ cookies : "owns"
    users ||--o{ scrape_schedules : "saves"
    users ||--o{ forwarder_devices : "registers"
    users ||--o{ portal_property_requests : "asks for"
```

A run, and what it leaves behind:

```mermaid
erDiagram
    scraping_jobs |o--o{ scraping_logs : "tells"
    scraping_jobs |o--o{ skipped_listings : "passed over"
```

`properties` is the wide one, with 82 columns: what Divar said, what the reader
found in the text (`ai_facts`), what the photos show (`ai_photo_tags`), the text as
a vector (`ai_embedding`) and the price trail. Facts from the text never replace a
scraped field. `effective()` in
[`listing_reader.py`](../app/ai/listing_reader.py) uses them to fill gaps.

## Roles and permissions

| Role | Who it is |
|---|---|
| `root` | The developer. Created from `ROOT_PASSWORD` at start-up, never from the panel. |
| `super_admin` | The agency's owner. Manages staff, permissions and requests. Cannot make a root. |
| `admin` | An employee. Reaches only the areas ticked for them. |
| `visitor` | A public sign-up. Sees the portal and nothing else. |

`root` and `super_admin` pass every permission check. An `admin` is held to a list
with twelve possible entries, defined in
[`permissions.py`](../app/auth/permissions.py): `properties`, `scraper`, `crm`,
`filing`, `divar_auth`, `forwarder`, `proxies`, `stats`, `portal`, `monitoring`,
`sms` and `email`.

The server enforces the list at the router. The panel builds its menu from the same
list, through `/api/users/me`, so the menu and the API agree.

## Schema changes

The application brings its database up to date when it starts, in `init_db()` in
[`database.py`](../app/database.py):

1. A new database is created from the models and stamped with the latest revision.
2. An older one is first brought to a baseline by a fixed list of steps, then
   upgraded by Alembic.
3. Every step gives up on a lock after 5 seconds, so a start never waits on another
   copy of the application.
4. The start stops if the `users` table is only half migrated. That is the one
   failure that would break every login.

A new change is an Alembic revision in [`migrations/versions/`](../migrations/versions).
[Development](development.md#add-a-database-column) has the steps, and
[`test_pg_migration.py`](../tests/test_pg_migration.py) fails when the models and
the schema drift apart.

## What lives in memory

Running scrapes, Divar sign-ins that wait for a code, and the store of pending codes
live in the process. Three consequences follow:

- **One replica.** Two copies would not know about each other's runs. The Kubernetes
  manifest uses the `Recreate` strategy for this reason.
- **A restart interrupts a run.** At the next start `_release_orphaned_jobs` marks
  it as failed and says why, and the panel offers to continue it.
- **Redis is a cache and a counter.** It holds codes, limits and cached statistics,
  and no job queue.

When Redis is down, the login limits let people through and log a warning. A cache
failure should not lock an office out of its own panel.

## Who may import whom

| Package | Rests on |
|---|---|
| `app/api/routes/` | everything below |
| `app/crm/`, `app/scraper/`, `app/ai/` | services, models, config |
| `app/services/` | models, config |
| `app/auth/` | models, config |
| `app/models/` | the database base class |

Where a lower package needs a higher one, the import sits inside the function that
uses it. The scheduler calls `_launch_job` that way, and the scraper reaches
`process_new_property` that way. Keep it so: an import at the top of the file can
close a circle and stop the application at start-up. The one exception is
[`match_service.py`](../app/services/match_service.py), which takes `effective()`
from the listing reader at the top.

The three pages share no JavaScript. The panel and the portal use different token
names, so a visitor's token can never be picked up by the panel. Each drops its token
only when the server answers with a 401. Whatever else comes back, from nothing at all
to the 502 of a proxy, is no answer: the page says so and asks again until it gets one.
