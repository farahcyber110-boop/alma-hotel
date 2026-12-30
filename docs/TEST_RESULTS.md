# ALMA test results: stage 06 QA

- **Date:** 2026-12-29. **Tested by:** Claude Sonnet 5.6 in Claude Code.
- **Revision:** the commit that adds this report, on top of `d473cc6` (stage 05).
- **Gate:** stage 06 and UI refinement 01 approved by the owner for the local demo on 2026-12-29 and committed locally. Not pushed; stage 07 not started.

## Full run before handover (2026-12-30)

- `python -m pytest --cov` on a temporary PostgreSQL database: **416 passed**, 8 warnings, 97% coverage.
- After that run, the admin sign-in redirect was fixed (`LOGIN_REDIRECT_URL`) with one new test. The accounts and admin tests were then run again: 82 passed, Ruff clean. The full suite was not repeated.
- A fresh clone of the GitHub repository, set up by the README on the same Windows machine with a temporary database, passed the discovery, accounts and booking browser checks in Chromium.

## Stage 07 closure (2026-12-30, current)

Closed as a local demo; documentation only, **no tests run**. The full suite and audits have not been run on the final code. Which run covers which code, and the known limitations: `STAGE_07_REPORT.md`.

## UI refinement 03 and phone input (2026-12-30)

Motion design approved by the owner; committed locally, not pushed. Focused runs only: see `UI_REFINEMENT_03_REPORT.md` for the motion and phone checks. The full `pytest` suite was last run for UI refinement 02 (392 passed).

## UI refinement 02 (2026-12-30, approved by the owner)

Refined on top of `9d98e68` and committed locally; not pushed. Last full run: `pytest` **392 passed**, with the 162-screenshot axe pass, guest browser journeys and static checks. After the final room-address change only **295 focused tests** and `smoke_discovery.py` (Chromium) were run. The page audit, Lighthouse and `pip_audit` were not repeated. Details, limits and deviations: `UI_REFINEMENT_02_REPORT.md`. The tables below describe the earlier revision.

## Final verification (2026-12-29, stage 06)

Run on the code as committed, after the Arabic brand-name change. These figures replace every earlier count; earlier runs are kept further down as history.

| Check | Result |
|---|---|
| `pytest --cov` | **381 passed**, 98% coverage (target 85%). It was 380 before the e-mail tooltip test was added; the older figure of 362 is history (see the end) |
| `smoke_shell.py`: Chromium, Firefox, WebKit | 6 / 0 in each |
| `smoke_discovery.py`: each engine | 194 / 0 in each |
| `smoke_accounts.py`: each engine | 591 / 0 in each |
| `smoke_booking.py`: Chromium; Firefox and WebKit | 146 / 0; 145 / 0 (only Chromium lets a script read the clipboard) |
| `smoke_stays.py`: each engine | 363 / 0 in each |
| `smoke_admin_a11y.py`: each engine, English and Arabic, 390 and 1440 px | 212 / 0 in each |
| `qa_audit.py` with axe (Chromium) | 756 page views, 396 axe runs, 120 keyboard walks; no axe violation, no invisible focus; 9 other findings, below |
| Ruff check and format, Bandit | clean |
| `check`, `check --deploy`, `makemigrations --check`, `migrate --check` | passed |
| `npm run build`, `collectstatic`, `msgfmt --check` (492 messages) | passed |
| `pip check`, `npm audit` | passed |
| `pip_audit` (`requirements.txt` and `.lock`) | **1 advisory**: Pillow CVE-2026-137940 (issue 4) |

Not repeated: the 20-run concurrency loop (booking code unchanged; `test_concurrency.py` ran once within `pytest`) and Lighthouse (the lab figures below are from before the admin theme; public pages changed since only in the Arabic brand spelling).

## Arabic brand name

The Arabic name is now **ألمى** (it was spelt with a final alef). The English name ALMA, booking references and identifiers are unchanged.

