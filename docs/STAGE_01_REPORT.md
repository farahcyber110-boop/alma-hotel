# Stage 01 report: foundation

- **Date:** 2026-12-28. **Implemented by:** Claude Sonnet 5.6 in Claude Code.
- **Gate:** the independent GPT static review is complete and its findings are fixed. **Approved by the owner on 2026-12-28** and committed locally.

## Checklist

- [x] `git init`, `.gitignore`, `.env.example`; `.env` ignored
- [x] Django modular monolith: core, accounts, rooms, offers, bookings, payments
- [x] PostgreSQL only; custom User with case-insensitive unique email before the first migration
- [x] Models, constraints and indexes from the stage 00 plan, including `btree_gist` and the booking exclusion constraint
- [x] English default, Arabic right-to-left, cookie-based switch
- [x] Compiled Tailwind with design tokens, self-hosted fonts and icons, htmx and Alpine
- [x] Guest shell, error pages, admin branding
- [x] `seed_demo`: 3 room types, 19 rooms, 3 offers, 8 amenities, hotel profile; no bookings
- [x] Dependency gate and exact pins (`requirements.lock`, `package-lock.json`)
- [x] Owner approved the visual check of `output/arabic_sample.pdf` (text extraction limitation kept for later)
- [x] Independent GPT static review of `output/STAGE_01_REVIEW.zip`; 1 P1 and 4 P2 fixed
- [x] Owner approval (2026-12-28)
- [x] Initial local commit `76cf604ce52555926946c165d85af2fc1e3a60e2` (not pushed)

## Independent GPT static review (2026-12-28)

A static review of the sanitized ZIP, run by the owner. It included a successful syntax parse of 55 Python files. It did **not** run PostgreSQL, browser or application tests. It reported no observed P0, one P1 and four P2 findings. All five were checked against the code and accepted.

| # | Finding | Validation | Fix |
|---|---|---|---|
| P1 | Group administration was not superuser-only | Reproduced: two new tests failed, so staff with group permissions could open and change groups | `Group` is re-registered with the same superuser-only mixin as `User` |
| P2 | Console email fallback in production | Reproduced by test | Console only with `DEBUG=True`; otherwise without SMTP a backend that raises and prints nothing |
| P2 | README did not install from the lock file | Confirmed by reading | README installs `requirements.lock`; verified in a new virtual environment |
| P2 | 500 page ignored language and RTL | Reproduced by test | Translated standalone template; still no base template, context or database use |
| P2 | No tests for cover uniqueness, discount bounds, block date order | Coverage gap; the new tests passed against the unchanged schema | Tests added in `tests/test_constraints.py` |

**For stage 03:** Django 5.2 catches a failed reset email and only logs it, so the response stays the same for known and unknown accounts. Without SMTP in production, the reset pages must say that reset is unavailable instead of "check your email".

The review ZIP in `output/` predates these fixes.

### Rerun after the fixes

| Command | Exit code | Result |
|---|---|---|
| `pytest --cov` | 0 | 50 passed, 95% coverage (before the fixes: 6 failed, 44 passed, exit 1) |
| `manage.py check` | 0 | no issues |
| `check --deploy`, `DJANGO_DEBUG=False` | 0 | no issues |
| `makemigrations --check --dry-run` | 0 | no changes |
| `migrate --check` | 0 | nothing unapplied |
| `ruff check` / `ruff format --check` | 0 / 0 | clean |
| `bandit -q -r apps config scripts` | 0 | clean |
| `makemessages`, `compilemessages`, `msgfmt --check` | 0 | 84 translated messages |
| `pip install -r requirements.lock`, `pip check`, freeze compare | 0 | installs cleanly and matches the lock |

No schema or dependency changed, so `seed_demo`, `pip-audit`, `npm audit` and the browser smoke check were not rerun. The 500 page was screenshotted in both languages at 390 px (fallback fonts, rendered without a server).

## Verified results (first implementation run)

Windows 11, Python 3.14.5, Node 24.16.0, npm 11.13.0, PostgreSQL 17.12, gettext 1.0.

| Check | Result |
|---|---|
| `manage.py check` | no issues |
| `check --deploy` with `DJANGO_DEBUG=False` | no issues |
| `makemigrations --check --dry-run` | no changes |
| `migrate` on an empty database (twice: `alma`, then a temporary `alma_verify`) | all applied |
| `seed_demo` twice | first: 1/8/3/19/3 created; second: all zero |
| `pytest --cov` | 32 passed; 95% coverage |
| `ruff check`, `ruff format --check`, `bandit` | clean |
| `pip check` | no broken requirements |
| `npm audit` | 0 vulnerabilities |
| `pip-audit` | 1 finding, see below |
| `collectstatic` with production storage | 184 files |
| `scripts/smoke_shell.py`: EN and AR at 320, 390, 1440 px | 6 of 6 passed; no console errors or horizontal overflow |
| `render_pdf_sample` | Arabic shaped and joined; dates, prices and phone left-to-right |

Screenshots are in `output/screens/` (not committed).

## Problems found and fixed during the stage

- PDF: dates printed reversed and the phone number scrambled inside Arabic text. Fixed with Unicode isolates (`apps/core/bidi.py`). Stage 04 must use `ltr()` for every date, price, phone and reference.
- `collectstatic` failed because the Tailwind source sat in `static/`. Moved to `assets/css/`.

## Known issues and limits

- **Pillow 13.0.0, CVE-2026-137940:** no fixed release exists. It affects `ImageMath` divide and modulo only; the project, Django, fpdf2 and WhiteNoise do not call it. Upgrade when a fix ships. Reassess at stage 02 (first image handling), stage 06 and before release.
- **PDF text layer:** the page looks right (owner approved), but copying or searching Arabic text in it can give wrong characters (lam-alef forms, brackets). Reassess at stage 04, when the confirmation PDF is built.
- **Not built:** every guest page beyond the shell, services and locking, staff roles, admin modules, the failure-simulation group, rate limiting. Unbuilt navigation items show as plain text, not links.
- **Admin:** only accounts and groups are registered, and accounts are superuser-only. Bookings, payments and inventory stay unregistered until stage 05 provides safe actions.
- **Database rules not yet enforced:** maintenance blocks versus bookings, and payment amount versus booking total, belong to the stage 02 and 04 services.
- **Content to review:** Arabic interface text, room descriptions and the Arabic Terms and Privacy were written in this stage. Bed, view and amenity text must be matched to your photos.
- **Contact details** also appear in `docs/CONTENT.md`, `docs/TEST_PLAN.md` and `PROMPT.md`. Keep the repository private (D1).
- **Email** prints to the console; real delivery is not verified. **Deployment** is not verified; review the HSTS settings before any public host.
- axe-core is installed but not yet run (stage 06). Firefox and WebKit not run.

## Small choices to confirm

- `Offer.priority`: the lower number wins (Suite Escape 1, Stay Longer 2, Book Early 3).
- Booking also snapshots bed, area and offer percentage for the PDF; Payment has `refund_note`; `Amenity.title_en` is unique so the seed can match it.
- `@fontsource` packages are pinned to 5.3.x, not the newer 6.0.

## Changes on this PC (outside the project)

- Installed PostgreSQL 17.12 (service `postgresql-x64-17`, without pgAdmin or StackBuilder) and gettext via winget; Playwright's Chromium.
- Created role `alma` (not superuser) and database `alma`; set `listen_addresses = 'localhost'`.
- Generated database passwords are in `%APPDATA%\postgresql\pgpass.conf`.
