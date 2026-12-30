# Stage 02a report: shared discovery services

- **Date:** 2026-12-29. **Implemented by:** Claude Sonnet 5.6 in Claude Code.
- **Gate:** approved by the owner on 2026-12-29 and committed. The owner's review collaborator is ChatGPT (GPT-6.2); that review was report-based and did not execute the tests.

## Checklist

- [x] Stay dates and guests, validated against today in Asia/Amman
- [x] Availability: half-open ranges, capacity, active rooms and types, maintenance blocks
- [x] Offer eligibility, best-offer choice, explicit and no-offer choices
- [x] Decimal JOD pricing with `ROUND_HALF_UP`, and quotes
- [x] Search and stay context in the server session
- [x] Arabic for every new message
- [x] Documentation amendment: no decorative photos on Help, Login and Register
- [x] Tests on real PostgreSQL, Django checks, migration checks, Ruff, Bandit
- [x] Owner approval (2026-12-29)

## Files

| File | Content |
|---|---|
| `apps/rooms/stay.py` | `Stay`, `validate_stay()`, date and guest limits, the today/tomorrow default |
| `apps/rooms/availability.py` | `free_rooms()`, `available_room_types()`, `room_type_problem()` |
| `apps/rooms/forms.py` | `StayForm` for the Home search and the stay picker |
| `apps/offers/services.py` | `OfferChoice`, `resolve_offer()`, `ineligibility()`, `current_offers()`, `room_types_for_offer()`, messages |
| `apps/bookings/pricing.py` | `price_stay()`, the one price calculation |
| `apps/bookings/quotes.py` | `build_quote()` and `Quote.is_bookable` |
| `apps/bookings/draft.py` | Session context: dates, guests, room type, offer choice |
| `tests/test_availability.py`, `test_offers_pricing.py`, `test_draft.py` | 80 new tests |
| `tests/conftest.py` | `catalogue` fixture (seeded demo data) |
| `locale/ar/LC_MESSAGES/django.po` | 16 new translations |
| `docs/UI_UX_SPEC.md`, `docs/STAGE_00_PLAN.md` | Amendment A7 and the stage status line |
| `PROMPT.md`, this report | Records |

No views, URLs or templates changed, so no page looks different and no browser check was run. No model, migration, dependency or seed change.

## Commands and results

Windows 11, Python 3.14.5, PostgreSQL 17 (local service), from the project folder.

| Command | Exit | Result |
|---|---|---|
| `python -m pytest --cov -q`, before any change | 0 | 50 passed, 95% |
| `python -m pytest -q -p no:cacheprovider`, first run with the new tests | 1 | 2 failed, 128 passed: the new messages had no Arabic yet |
| `python -m pytest --cov -q`, final | 0 | 130 passed, 97% total; the new availability, stay and form modules show 100% |
| `python -m pytest tests/test_availability.py tests/test_offers_pricing.py tests/test_draft.py -q` | 0 | 80 passed |
| `python manage.py check` | 0 | no issues |
| `python manage.py check --deploy` with `DJANGO_DEBUG=False` | 0 | no issues |
| `python manage.py makemigrations --check --dry-run` | 0 | no changes |
| `python manage.py migrate --check` | 0 | nothing unapplied |
| `python -m ruff check .` | 0 | clean (first run: 1 long line, fixed) |
| `python -m ruff format --check .` | 0 | 83 files formatted (first run: 3 new files reformatted) |
| `python -m bandit -q -r apps config scripts` | 0 | clean |
| `python manage.py makemessages -l ar ...`, `compilemessages -l ar`, `msgfmt --check` | 0 | 100 translated messages |
| `python -m pip check` | 0 | no broken requirements |

`pip-audit` and `npm audit` were not rerun: no dependency changed.

### Test plan coverage

- **Covered:** AV01–AV04, AV11, OF01–OF06, PR01, PR06.
- **Partly:** AV05 (a block makes a room unavailable; rejecting a conflicting block is stage 05). AV06 and AV12 (cancelled releases nights, checked-out keeps them; the staff actions are stage 05).
- **Later:** OF07 holds because `price_stay()` takes no payment method, but the two-method comparison needs stage 04. OF08, OF09, PR02–PR05 and AV07–AV10 need confirmation (stages 04 and 05).

## Behaviour and assumptions to confirm

1. A bare `/rooms/` clears a chosen offer but keeps "continue without offer".
2. An ineligible explicit offer shows the regular price and is not bookable until the guest changes dates or continues without it. An unknown or disabled offer reads as "no longer available".
3. Guests are limited to 1–4, as the UI spec says. A room type that admin later raises above 4 could not be searched for more than 4.
4. "24 months ahead" from 29 February ends on 28 February.
5. Session dates that have become past are dropped without a message. Stage 02b should decide whether to tell the guest.
6. `rooms/availability.py` reads the `Booking` model, against the usual `rooms → bookings` direction. It reads only; no booking service is imported.
7. `except TypeError, ValueError:` in `draft.py` is valid Python 3.14 syntax, produced by Ruff's formatter.

## Unresolved

- **Availability is advisory.** No locks or holds exist. `lock_inventory()`, the recheck at confirmation and the signed quote belong to stage 04.
- **Not wired yet:** stage 02b connects these services to pages. Clearing the accepted quote and guest form after a change is stage 04.
- **Photos:** 16 files are in `../ALMA_Photos/ALMA_Photos/`, outside Git and unchanged. `deluxe-01.webp` and `executive-01.webp` are only 430×285, too small for a cover or full-screen gallery image. Larger versions, or using `-02` as the cover, would avoid blur. The owner confirmed usage rights on 2026-12-29 and replaced the two small covers with 1536×1024 AI-generated versions.
- **Evaluator:** 12 pages against "exactly 10" is still unconfirmed.
- **Pillow CVE-2026-137940:** no image code was added. Reassess in 02b, when images are first processed.
- **Uncommitted from stage 01:** the commit-hash edits in `PROMPT.md` and `STAGE_01_REPORT.md` were already in the working tree and are still there.
