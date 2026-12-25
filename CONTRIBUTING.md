# Contributing — مشارکت در توسعه

Thank you for looking into it. This page is about proposing a change. How the code
is laid out, and which file a change belongs in, is on the
[development page](docs/development.md).

## From an idea to a pull request

1. For anything larger than a fix, open an issue first, so nobody builds
   something that will not be merged.
2. Fork the repository, branch from `main`, and start the sample stack with
   `scripts/local_up.sh`. It fills itself with invented data and never contacts
   Divar on its own.
3. Make the change, with a test beside it.
4. Run the suite against PostgreSQL:
   [how to run the tests](docs/development.md#run-the-tests).
5. Open the pull request. The template asks what you changed, why, and what you
   ran. CI runs the same tests again.

Pushing to `main` deploys nothing. A release is
[started by hand](docs/operations.md#deploys-from-github), and nothing reaches the
registry unless the tests pass.

## What good work looks like here

- **Fix the cause, not the symptom.** If a guard is missing in one caller, check
  every sibling caller before patching the one in the ticket.
- **Leave a runnable check behind.** Non-trivial logic (a branch, a parser, a
  money path, anything touching sign-in) gets a test that fails if the logic
  breaks. A test that passes whether or not the fix is present proves nothing:
  revert your fix and watch it fail before you trust it.
- **Comment the *why*, not the *what*.** The code says what it does. Explain the
  constraint that made it look like this, especially where it looks odd.
- **Match the surrounding code.** Naming, structure, comment density.
- **The UI is Persian and right to left.** New strings are Persian. Use logical
  CSS properties, and keep phone numbers, money and codes in `dir="ltr"` islands.

## Things that must not slip through

- **No credential in a tracked file.** Use invented values in tests, and phone
  numbers such as `09120000001`. [Where secrets belong](docs/SECRETS.md)
- **No setting that defaults to a working credential.** An unset value must fail
  loudly, not quietly connect.
- **No user-supplied text in `innerHTML` without `esc()`.** The token lives in
  `localStorage`, so stored XSS is account takeover.
- **No dashboard route without a permission** in `app/api/routes/__init__.py`. A
  route mounted without one is open to any signed-in account, a portal customer
  included.
- **No large or destructive migration.** The application applies revisions at
  every start, with a five-second limit on locks. Keep each one small, additive
  and safe on a database that already has the change.
  [Add a database column](docs/development.md#add-a-database-column) walks through
  one.

## Commits

Start the subject with `feat:`, `fix:`, `perf:`, `docs:` or `ci:`, and use the body to
explain *why*. Persian in the subject is fine and normal here.

Write the body for whoever is reading it at 3am during an incident: what was
broken, what changes, and what you checked. "Fixed bug" tells them nothing.

By taking part you agree to the [code of conduct](CODE_OF_CONDUCT.md). Report a
vulnerability [privately](SECURITY.md), never in an issue.
