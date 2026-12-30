# Stage 02b report: discovery pages

- **Date:** 2026-12-29. **Implemented by:** Claude Sonnet 5.6 in Claude Code.
- **Gate:** approved to proceed by the owner on 2026-12-29 and committed. Final visual refinements are deferred until all functional stages are complete.
- **Before this stage:** 02a was committed as `75f5006`.

## What was built

| Screen | Address | Notes |
|---|---|---|
| Home | `/` | Exact hero copy, floating search (dates and guests), room carousel with three dots, offers, ALMA Experience (information only) |
| Rooms and search results | `/rooms/` | Browse mode without date controls; search mode with summary and Edit; offer mode with banner |
| Room Details | `/rooms/<slug>/` | Swipe gallery, thumbnails, full-screen viewer, specifications, sticky bar on phones, side summary on wider screens |
| Select Your Stay | `/rooms/<slug>/stay/` | Availability, offer choice, price summary, capacity, unavailable and ineligible-offer states |
| Special Offers | `/offers/` | The three seeded offers |
| Offer details | `/offers/<slug>/` | Terms generated from the offer's own fields |

All three routes (search first, browse first, offer first) reach a quote as an anonymous guest. Nothing is booked, allocated or held.

## Photos

`scripts/optimize_photos.py` turns the 16 originals in `../ALMA_Photos/` into two WebP sizes each in `static/images/` (2 MB in total, to be committed). The originals are only read and stay outside git. `seed_demo` attaches them to room types, offers and experience amenities that have no image. The owner confirmed usage rights; the two replacement covers are AI-generated.

## Commands and results (final code)

Windows 11, Python 3.14.5, PostgreSQL 17 (local). The browser is Playwright Chromium against `runserver` on port 8765.

| Command | Exit | Result |
|---|---|---|
| `python -m pytest --cov -q` | 0 | 159 passed, 97% coverage (29 new page and flow tests) |
| `python scripts/smoke_discovery.py` | 0 | 0 failures: 11 page states × EN/AR × 320, 390, 768, 1440 and 1920 px, plus journeys at 390 and 1440 |
| `python scripts/smoke_shell.py` | 0 | passed |
| `python manage.py check`, and `check --deploy` with `DJANGO_DEBUG=False` | 0 | no issues |
| `makemigrations --check --dry-run`, `migrate --check` | 0 | nothing pending |
| `python -m ruff check .`, `ruff format --check .` | 0 | clean |
| `python -m bandit -q -r apps config scripts` | 0 | clean |
| `msgfmt --check` | 0 | 170 translated messages |
| `collectstatic` with `DJANGO_DEBUG=False` | 0 | completed |

No model, migration or dependency changed. `pip-audit` and `npm audit` were not rerun.

The browser check covers direction, horizontal overflow, broken images, console and HTTP errors, 44 px touch targets, date-field width, gallery and dialog keyboard behaviour, focus return, the stale-quote notice, offer choice, the carousel dots, and keeping a half-filled form across a language switch.

## Defects found and fixed during the stage

| Defect | Found by | Fix |
|---|---|---|
| Home room cards wrapped the price and button at 390 px | screenshot | Button moves below the price |
| Arabic discount showed the minus sign after the amount | screenshot | Sign and amount kept left-to-right |
| Hero overlay hid most of the photo | screenshot | Lighter overlay, better crop on phones |
| Date fields cut off the year at 320 px | screenshot | One date field per row below 360 px |
| Gallery counter and thumbnail differed from the photo after closing the viewer | screenshot | Closing restores the opened photo; check added |
| Carousel dots required by the stage 00 plan were missing | plan review | Added; check added |

Several early browser-check failures were timing errors in the check script itself; the script now waits for the page to update.

## Screenshots

In `output/screens/02b/` (not committed):

- `overview-mobile-en.jpg`, `overview-mobile-ar.jpg`
- `overview-desktop-en.jpg`, `overview-desktop-ar.jpg`
- one file per page, language and width, plus the full-screen viewer

## For the visual review

1. **Home hero** is a dark photo banner with white text. The master mockup has a light panel with the photo to one side; the supplied hero is a dusk photo, so this keeps the text readable.
2. **Search fields** are labelled inputs in two rows on phones, not the mockup's single row of three.
3. **Book Now is disabled** with a short explanation until accounts (03) and checkout (04) exist.
4. **Date inputs** use the browser's own display format, which may not follow the page language.
5. **Arabic wording** written in this stage needs your review.

## Limits and unresolved

- **Uploaded and seeded images are served only with `DEBUG=True`.** A live deployment needs media storage; none is set up.
- **Run `seed_demo` once** on an existing database to attach the photos.
- **Not built:** accounts, checkout, payment, My Stays, Help, Privacy and Terms pages. Their navigation items are plain text, so Home has no Help link yet on phones.
- **Not run:** Firefox, WebKit, real iOS or Android devices, axe-core, Lighthouse.
- **Without JavaScript,** search, stay and quote work, but the Edit panel and full-screen viewer do not open.
- **`experience-hotel`** is 828 px wide at source, smaller than the other photos.
- **Pillow CVE-2026-137940:** photo processing uses open, resize and save on your own files; `ImageMath` is not used. Unchanged.
- **Evaluator:** 12 pages against "exactly 10" is still unconfirmed.