- Changed: the Arabic catalog (admin title, hotel name, e-mail subject and body), the seed content, `docs/CONTENT.md`, two tests, and in the local development database the hotel name, the suite name, three photo descriptions and one offer.
- Verified on a fresh database: 13 Arabic guest pages and 7 Arabic admin pages show only the new spelling, and a new suite confirmation PDF was read visually (hotel, room and offer names). No tracked or untracked text file holds the old spelling, apart from the owner's quoted instruction in `PROMPT.md`.
- **Not changed, on purpose:** two bookings already in the development database keep the room and offer names recorded at confirmation. They are customer records, and confirmed bookings keep their snapshot; their pages and PDFs still show the old spelling.
- Another database seeded earlier keeps the old names, because `seed_demo` never overwrites rows. Edit them in the admin or start a fresh database.
- The reference images in `docs/references/` were not edited.

## Page audit: the 9 remaining findings

A finding is one kind of problem, however many page views show it. None is a defect in a production page.

| # | Finding | Page views | Explanation |
|---|---|---|---|
| 1 | Arabic page reports English, left to right | 32 | Django's debug 404 page (`DEBUG=True`) at the two "not found" addresses. The branded 404 is used in production. |
| 2 to 5 | Sideways scroll of 7, 27, 42 and 97 px | 2 each | The same debug page on narrow screens. |
| 6 | Link with `href="#"` | 108 | Admin date-picker, "add row" and page-action links. They are links a keyboard reaches. |
| 7 | Link with no `href` | 12 | Admin related-record links that stay disabled until a record is chosen. |
| 8, 9 | Text cut short (staff and Super Admin e-mail) | 48 and 72 | The signed-in person's own address at the foot of the sidebar; see below. |

**Truncated e-mail addresses.** Only that sidebar line is cut short. The full address is in the page text and accessibility tree, so screen readers get it, and it is now also the line's hover tooltip (`title`), which a test checks. A touch screen has no hover: there the full address is not shown in the sidebar.

## English strings on Arabic pages: 108

The audit lists every run of Latin letters in the text of Arabic pages at 390 px, including hidden-from-screen-reader text. The count varies by a few between runs (password-hash fragments are random); an earlier run gave 109.

| Group | Count | What it is | Action |
|---|---|---|---|
| Django debug 404 page | 50 | Development only | None |
| Stored content | 23 | Room, offer and amenity names, English description fields, web address names, the hotel's English texts, shown in the admin | Correct: it is data in its own language |
| Icon font names | 22 | Words the icon font draws as pictures. Hidden from screen readers. | None |
| Technical text | 8 | Payment simulation reference, password-hash fragments, key names kept by Django's Arabic, "LDAP", two staff group names used by the code | Accept |
| Test data | 5 | Names and notes typed by the audit | None |

No untranslated interface sentence was found among them.

## UI refinement 01: themed staff admin (2026-12-29)

**State: approved for the local demo and committed.** Django Admin uses django-unfold 0.113.0 (MIT, pinned in `requirements.txt` and `requirements.lock`) in ALMA's colours, with a sidebar grouped by staff workflow, in English and Arabic. Models, addresses, permissions, staff actions, validation and audit records are unchanged; the refinement did not edit the guest site.

### Built

- Theme and sidebar (`apps/core/admin_theme.py`). The sidebar is built from Django's permission-filtered menu; staff do not see settings or access lists.
- `AlmaModelAdmin` keeps `X-Frame-Options: DENY`; only pop-up forms keep `SAMEORIGIN`.
- The theme's search palette is off, and `/admin/search/` returns 404.
- Booking action buttons and confirmation page restyled; status badges on the booking and payment lists.
- Arabic added for the theme's visible texts (it ships none). The catalog has 492 messages, none fuzzy or empty.
- Theme files are copied and overridden in `templates/unfold/helpers/`, `templates/admin/search_form.html` and `apps/core/templates/alma/`. Compare them on any upgrade.

### Accessibility faults found and fixed

