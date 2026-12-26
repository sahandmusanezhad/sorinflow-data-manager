# API

Everything the panel does goes through this API. A running copy documents itself:

| Address | What it is |
|---|---|
| `/api/docs` | Swagger UI, where you can try a call |
| `/api/redoc` | the same, easier to read |
| `/api/openapi.json` | the machine-readable description |

This page covers what those pages do not say: how to sign in, which permission an
area needs, and what an error means. The examples use the sample stack from the
[README](../README.md#run-it), so you can paste them as they are.

- [Sign in](#sign-in)
- [Try it](#try-it)
- [Areas and permissions](#areas-and-permissions)
- [Errors](#errors)
- [Limits](#limits)
- [Addresses without a login](#addresses-without-a-login)

## Sign in

The login endpoint takes a form, not JSON. The user name may also be the account's
e-mail address.

```bash
curl -s -X POST http://localhost:8000/api/users/token \
  -d "username=owner" -d "password=local-pass-1234"
```

Keep the token in a variable for the examples below:

```bash
TOKEN=$(curl -s -X POST http://localhost:8000/api/users/token \
  -d "username=owner" -d "password=local-pass-1234" \
  | python3 -c 'import json, sys; print(json.load(sys.stdin)["access_token"])')
```

A token lasts 24 hours. Send it as `Authorization: Bearer …`.

**Accounts with a second factor get no token yet.** The answer says which step comes
next, with a short-lived session:

| The answer has | Send | To |
|---|---|---|
| `requires_totp: true` | `{"totp_session": "…", "code": "123456"}` | `POST /api/users/token/verify-totp` |
| `requires_email_code: true` | `{"email_session": "…", "code": "12345"}` | `POST /api/users/token/verify-email` |

That session opens nothing else. Every other endpoint refuses it.

There are three kinds of login in this project, and they are easy to mix up:

| Login | Who | Endpoints |
|---|---|---|
| Panel | the office's staff | `/api/users/token` |
| Portal | visitors who signed up | `/api/public/auth/…` |
| Divar | the browser that collects ads, with a Divar account of yours | `/api/auth/login`, `/api/auth/verify` |

## Try it

**Find listings.** City and category are the Persian names shown in the panel:

```bash
curl -s -G http://localhost:8000/api/properties \
  -H "Authorization: Bearer $TOKEN" \
  --data-urlencode "city=تهران" -d listing_type=buy -d min_area=100 -d size=5
```

The answer has `items`, `total`, `page`, `size` and `pages`. `search` takes a word, the
code of a listing or a phone number.

**See today's calls**, and write down how one went:

```bash
curl -s http://localhost:8000/api/crm/calls/today -H "Authorization: Bearer $TOKEN"
```

```bash
curl -s -X POST http://localhost:8000/api/crm/leads/1/call \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"outcome": "no_answer"}'
```

The outcome decides when that person comes back to the queue. The seven outcomes are
`answered`, `no_answer`, `busy`, `callback` (needs `callback_at`), `visit` (with
`visit_at` it also creates a calendar entry), `not_interested` and `wrong_number`.

**See who fits a new listing:**

```bash
curl -s "http://localhost:8000/api/crm/matches?limit=5" -H "Authorization: Bearer $TOKEN"
```

Each match has a `score` and the `reasons` behind it, in Persian.

**Take the list to Excel**, with the same filters:

```bash
curl -s -G http://localhost:8000/api/properties/export/excel \
  -H "Authorization: Bearer $TOKEN" --data-urlencode "city=تهران" -o listings.xlsx
```

**Start a run.** This one opens Divar, so it needs a Divar account you have
connected in the panel. City and category are slugs here. `GET /api/scraper/cities`
and `GET /api/scraper/categories` list them.

```bash
curl -s -X POST http://localhost:8000/api/scraper/start \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"city": "tehran", "category": "buy-apartment", "max_items": 20, "min_area": 80}'
```

The answer has a `job_id`. Follow the run with it:

| Request | What it tells you |
|---|---|
| `GET /api/scraper/jobs/{id}` | progress and counts |
| `GET /api/scraper/jobs/{id}/events` | the run's own story, step by step |
| `GET /api/scraper/jobs/{id}/skipped` | every ad it passed over, and why |
| `POST /api/scraper/jobs/{id}/cancel` | stop it |
| `POST /api/scraper/jobs/{id}/resume` | continue one that stopped |

## Areas and permissions

`root` and `super_admin` may use everything. An employee needs the permission in the
second column. The list is in
[`permissions.py`](../app/auth/permissions.py), and
[`routes/__init__.py`](../app/api/routes/__init__.py) attaches it.

| Prefix | Permission | Operations | What is there |
|---|---|---:|---|
| `/api/properties` | `properties` | 13 | search, details, edits, export |
| `/api/scraper` | `scraper` | 29 | runs, schedules, run logs, codes that a run waits for |
| `/api/auth` | `divar_auth` | 12 | the Divar accounts and their sessions |
| `/api/forwarder` | `forwarder` | 8 | the office phones that pass codes on |
| `/api/proxies` | `proxies` | 12 | the proxy list and its tests |
| `/api/crm` | `crm` | 80 | leads, calls, matches, price drops, customers, contacts, deals, tasks, notes, reminders, calendar, performance |
| `/api/filing` | `filing` | 14 | cabinets, binders, folders and the files in them |
| `/api/stats` | `stats` | 6 | dashboard figures and trends |
| `/api/monitoring` | `monitoring` | 7 | health, live logs, errors from people's browsers |
| `/api/gcp` | `monitoring` | 3 | the optional Google Cloud export |
| `/api/sms` | `sms` | 12 | SMS settings, sending, delivery reports |
| `/api/email` | `email` | 13 | e-mail settings, templates, sending |
| `/api/portal` | `portal` for the staff screens | 10 | what customers ask for, and requests for a staff account |
| `/api/users` | signed in; staff management needs `super_admin` | 32 | login, profile, second factor, staff |
| `/api/backup` | `super_admin` | 11 | backups, their delivery, the morning digest |
| `/api/ai` | `super_admin` | 24 | the agents. Search by meaning and the need parser need `crm` |
| `/api/maintenance` | `super_admin` to change it | 2 | closing the site for an update |
| `/api/public/auth` | none | 5 | the portal's sign-up, closed until `PUBLIC_AUTH_ENABLED` is set |
| `/api/public` | none | 2 | the landing page's figures, and reports of browser errors |

With `/`, `/health`, `/ready` and `/api/info` that makes 299 operations.

## Errors

An error is JSON with a `detail` field, usually a Persian sentence made to be shown
to the user:

```json
{"detail": "دسترسی «اسکرپر» برای حساب شما فعال نیست"}
```

| Code | What it means here |
|---|---|
| 400 | the request makes no sense: an unknown city, a callback without a time |
| 401 | no token, an expired one, or a login that still needs its second step |
| 403 | signed in, but this area is not yours. If `detail` is an object with the code `phone_unverified`, the account has to confirm its phone number first |
| 404 | not found, or a feature that is switched off, such as `/metrics` |
| 409 | the thing exists but cannot be used now, such as a Divar number that is switched off |
| 422 | a field is missing or has the wrong type. `detail` lists each one |
| 429 | too many attempts, or three runs are already active |
| 500 | a bug. The answer has a `ref` that is also in the log |
| 503 | closed for maintenance, or a provider such as SMS is not set up |

## Limits

| What | Limit |
|---|---|
| Login attempts | 10 for an account and 20 for an address, every 15 minutes |
| Portal sign-ups | 5 an hour from one address |
| Codes by SMS | `AUTH_SMS_DAILY_CAP` a day for the whole site, 200 by default |
| Active runs | 3 at a time |
| Page size of a listing search | 100 |

A login over the limit is answered with 429 and a `Retry-After` header.

## Addresses without a login

| Address | Answers |
|---|---|
| `GET /health` | the process is up |
| `GET /ready` | PostgreSQL and Redis answer too, otherwise 503 |
| `GET /api/info` | name, version and the main addresses |
| `GET /api/public/stats` | the landing page's figures |
| `POST /api/scraper/otp-inbound`, `POST /api/scraper/forwarder-heartbeat` | the office phones. They sign each message instead, see [SMS forwarder](sms-forwarder.md) |
| `GET /metrics` | Prometheus text, for whoever sends `METRICS_TOKEN` in `X-Metrics-Token` |

`API_KEY` is an optional extra gate for calls that carry no bearer token. When it is
set, such a call needs it in `X-API-Key`. It never replaces a login.
