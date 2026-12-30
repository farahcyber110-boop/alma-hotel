# Stage 04 report: checkout, payment and confirmation

- **Date:** 2026-12-29. **Implemented by:** Claude Sonnet 5.6 in Claude Code.
- **Gate:** approved to proceed by the owner on 2026-12-29 and committed.
- **Before this stage:** 03 was committed as `884f8a7`.

## Checklist

- [x] Checkout with prefilled guest details, required phone and terms, optional requests
- [x] Payment with two selectable cards; Pay at Hotel is preselected
- [x] Server revalidation of availability, price, offer and terms; no silent change
- [x] One lock order, exclusion constraint, one duplicate rule on all paths, one retry
- [x] Simulated online payment, recorded failures, retry and method switch
- [x] Booking, payment, attempt and event records with price snapshots
- [x] Owner-only PDF in English or Arabic; Share Confirmation with download fallback
- [x] Concurrency tests 1, 2, 3 and 6 of the stage 00 plan
- [ ] Concurrency tests 4 and 5 (cancellation and recording payment arrive with stage 05)
- [ ] Sharing on a real iOS or Android device

## What was built

| Screen | Address | Notes |
|---|---|---|
| Checkout | `/checkout/` | Sign-in required; Edit returns to Select Your Stay |
| Payment | `/payment/` | Due now and due at the hotel on each card; no card fields or logos |
| Confirmation | `/confirmation/<reference>/` | Read only; Copy, View My Bookings (disabled), Share Confirmation |
| PDF | `/confirmation/<reference>/pdf/` | Owner only; `private, no-store` |

`apps/bookings/services.py` is the only code that allocates a room. It follows section 2 of `STAGE_00_PLAN.md`: duplicate check, lock room type and offer, duplicate check again, compare with the signed quote, pick and lock a room, simulate payment, write, commit. A failed payment writes only the attempt. There is no hold, pending state or timer.

`apps/rooms/services.py` adds the room type lock and a locked maintenance block service. No screen calls the block service yet.

**Schema:** one data migration, `payments.0002_failure_group`, creates the group "Simulate payment failure". No model change and no new dependency.

**To demonstrate a declined payment:** as a superuser, add the demo account to that group in `/admin/`, and remove it to let the retry succeed.

## Commands and results (final code)

Windows 11, Python 3.14.5, PostgreSQL 17 (local). The browser is Playwright Chromium against `runserver` on port 8765, on a separate database that was dropped afterwards.

| Command | Exit | Result |
|---|---|---|
| `python -m pytest --cov=apps --cov=config -q` | 0 | 298 passed, 97% coverage (70 more than stage 03) |
| `pytest tests/test_concurrency.py`, 20 runs | 0 | 20 of 20 runs passed, 5 tests each |
| `python scripts/smoke_booking.py URL` | 0 | 146 passed, 0 failures: both methods, a decline and retry, a double press, Copy, sharing; EN/AR at 320, 390, 768 and 1440 px |
| `python scripts/smoke_accounts.py URL` | 0 | 591 passed, 0 failures |
| `python scripts/smoke_discovery.py URL` | 0 | 194 passed, 0 failures |
| `python scripts/smoke_shell.py URL` | 0 | passed |
| `python manage.py check`, and `check --deploy` with `DJANGO_DEBUG=False` | 0 | no issues |
| `makemigrations --check --dry-run`, `migrate --check` | 0 | nothing pending |
| `python -m ruff check .`, `ruff format --check .` | 0 | clean |
| `python -m bandit -q -r apps config scripts` | 0 | no findings; `# nosec` marks a page name, a signing salt name and the test script's own `manage.py` call |
| `python -m pip check` | 0 | no broken requirements |
| `python -m pip_audit -r requirements.txt` | **1** | one advisory: Pillow 13.0.0, CVE-2026-137940, no fixed version listed |
| `npm audit` | 0 | no vulnerabilities |
| `msgfmt --check` | 0 | 289 translated messages, none fuzzy |
| `collectstatic` with `DJANGO_DEBUG=False` | 0 | completed |

The Pillow advisory is the one recorded in stage 02b. The application and its PDF do not use `ImageMath`.

Both PDFs from the browser run were opened and read: Arabic is shaped and right to left, and totals match the screen.

## Defects found and fixed during the stage

| Defect | Found by | Fix |
|---|---|---|
| A room type switched off at the last moment sent the guest to a 404 page | code review | Return to Rooms; test added |
| Confirmation read "Nights: 4 nights" | screenshot | Number only |
| Step indicator broke mid-item at 320 px | screenshot | Whole steps wrap |
| Booking reference split over two lines at 320 px | screenshot | Kept on one line |

Older tests that expected a disabled or sign-in-only Book Now, and no existing groups, were updated.

## Assumptions

- **"Bilingual PDF"** means one PDF in the language the guest is using, as the stage 00 plan says, not both languages on one page.
- **Hotel name and contact** in the PDF come from current settings. Room, price, offer and guest details are snapshots.
- **Staff accounts** can book like any guest.
- **A new line** in special requests counts as one character of the 500.

## Known limitations

- **View My Bookings is disabled** until stage 05, so a guest finds a confirmation again only by its address.
- **A cancelled booking's confirmation** shows a cancelled notice with no sharing. It should redirect to booking details, which arrive in stage 05.
- **Staff cannot see or cancel bookings yet.** A test booking keeps its nights until stage 05.
- **Sharing was tested with a stand-in** for the share sheet. A real phone needs HTTPS and is not verified.
- **Mixed-direction free text:** an Arabic request inside the English PDF can show its final full stop on the wrong side.
- **Repeated declined payments** are not rate limited; each new try by a signed-in guest adds one attempt row.
- **The signed payment token has no expiry.** Revalidation at confirmation is what rejects stale prices, terms and dates.
- **Not run:** Firefox, WebKit, real devices, axe-core, Lighthouse, any deployment. Real email is still unverified.

## Screenshots

In `output/screens/04/` (not committed), with `confirmation-en.pdf` and `confirmation-ar.pdf`.

## For the review

1. **Arabic wording** written in this stage needs your review.
2. **Public contact details** now also appear in the PDF. Confirm before any sharing outside the demo.
3. **Demo wording** on payment cards and the decline message.
