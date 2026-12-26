# The live demo

The whole panel as a folder of plain files. The pages are the real ones from `frontend/`,
and the answers behind them were recorded from the real application, with an invented
estate agency in its database.
[Why it is made this way](../docs/design-notes/pages-demo.md)

## Build it

You need the local stack and the Python packages from
[Development](../docs/development.md#run-the-tests). The demo wants a database whose name
ends in `_demo`, because it empties it, and a Redis database with nothing in it:

```bash
docker compose -f docker-compose.local.yml exec db createdb -U sorinflow sorinflow_demo
```

```bash
export DATABASE_URL=postgresql+asyncpg://sorinflow:local-dev-only-pg@127.0.0.1:5433/sorinflow_demo
export REDIS_URL=redis://:local-dev-only-redis@127.0.0.1:6380/15
python -m demo --fresh
```

In about a minute the site is in `_demo/site`. Any web server will do:

```bash
python -m http.server 8080 --directory _demo/site
```

## Check it

```bash
CHROME=/usr/bin/google-chrome python -m demo.check
```

This opens every page in a real browser, at a desk and on a phone, and puts more than four
hundred filtered, sorted and paged questions to the demo. Each answer has to be the one the
application gave. Without `CHROME` it uses Playwright's own browser.

## Change something

| You changed | Then |
|---|---|
| A style or a script in `frontend/`, or anything in `browser/` | `python -m demo --only-site` takes a second |
| A page in `frontend/`, or something the panel gets from the application | `python -m demo --fresh` |
| The agency: people, listings, a day's work | [`office.py`](office.py), then `--fresh` |
| The panel asks for a new address | add it to [`questions.py`](questions.py); `tests/test_demo_site.py` names the ones that are missing |
| A filter or an order in the application | the same rule in [`browser/answers.js`](browser/answers.js); the check compares the two |
| A link or a text that [`build.py`](build.py) replaces | the build stops and says which one it can no longer find |

## Publish it

[`pages.yml`](../.github/workflows/pages.yml) builds, checks and publishes the demo on every
push to `main` and once a week. It has to be switched on once, in **Settings → Pages →
Source → GitHub Actions**. A fork gets its own demo in the same way, at its own address.

## What it cannot do

- It saves nothing. A button that would save, send or delete says so instead.
- It calls nobody. The phone numbers are invented, but one may belong to somebody, so
  links that would call, text or write to a person are stopped, and so are links to ads.
- The assistant, and the button that reads a customer's wish out of a sentence, need a
  language model. They answer that this is a demo.