| Fault | Fix |
|---|---|
| Filters button, account menu (so Log out) and photo delete box could not be reached by keyboard | template overrides and CSS |
| A1: icon names ("filter list") were read out by screen readers | `static/admin-a11y.js` hides them; icon-only controls got translated names |
| A2: the menu beside a related field opened by mouse only | a real button that takes and returns focus |
| A3: the picker's help icon had an attribute axe rejects ("serious") | given the `img` role |
| The keyboard stayed behind the modal form that adds a related record | focus moves into the form and returns on save or Escape |
| Offer and amenity photo download links had no name of their own | named copy of the theme's input |
| Unnamed photo links, header controls under 24 px, a link marked by colour only, unlabelled menu toggle | fixed before the pause |

Found in this round's own changes and fixed before the final runs: the menu sometimes did not take focus in Firefox and WebKit; a delayed focus call could pull typing back to the first field; a CSS rule printed "check_small" beside every switched-on toggle (seen in a screenshot, not by any check; a check was added).

Results are in "Final verification" above. Admin screenshots are in `output/qa/06/`; those in `output/screens/unfold/` are out of date. Not tested: real devices, real Safari, a screen reader.

## Recommendation

**Go for a local demonstration. No-go for a public release** until the two release blockers below are settled. No P0 was found, and no open defect stops booking, payment, sign-in or staff work when run locally.

## Environment

Windows 11 · Python 3.14.5 · Django 5.2.20 · PostgreSQL 17.12 (local) · Node 24.16.0 · Playwright 1.66.1 (Chromium, Firefox, WebKit 27.2) · axe-core 4.14.1 · Lighthouse 13.9.1 · pytest 9.2.0 · Ruff 0.17.8 · Bandit 1.9.4 · pip-audit 2.10.1.

Browser runs used `runserver` against a throwaway database that was recreated for each script.

## Open issues

| # | Severity | Issue | What is needed |
|---|---|---|---|
| 1 | **P1, release blocker** | With `DJANGO_DEBUG=False` every room, offer and experience photo returns 404 (9 of 9 on Home). The app serves `/media/` only in development. | Owner chooses hosting and where uploaded photos live; then configure it. |
| 2 | **P1, release blocker** | Password reset cannot send email in production: no SMTP is configured. The page says so. | Owner supplies an email service. |
| 3 | P2 | Sign-in and reset limits use the connecting address. Behind a reverse proxy all visitors share it, so 30 failures by anyone would block sign-in for everyone for 15 minutes. | Configure the trusted proxy's client address once hosting is known. |
| 4 | P2 | Pillow 13.0.0, CVE-2026-137940. No newer release exists. It affects `ImageMath` divide and modulo, which the app does not call. | Upgrade when a fix ships; recheck before release. |
| 5 | P3 | Uploaded photos are served as uploaded (up to 5 MB, 6000 × 6000 pixels), without the resized versions the seeded photos have. | Upload optimised files, or decide on resizing. |
| 6 | P3 | Rooms and Room Details: largest contentful paint about 2.7 s in the lab (target 2.5 s). | Revisit on the real host. |
| 7 | P3 | Django Admin's own widgets: the search, yes and no icons have English alternative text. (The picker's help icon is fixed, see above.) | Accept, or override Django's templates. |
| 8 | P3 | In the Arabic admin, stored data stays in its stored language (for example room type names in lists), and payment times are shown in UTC. | Accept. |
| 9 | P3 | The virtual environment's `pip` 26.1.1 has two advisories. It is not an application dependency. | `python -m pip install -U pip` when convenient. |
| 10 | P3 | Carried over: an Arabic request inside the English PDF can show its final full stop on the wrong side; repeated declined payments are not rate limited; the attempt limiter can be exceeded by a parallel burst; admin tables scroll sideways on a phone. | Accept for the demo. |
| 11 | P3 | Bookings confirmed before the Arabic name change still show the old spelling in their room and offer names. | Kept as records; the owner can ask for them to be changed. |

## Not tested (no claim of passing)

