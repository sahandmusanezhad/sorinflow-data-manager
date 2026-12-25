## What changes / چه چیزی تغییر می‌کند

<!-- One or two sentences. What is different after this is merged? -->

## Why / چرا

<!-- The problem this solves. If it fixes an issue, link it: Fixes #123 -->

## How it was verified / چطور بررسی شد

<!-- What you actually ran, and what it said. "Tests pass" is not evidence;
     "419 passed against Postgres, plus the portal sign-up by hand" is. -->

- [ ] `pytest tests/ -q` passes against PostgreSQL
- [ ] Checked by hand in a running app (`scripts/local_up.sh`)
- [ ] For non-trivial logic: a test that **fails without this change**
      (revert the fix, watch it go red — a test that passes either way proves nothing)

## Checks that keep production safe

<!-- Delete any line that genuinely does not apply. -->

- [ ] No credential in a tracked file, and no setting defaulted to a working one
      ([docs/SECRETS.md](https://github.com/sahandmusanezhad/sorinflow-data-manager/blob/main/docs/SECRETS.md))
- [ ] User-supplied data reaching `innerHTML` goes through `esc()`
- [ ] New dashboard routes are behind a permission in `app/api/routes/__init__.py`
- [ ] Any migration is small, additive and safe to replay on a database that already has the change
- [ ] Persian UI strings, RTL-safe layout, `dir="ltr"` for numbers and codes

## Anything reviewers should push back on

<!-- Shortcuts taken, assumptions made, parts you are unsure about.
     Say it here rather than hoping nobody notices. -->
