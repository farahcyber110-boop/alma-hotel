# Stage 05 report: My Bookings and staff administration

- **Date:** 2026-12-29. **Implemented by:** Claude Sonnet 5.6 in Claude Code.
- **Gate:** approved by the owner on 2026-12-29 and committed.
- **Before this stage:** 04 was committed as `de4ee51`.

## Checklist

- [x] My Bookings with Upcoming, Past and Cancelled tabs, and empty states
- [x] Owner-only Booking Details with sold price, payment state, Share Confirmation and Contact Hotel
- [x] No guest edit or cancel; a cancelled booking cannot be shared as a confirmation
- [x] ALMA-branded Django Admin for bookings, payments, rooms, offers, amenities, settings, guests and staff
- [x] Check-in, check-out, cancellation, payment record and refund record, with an audit event each
- [x] Concurrency tests 4 and 5 of the stage 00 plan
- [ ] Admin field labels and column headings in Arabic (see limitations)
- [ ] Sharing on a real iOS or Android device

## What was built

| Screen | Address | Notes |
|---|---|---|
| My Bookings | `/my-bookings/` | Sign-in required; own bookings only |
| Booking Details | `/my-bookings/<reference>/` | Another person's reference returns 404 |
| Admin | `/admin/` | Native Django Admin; staff actions are separate confirm pages |

A cancelled booking's confirmation now redirects to its details, and its PDF returns 404.

Booking history is read only in the admin. Changes go through `apps/bookings/lifecycle.py`, which locks RoomType, Room, Booking and Payment in that order, checks the rule again under the lock and writes a `BookingEvent` with the actor. The same rule decides which buttons appear.

| Action | Allowed when |
|---|---|
| Check in | Confirmed, and today is within the stay |
| Check out | Checked in. The booked dates and nights do not change |
| Cancel | Confirmed and before the arrival date; a reason is required. A paid online booking is refunded (demo) in the same step |
| Record full payment | Pay at Hotel, unpaid, not cancelled; once |
| Record manual refund | Cancelled, paid at the hotel; staff confirm the hotel has handled it |

No money moves anywhere.

## Permissions

| Area | Hotel Staff | Super Admin |
|---|---|---|
| Bookings, payments, attempts | View and the actions above | Same |
| Rooms | Switch a room on or off | Also add and move |
| Maintenance blocks | Add and lift | Same |
| Room types, rates, offers, amenities | View | Add and change |
| Guests | View | Edit name, phone, active |
| Hotel settings, staff accounts, groups | No access | Manage |

Nobody can delete a booking, payment, room, room type or offer in the admin. Django refuses to delete an account that has bookings.

A room with a current or future booking cannot be switched off or moved, and a maintenance block over a sold night is refused.

**To create a staff member:** run `python manage.py seed_demo` once (it creates the "Hotel Staff" group), then as Super Admin add the account, tick Staff status and add the group.

**Schema:** three migrations, `accounts.0003_stage05` (Guest proxy and account names), `bookings.0002_stage05` and `payments.0003_stage05` (action permissions). No new table and no new dependency. Run `migrate`.

## Commands and results (final code)

Windows 11, Python 3.14.5, PostgreSQL 17 (local). The browser is Playwright Chromium against `runserver` on port 8765, on a separate database that was dropped afterwards.

| Command | Exit | Result |
|---|---|---|
| `python -m pytest --cov=apps --cov=config -q` | 0 | 350 passed, 98% coverage (52 more than stage 04) |
| `pytest tests/test_concurrency.py`, 20 runs | 0 | 20 of 20 runs passed, 8 tests each |
| `python scripts/smoke_stays.py URL` (new) | 0 | 363 passed, 0 failures |
| `python scripts/smoke_booking.py URL` | 0 | 146 passed, 0 failures |
| `python scripts/smoke_accounts.py URL` | 0 | 591 passed, 0 failures |
| `python scripts/smoke_discovery.py URL` | 0 | 194 passed, 0 failures |
| `python scripts/smoke_shell.py URL` | 0 | passed |
| `python manage.py check`, and `check --deploy` with `DJANGO_DEBUG=False` | 0 | no issues |
| `makemigrations --check --dry-run`, `migrate --check` | 0 | nothing pending |
| `ruff check .`, `ruff format --check .` | 0 | clean |
| `bandit -q -r apps config scripts` | 0 | no findings |
| `python -m pip check` | 0 | no broken requirements |
| `python -m pip_audit -r requirements.txt` | **1** | one advisory: Pillow 13.0.0, CVE-2026-137940 |
| `pip-audit` (whole virtual environment) | **1** | the same, plus advisories on `pip` 26.1.1 itself |
| `npm audit` | 0 | no vulnerabilities |
| `msgfmt --check` | 0 | 338 translated messages, none fuzzy |
| `npm run build`, `collectstatic` with `DJANGO_DEBUG=False` | 0 | completed |

`smoke_stays.py` covers the cross flow: a guest books three stays; staff check in, take payment, check out, cancel an online and a hotel booking, record a refund and block a room; the guest then sees the results. It checks the guest pages in English and Arabic at 320, 390, 768 and 1440 px, and staff and Super Admin screens at 390 and 1440 px. The other browser scripts ran before a last change to Arabic number formatting; `smoke_stays.py` ran after it.

The Pillow advisory concerns `ImageMath`, which the application does not call. It is worth rechecking because the admin now accepts photo uploads (Super Admin only; JPEG, PNG or WebP up to 5 MB). Upgrading `pip` in the environment was not done.

## Defects found and fixed during the stage

| Defect | Found by | Fix |
|---|---|---|
| The action address also captured Django's own edit page | tests | Actions moved under `/do/` |
| An action with no fields did nothing when posted | tests | Bind the form on every POST |
| Arabic admin showed `85.000` JOD as `85,000` | screenshot | Arabic number format uses a decimal point; test added |
| Arabic admin showed phone numbers reversed | screenshot | Kept left to right |
| Two booking filters both titled "By status" | screenshot | Separate translated titles |
| Stay dates broke inside a date on the Arabic action page | screenshot | Kept on one line |

The browser script ignores one console message: Django's own admin script listens for `unload`, which Chromium is retiring.

## Assumptions

- **"Super Admin alone manages rates, offers and settings"** includes room types, amenities and room photos.
- **Past** means checked out, or not cancelled with check-out today or earlier. An early check-out moves a stay to Past at once.
- **Rooms** are switched off, never deleted.
- **An existing "Hotel Staff" group** is left as the owner set it by `seed_demo`.

## Known limitations

- **Admin in Arabic is partial.** Layout is right to left, and menus, section headings, filters' titles, buttons and status values are Arabic. Most field labels and column headings (for example "Guest name", "Nightly price") are still English, as are stored audit reasons and English-only values such as room names in lists.
- **Admin tables on a phone** scroll sideways inside their own area (booking list, room photos).
- **Sharing was not tested on a real phone.** It needs HTTPS.
- **Not run:** Firefox, WebKit, real devices, axe-core, Lighthouse, any deployment. Real email is still unverified.

## Screenshots

In `output/screens/05/` (not committed). The hotel settings screens show the real contact details from `.env`.

## For the review

1. **Arabic admin labels:** decide whether the field labels must be translated. It is a contained follow-up (labels on the models, one migration, translations).
2. **Arabic wording** written in this stage needs your review.
3. **The permission table** above, especially staff switching rooms on and off.