| Item | Status | Why |
|---|---|---|
| Native file sharing on iOS and Android | NOT RUN | No device or HTTPS host. Tested with a stand-in share sheet. |
| Real Safari and real mobile browsers | NOT RUN | Playwright's WebKit is not Safari. |
| Real email delivery | BLOCKED | No SMTP. |
| Deployment, HTTPS, HSTS in the browser, real host performance | BLOCKED | No host chosen. |
| INP and field performance | NOT RUN | Needs real user data. |
| Screen reader use | NOT RUN | Only automated rules and keyboard checks. |
| Arabic wording and visual design | APPROVED for the local demo | Owner, 2026-12-29. |
| Exactly 10 pages against 12 | UNCONFIRMED | Evaluator's decision. |

## History: stage 06 QA before the admin theme

The three tables below are the earlier stage 06 run, with **362 tests** and Django's default admin look. They are kept as a record and are not the current results.

### Commands and results

| Command | Exit | Result |
|---|---|---|
| `pytest --cov=apps --cov=config -q` | 0 | 362 passed, 98% coverage (target 85%) |
| `pytest tests/test_concurrency.py`, 20 runs | 0 | 20 of 20 runs passed, 8 tests each |
| `manage.py check`; `check --deploy` with `DJANGO_DEBUG=False` | 0 | no issues |
| `makemigrations --check --dry-run`; `migrate --check` | 0 | nothing pending |
| `ruff check .`; `ruff format --check .` | 0 | clean |
| `bandit -q -r apps config scripts` | 0 | no findings; two false positives in the new audit script are marked `# nosec` |
| `pip check` | 0 | no broken requirements |
| `pip_audit -r requirements.txt` and `-r requirements.lock` | **1** | issue 4 only |
| `pip-audit` (whole environment) | **1** | issues 4 and 9 |
| `npm audit` | 0 | no vulnerabilities |
| `npm run build`; `collectstatic` with `DJANGO_DEBUG=False` | 0 | completed |
| `msgfmt --check` | 0 | 449 messages, none fuzzy or empty |

`check --deploy` passing does not cover issues 1 to 3.

### Browser journeys

Checks passed / failed, stage 06 code before the theme.

| Script | Covers | Chromium | Firefox | WebKit |
|---|---|---|---|---|
| `smoke_shell.py` | shell, fonts, scripts | 6 / 0 | 6 / 0 | 6 / 0 |
| `smoke_discovery.py` | search, rooms, gallery, offers, quote | 194 / 0 | 194 / 0 | 194 / 0 |
| `smoke_accounts.py` | register, sign in, reset, profile, help | 591 / 0 | 591 / 0 | 591 / 0 |
| `smoke_booking.py` | both payments, decline and retry, double press, PDF, share | 146 / 0 | 145 / 0 | 145 / 0 |
| `smoke_stays.py` | My Bookings, staff actions, refunds, maintenance, admin | 363 / 0 | 363 / 0 | 363 / 0 |

Firefox and WebKit have one check fewer in booking because only Chromium lets a script read the clipboard.

### Page audit (`scripts/qa_audit.py`, Chromium)

756 page views, 396 axe runs (WCAG 2.0 to 2.2 A and AA), 120 keyboard walks, 33 internal links followed. Guest and public pages in English and Arabic at 320, 375, 390, 430, 768, 1024, 1440 and 1920 px; admin, forms with errors and the photo viewer at 390 and 1440 px.

Final run, guest and public pages: no sideways scroll, broken image, console error, broken link, small touch target, invisible focus or axe violation. The exceptions are the two "not found" addresses, which show Django's debug page on a development server; in production mode the branded 404 and CSRF pages were checked at 320 px in both languages.

Admin, at that time: the remaining findings were Django's own widgets (icon alternative text, hidden screen-reader text on picker buttons, and placeholder links of the date and related-object controls).

### Lighthouse, mobile, public pages

Production mode on the local machine, with a test-only route serving the photos. Lab figures, not field data.

| Page | Performance | Accessibility | Best practices | SEO | LCP | CLS |
|---|---|---|---|---|---|---|
| Home (four runs) | 85, 95, 93, 100 | 100 | 100 | 91 | 1.7 to 3.0 s | 0 |
| Rooms (after the heading fix) | 96 | 100 | 100 | 91 | 2.7 s | 0 |
| Room Details (four runs) | 96, 89, 96, 96 | 100 | 100 | 91 | 2.7 s | 0.001 |
| Offers | 99 | 100 | 100 | 91 | 2.1 s | 0 |
| Help | 100 | 100 | 100 | 90 | 0.8 s | 0 |
| Login | 100 | 100 | 100 | 90 | 0.8 s | 0 |

