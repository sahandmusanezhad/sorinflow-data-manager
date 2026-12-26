<div align="center">

<a href="https://sahandmusanezhad.github.io/sorinflow-data-manager/">
<picture>
<source media="(prefers-color-scheme: dark)" srcset="docs/readme/hero-dark.webp">
<img src="docs/readme/hero-light.webp" width="100%" alt="SorinFlow. The real panel on a laptop and a phone, on a marble desk beside a signed sale contract, a pen and the keys of a home, with Tehran and the Milad Tower behind them. A light in the shape of the infinity sign glows above the laptop. The Persian line under the name reads: from a Divar ad to a contract.">
</picture>
</a>

# SorinFlow

**From a raw classified ad to a signed contract, in one Persian real-estate workspace.**

<a href="https://sahandmusanezhad.github.io/sorinflow-data-manager/"><img src="docs/readme/demo-en.webp" width="330" alt="Open the live demo"></a>

<sub>The real panel in your browser, with an invented agency's data. No password, nothing to install.<br>Go straight to <a href="https://sahandmusanezhad.github.io/sorinflow-data-manager/dashboard/">the staff panel</a> or <a href="https://sahandmusanezhad.github.io/sorinflow-data-manager/portal/">the customer portal</a>.</sub>

[![CI](https://github.com/sahandmusanezhad/sorinflow-data-manager/actions/workflows/ci.yml/badge.svg)](https://github.com/sahandmusanezhad/sorinflow-data-manager/actions/workflows/ci.yml)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-6366f1?style=flat-square&logo=python&logoColor=white)](docs/development.md)
[![FastAPI](https://img.shields.io/badge/FastAPI-async-6366f1?style=flat-square&logo=fastapi&logoColor=white)](docs/architecture.md)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-33%20tables-6366f1?style=flat-square&logo=postgresql&logoColor=white)](docs/architecture.md#data-model)
[![Playwright](https://img.shields.io/badge/Playwright-collection-6366f1?style=flat-square&logo=playwright&logoColor=white)](docs/architecture.md#from-a-scrape-to-a-lead)
[![License: MIT](https://img.shields.io/badge/license-MIT-a78bfa?style=flat-square)](LICENSE)

**[Tour](#a-tour)** · **[AI agents](#six-ai-agents-on-a-budget)** · **[How it works](#how-it-works)** · **[Run it](#run-it)** · **[Docs](docs/README.md)** · **[فارسی](README.fa.md)**

</div>

---

An estate agency's day starts with other people's ads. SorinFlow collects them
from [Divar](https://divar.ir), reads what the owners wrote, sets each price
beside its own neighbourhood, and finds the customer who asked for that home.
The consultant opens the panel to a list of calls worth making. When a call goes
well, the visit, the deal and its paperwork are already in the same place.

Look around in the [live demo](https://sahandmusanezhad.github.io/sorinflow-data-manager/) first. On your own machine the whole thing
starts with [one command](#run-it) and comes with sample data.

## One listing, start to finish

<picture>
<source media="(prefers-color-scheme: dark)" srcset="docs/readme/journey-dark.webp">
<img src="docs/readme/journey-light.webp" width="100%" alt="Six cards on one line of light. The first four show one and the same home, the fifth a phone with the call queue, the last a signed contract. 1, Collected: a scheduled run finds the ad at the hour you saved. 2, Read: an AI agent turns its messy text into facts such as floor 4 of 5, single-page deed, lift, parking, storage, open to a swap. 3, Priced: 232 million toman per square metre, set beside the 25 sale ads of the same district, whose middle is 239 million. 4, Matched: scored against what every customer has asked for, 99 percent for one of them. 5, Called: one tap per call, and the visit goes straight to the calendar. 6, Signed: the deal, its tasks and its reminders stay in one place.">
</picture>

## A tour

<a href="docs/readme/dashboard-dark.webp">
<picture>
<source media="(prefers-color-scheme: dark)" srcset="docs/readme/dashboard-dark.webp">
<img src="docs/readme/dashboard-light.webp" width="100%" alt="The dashboard: a greeting, then four lines of what is waiting today, then totals, a chart of listings by city and the trend of recent scrapes">
</picture>
</a>

<p align="center"><sub><b>The dashboard</b> opens with what is waiting: calls to make, matches nobody has looked at, prices that dropped and ads that came in today.</sub></p>

<table>
<tr>
<td width="50%"><a href="docs/readme/property-dark.webp"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/property-dark.webp"><img src="docs/readme/property-light.webp" alt="A listing's window: a large photo of the living room, the labels the photo agent gave it, the title and the basic facts"></picture></a></td>
<td width="50%"><a href="docs/readme/calls-dark.webp"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/calls-dark.webp"><img src="docs/readme/calls-light.webp" alt="The call queue: customers whose wish fits a new listing, each with a phone number, the reasons for the match and a score in percent"></picture></a></td>
</tr>
<tr>
<td align="center"><sub><b>A listing.</b> Its photos, what the vision agent saw in them, and every fact in one window.</sub></td>
<td align="center"><sub><b>Today's calls.</b> The customers whose wish fits a new ad, newest first, each with a score and the reasons for it.</sub></td>
</tr>
<tr>
<td><a href="docs/readme/calendar-dark.webp"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/calendar-dark.webp"><img src="docs/readme/calendar-light.webp" alt="A month in the Persian calendar, with visits, calls, contract meetings and tasks as coloured chips"></picture></a></td>
<td><a href="docs/readme/scraper-dark.webp"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/scraper-dark.webp"><img src="docs/readme/scraper-light.webp" alt="The scraper: a form for a new run, two saved schedules, and a table of runs with their progress"></picture></a></td>
</tr>
<tr>
<td align="center"><sub><b>The calendar</b> counts in the Persian year. Visits, contract meetings, tasks and reminders share it.</sub></td>
<td align="center"><sub><b>The scraper.</b> Saved runs fire at their own hour, and every run keeps a log of what it did.</sub></td>
</tr>
<tr>
<td><a href="docs/readme/filing-dark.webp"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/filing-dark.webp"><img src="docs/readme/filing-light.webp" alt="The filing room: cabinets, binders and folders on the right, listing cards on the left"></picture></a></td>
<td><a href="docs/readme/insights-dark.webp"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/insights-dark.webp"><img src="docs/readme/insights-light.webp" alt="Price insight: listings furthest below the middle of their district, with the percentage and the number of listings behind it"></picture></a></td>
</tr>
<tr>
<td align="center"><sub><b>The filing room.</b> Cabinet, binder, folder: the way the office already filed on paper, with drag and drop.</sub></td>
<td align="center"><sub><b>Below the area's price.</b> The gap is always shown next to the number of ads it rests on.</sub></td>
</tr>
<tr>
<td><a href="docs/readme/ai-dark.webp"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/ai-dark.webp"><img src="docs/readme/ai-light.webp" alt="The AI screen: connection, cost today and this month, and a card with a switch for each of the six agents"></picture></a></td>
<td><a href="docs/readme/forwarder-dark.webp"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/forwarder-dark.webp"><img src="docs/readme/forwarder-light.webp" alt="The SMS forwarder: a registered phone with two SIM cards, and a list of codes with how many seconds each took to arrive"></picture></a></td>
</tr>
<tr>
<td align="center"><sub><b>The AI screen.</b> What each agent cost today, and a switch for each one.</sub></td>
<td align="center"><sub><b>The SMS forwarder.</b> Login codes travel from an office phone to the waiting browser in seconds.</sub></td>
</tr>
</table>

<img src="docs/readme/phones.webp" width="100%" alt="Four phones side by side in front of Tehran at night, showing the dashboard, the call queue, a listing and the calendar">

<p align="center"><sub><b>The same panel on a phone.</b> It installs from the browser and opens on today's calls.</sub></p>

> [!NOTE]
> Every screen is the real application running on invented data. No real
> listing, person or phone number appears. The homes and the city are stock
> photos, and [their photographers are named here](docs/readme/README.md).

## Six AI agents on a budget

| Agent | Runs | What the office gets |
|---|---|---|
| **Listing reader** | every 2 minutes | The facts an owner only mentions in passing: deed type, floor, condition, what they would swap for, and red flags. Each one carries a confidence. |
| **Need parser** | on request | «یه واحد ۱۰۰ متری نوساز تا ۵ میلیارد، پارکینگ حتماً» becomes search criteria. It fills the form, and a person saves it. |
| **Meaning search** | every 3 minutes | Search in the customer's own words, and a flag on the same flat posted twice. |
| **Photo tagger** | every 5 minutes | Renovated or old, furnished or bare, a real photo or an agency's card. |
| **Match explainer** | when a match list opens | One Persian line on why a home fits. The ranking itself is plain code and needs no model. |
| **Office assistant** | in Telegram | Answers from six read-only tools. When none of them holds the answer, it says so. |

All six go through [one module](app/services/llm.py). It masks phone numbers and
e-mail addresses before any text leaves, writes the cost of every call to a
ledger, and stops the agents for the day at a spending limit you set. Each agent
has its own switch, and the office keeps working with all of them off.
[More about the agents](docs/ai-agents.md)

## How it works

```mermaid
flowchart LR
    divar["Divar"]
    phone["Office phone<br/>forwards SMS codes"]
    llm["Model gateway<br/>OpenAI-compatible"]
    subgraph app["SorinFlow, on one server"]
        scraper["Collection<br/>Playwright, parsers, validator"]
        agents["AI agents<br/>read, tag, embed, explain"]
        state[("PostgreSQL<br/>and Redis")]
        crm["CRM<br/>matches, calls, calendar, deals"]
        ops["Upkeep<br/>backups, digest, monitoring"]
    end
    staff["Staff panel<br/>Persian, installable"]
    portal["Customer portal"]
    out["Telegram, SMS, e-mail"]

    divar --> scraper
    phone --> scraper
    llm <--> agents
    scraper --> state
    agents <--> state
    state <--> crm
    state --> ops
    crm --> staff
    crm <--> portal
    ops --> out
```

One Python process serves the API and the pages, runs the browser, and keeps
sixteen background jobs going. That keeps a small office on one modest server,
and it has a price: running scrapes live in memory, so there is one replica and a
restart interrupts them. [The architecture page](docs/architecture.md) follows a
request, a scrape and a sign-up through the code.

## Details worth a look

| Decision | Code | Test |
|---|---|---|
| **A price verdict needs evidence.** With fewer than eight comparable ads in a district, the panel says it cannot judge. | [`valuation.py`](app/services/valuation.py) | [`test_valuation.py`](tests/test_valuation.py) |
| **Phone numbers stay home.** They are masked before a model sees the text, and in the logs, Persian digits included. | [`llm.py`](app/services/llm.py), [`log_redaction.py`](app/log_redaction.py) | [`test_ai_core.py`](tests/test_ai_core.py), [`test_log_redaction.py`](tests/test_log_redaction.py) |
| **A code reaches the browser that asked for it.** Two accounts can wait at once, and a phone answers only for its owner's accounts. | [`otp_store.py`](app/scraper/otp_store.py), [`forwarder.py`](app/services/forwarder.py) | [`test_otp_inbound.py`](tests/test_otp_inbound.py), [`test_forwarder_devices.py`](tests/test_forwarder_devices.py) |
| **Logins hold under pressure.** Guesses count per account and per address, a one-time code works once, and an unknown name takes as long as a known one. | [`verification.py`](app/services/verification.py) | [`test_login_hardening.py`](tests/test_login_hardening.py) |
| **Backups are proven by restoring them.** The full bundle is encrypted, split for Telegram, put back together and loaded into an empty database, all inside a test. | [`dr_backup.sh`](scripts/dr_backup.sh) | [`test_dr_roundtrip.py`](tests/test_dr_roundtrip.py) |
| **A migration never hangs a release.** Every step gives up on a lock after five seconds, and CI compares the models with a real PostgreSQL schema. | [`database.py`](app/database.py) | [`test_pg_migration.py`](tests/test_pg_migration.py) |
| **The panel depends on no CDN.** Fonts, icons and libraries come from its own server, and the service worker never caches an API answer. | [`sw.js`](frontend/sw.js) | [`test_phones_and_cdn.py`](tests/test_phones_and_cdn.py), [`test_pwa.py`](tests/test_pwa.py) |

## In numbers

<table align="center">
<tr>
<td align="center" width="25%"><h3>299</h3><sub>API operations</sub></td>
<td align="center" width="25%"><h3>3,600+</h3><sub>automated tests</sub></td>
<td align="center" width="25%"><h3>33</h3><sub>database tables</sub></td>
<td align="center" width="25%"><h3>16</h3><sub>background jobs</sub></td>
</tr>
<tr>
<td align="center"><h3>174</h3><sub>cities</sub></td>
<td align="center"><h3>17</h3><sub>listing categories</sub></td>
<td align="center"><h3>12</h3><sub>separate permissions</sub></td>
<td align="center"><h3>0</h3><sub>frontend build steps</sub></td>
</tr>
</table>

<p align="center"><sub>Counted from the code, and checked by <a href="tests/test_docs.py">a test</a>. <a href="docs/development.md#counting-it-yourself">Count them yourself</a></sub></p>

## Run it

You need Git and [Docker](https://docs.docker.com/get-docker/) with Compose v2.

```bash
git clone https://github.com/sahandmusanezhad/sorinflow-data-manager.git
cd sorinflow-data-manager
scripts/local_up.sh
```

The script builds the stack, starts it and fills it with invented listings,
customers and finished runs. The first build downloads a browser image of about
2.7 GB, so give it time. Later starts take about a minute.

Open <http://localhost:8000/dashboard/> and sign in. Every sample account has the
password `local-pass-1234`.

| Sign in as | Who that is |
|---|---|
| `owner` | the agency's owner, who sees everything and manages the staff |
| `manager1` | an employee with every area open |
| `agent1`, `agent2` | employees with listings, CRM and statistics only |
| `root` | the developer |

The API is documented live at <http://localhost:8000/api/docs>. To stop the stack:

```bash
docker compose -f docker-compose.local.yml down
```

Add `-v` to delete the sample data as well. The ports listen on your own machine
only, and the sample stack never contacts Divar on its own.
[Running it for a real office](docs/operations.md) is a separate page.

## Where things are

```text
app/
  api/routes/    one module per area of the panel
  scraper/       collection, parsing, validation
  crm/           call queue, matching, price watch, morning digest
  ai/            the agents
  services/      model gateway, valuation, backups, SMS, e-mail, monitoring
  auth/          tokens, roles, permissions
  models/        database tables
frontend/        staff panel, customer portal, landing page: HTML, CSS and JS as served
migrations/      Alembic revisions
demo/            the live demo: the same panel, without a server behind it
tests/           pytest, run against a real PostgreSQL in CI
k8s/ nginx/      running it on a server
deploy/          a relay for servers that cannot reach Telegram
scripts/         sample stack, server set-up, backup and restore
docs/            everything below
```

## Documentation

| Page | Read it to |
|---|---|
| [Architecture](docs/architecture.md) | follow a request, a scrape and a sign-up through the code |
| [AI agents](docs/ai-agents.md) | see what each agent reads, writes and costs |
| [API](docs/api.md) | find an endpoint, get a token, start a run |
| [Configuration](docs/configuration.md) | look up a setting |
| [Development](docs/development.md) | run the tests and find where a change belongs |
| [Operations](docs/operations.md) | deploy it, back it up, bring it back |
| [SMS forwarder](docs/sms-forwarder.md) | connect an office phone |
| [Secrets](docs/SECRETS.md) | store and rotate credentials |

In Persian: [the project's page](README.fa.md) · [the panel's user guide](docs/guide.fa.md) · [installation](docs/install.fa.md) · [disaster recovery](docs/DR.fa.md)

## Responsible use

SorinFlow signs in to Divar with accounts you own and confirm yourself. Classified
ads carry real names and phone numbers. Before you point it at the live site, read
Divar's terms and the privacy rules that apply to you, collect only what your
office needs, and keep the database, the backups and the `data/` folder private.

## Contributing and security

[CONTRIBUTING.md](CONTRIBUTING.md) covers the workflow. Please report a
vulnerability [privately](SECURITY.md), never in a public issue.

## Credits and licence

SorinFlow was built by a small team at Tecso as the system behind sorinflow.com.
[Sahand Musanezhad](https://github.com/sahandmusanezhad), one of its developers,
maintains this repository. It holds a cleaned copy of the code, without the old
history.

Released under the [MIT License](LICENSE), copyright Tecso-Dev. The panel is set
in Estedad and ships Bootstrap, Bootstrap Icons, Chart.js, jQuery, Lottie,
persian-date, persian-datepicker and QRCode.js from its own server.
