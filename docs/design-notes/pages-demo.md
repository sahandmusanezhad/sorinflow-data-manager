# The live demo on GitHub Pages

> **Design note.** Written before the demo was built. Where this page and the code
> disagree, the code is right. [How to run and change it](../../demo/README.md)

## Why

Somebody who finds this repository should be able to open the panel and click around in
it, without installing anything and without an account. There is no server behind the
project at the moment, and GitHub Pages can only hand out files. So the demo has to be
the real front end with something else answering its requests.

## What a visitor gets

- The landing page at the root. Its «ورود» button opens the panel, already signed in as
  the manager of an estate agency that does not exist.
- Every page and every window of the panel, in both themes, on a phone too. Searching,
  filtering, sorting and paging give the answers the real server would give.
- The customer portal, signed in as an invented customer.
- Saving, sending, deleting and exporting change nothing. The panel says so in its own
  message.
- A line at the top of each page: the data is invented, and here is the code.

## What it must never do

- **Reach a person.** The numbers are invented, but a number can belong to somebody. A
  link that would call, text or message one is stopped, and so are links to ads that do
  not exist.
- **Send anything anywhere.** No request leaves the visitor's browser except for the
  demo's own files.
- **Drift from the panel.** A demo that shows last year's screens is worse than none.
- **Change the application.** Nothing under `app/` or `frontend/` knows the demo exists.

## Approaches

| Approach | For | Against |
|---|---|---|
| A second, simplified front end with sample data in it | Small, quick to load | It would show something other than the project, and somebody would have to keep the two alike by hand |
| The whole back end in the browser, Python compiled to WebAssembly over SQLite | Even saving would work | The models are PostgreSQL's own, the first load is tens of megabytes, and half the code would need a stand-in |
| **The real front end, with answers recorded from the real back end** | What you see is the project itself. The build starts the application, so a change to either half reaches the demo by itself | Lists with filters cannot be recorded one by one, because there are too many combinations. Those few rules are written a second time, in JavaScript |

The third one was chosen. Its weak spot, the rules written twice, is covered by a check:
while recording, the build also asks the application more than four hundred filtered
questions, and before anything is published it asks the demo the same ones in a real
browser. One different answer stops the release.

## How it is made

```mermaid
flowchart LR
    seed["office.py<br/>an invented agency"] --> db[("PostgreSQL")]
    db --> app["the application,<br/>in process"]
    app --> rec["record.py<br/>every answer the<br/>panel can ask for"]
    fe["frontend/"] --> build["build.py"]
    rec --> build
    build --> site["_demo/site"]
    site --> check["check.py<br/>a real browser on<br/>every page"]
    check --> pages["GitHub Pages"]
```

`python -m demo` does all of it, on a developer's machine and in the workflow alike. The
workflow runs on every push to `main` and once a week, so the dates stay recent.

**Nothing recorded is committed.** The recording is made again each time. That is what
keeps it true, and it keeps large generated files out of the history.

## In the browser

One script loads before the panel's own and stands in for the server:

- `fetch` to `/api/…` is answered from the recorded files. A file is loaded the first time
  something in it is needed.
- Anything that would write gets a refusal with a sentence in it, in the shape the server
  uses for a refusal, so the panel shows it the way it shows any other.
- A question nobody recorded gets a 404 and is written down. The check fails on it, so a
  page added to the panel cannot quietly break the demo.
- The clock is moved to the moment of the recording and runs on from there. «امروز»,
  «۵ دقیقه پیش» and the calendar are right whenever the page is opened.
- Times are recorded as the wall clock in Tehran, without a zone. A visitor in Berlin sees
  a visit at 17:00 at 17:00.

## Decisions

- **Every address in the built site is relative.** The project's Pages address has the
  repository's name in it, and a fork's has another name. Relative links work in both, and
  on `localhost`.
- **Each text replacement in `build.py` must match exactly as often as it says.** A
  replacement that silently stops matching would publish a page with a dead button.
- **What only the outside world can say** (the SMS account's credit, whether Divar can be
  reached, the machine's memory) is written by hand in `outside.py`, at the one place where
  the application reads it. A test compares its fields with those of the real thing.
- **The AI search and the need parser are not imitated.** They need a model, and a faked
  answer would claim something the visitor did not see happen.
- **While Pages is switched off, the workflow still builds and checks the site**, and skips
  only the last step.