Targets: performance 90, accessibility 95, best practices 95, SEO 90, LCP 2.5 s, CLS 0.1. SEO loses points only for a missing meta description.

## Coverage of the test plan

| Area | Plan cases | Evidence |
|---|---|---|
| Availability, maintenance, constraints | AV01 to AV13 | `test_availability`, `test_constraints`, `test_booking`, `test_lifecycle`, `test_qa_admin` |
| Concurrency | AV07, AV09, PY05, PY06 | `test_concurrency` on real PostgreSQL |
| Offers and price | OF01 to OF09, PR01 to PR06 | `test_offers_pricing`, `test_booking`, `test_checkout_pages` |
| Payment and duplicates | PY01 to PY11 | `test_booking`, `test_checkout_pages`, `smoke_booking` |
| Cancellation and refunds | CA01 to CA07 | `test_lifecycle`, `test_admin`, `smoke_stays` |
| Security and ownership | SE01 to SE08 | `test_accounts`, `test_admin`, `test_checkout_pages`, `test_my_bookings`, `test_qa_admin` |
| Pages | UI01 to UI15 | page tests, browser journeys, page audit |

## Defects found and fixed in this stage

| Severity | Defect | Found by | Fix |
|---|---|---|---|
| P2 | Arabic admin field labels and column headings were English | stage 05 review | Labels on every field, translated |
| P2 | Payments list nested one link in another; the row did not open the payment | axe | Row link on the method column |
| P2 | Photo viewer lost the reader's place on closing in the WebKit engine | WebKit run | Focus the photo button before opening |
| P2 | Admin errors named internal constraints (`offer_discount_range is violated`) | new test | Readable, translated messages |
| P3 | Permission names, stored codes, password texts and the picker widget were English in Arabic | page audit | Translated |
| P3 | Arabic admin payment and refund lines were scrambled | screenshot | Left-to-right parts kept together |
| P3 | Unlabelled admin inputs, small filter links, breadcrumb links marked by colour only, logo name not matching its text, a skipped heading level on Rooms | axe, Lighthouse | Fixed without layout changes |
| P3 | A small file with enormous dimensions was accepted as a photo | upload review | Limit of 6000 × 6000 pixels |
| P3 | In WebKit, filling check-in did not move check-out | WebKit run | Listen to `input` as well as `change` |

Timing faults in the browser scripts, which were not application defects, were also corrected (sign-in submit and language switch in WebKit).

**Schema:** labels and constraint messages add migrations in every app. They change no tables (`sqlmigrate` shows no operation for the constraint ones). Run `migrate` and `compilemessages`.

## Previously documented limitations

| From | Limitation | Now |
|---|---|---|
| Stage 04 | View My Bookings disabled; cancelled confirmation not redirected; staff could not cancel | Resolved in stage 05 |
| Stage 04 | Firefox, WebKit, axe, Lighthouse not run | Run in this stage |
| Stage 04 | Real devices, real email, deployment | Still open (not tested) |
| Stage 04 | PDF mixed direction; declines not limited; payment token without expiry | Unchanged; revalidation at confirmation still rejects stale tokens |
| Stage 05 | Arabic admin partial | Resolved, except issues 7 and 8 |
| Stage 05 | Sharing not tested on a phone | Still open |

## Evidence

Screenshots and `audit.json` are in `output/qa/06/`, earlier stage screenshots in `output/screens/` (none committed). Screenshots of Help and hotel settings show the real contact details from `.env`.

## Visual review

Stage 06 itself redesigned nothing (underlined admin breadcrumb links, taller admin filter links, Arabic admin labels). UI refinement 01, approved separately, then changed the look of the staff admin only. The owner approved both for the local demo; after that approval the only visible changes are the Arabic brand spelling and the e-mail tooltip.
