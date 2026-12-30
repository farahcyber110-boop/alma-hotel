# ALMA Hotel Amman

**Status (2026-12-30): closed as a local demo (stage 07).** Built in English and Arabic: discovery, accounts, password reset, Help & Contact, policies, checkout with an international phone input, Pay at Hotel and simulated online payment, confirmation and its PDF, My Bookings, staff operations in Django Admin, and the refined guest interface with motion. **Not for public release**: uploaded photos are not served with `DJANGO_DEBUG=False`, and real email is not configured. No live deployment exists. Known limitations are in `docs/STAGE_07_REPORT.md`; test results in `docs/TEST_RESULTS.md`.

**To run it, follow the one-page [run guide](docs/RUN_GUIDE.md).**

## Screenshots

Taken from the running application with demo data.

### Desktop

<p><img src="docs/screenshots/home-en.jpg" width="410" alt="home en"> <img src="docs/screenshots/home-ar.jpg" width="410" alt="home ar"></p>
<p><img src="docs/screenshots/rooms-en.jpg" width="410" alt="rooms en"> <img src="docs/screenshots/room-detail-en.jpg" width="410" alt="room detail en"></p>
<p><img src="docs/screenshots/offers-en.jpg" width="410" alt="offers en"></p>

### Mobile booking, English

<p><img src="docs/screenshots/mobile-home-en.jpg" width="160" alt="mobile home en"> <img src="docs/screenshots/mobile-stay-en.jpg" width="160" alt="mobile stay en"> <img src="docs/screenshots/mobile-checkout-en.jpg" width="160" alt="mobile checkout en"> <img src="docs/screenshots/mobile-payment-en.jpg" width="160" alt="mobile payment en"> <img src="docs/screenshots/mobile-confirmation-en.jpg" width="160" alt="mobile confirmation en"></p>

### Mobile booking, Arabic

<p><img src="docs/screenshots/mobile-home-ar.jpg" width="135" alt="mobile home ar"> <img src="docs/screenshots/mobile-stay-ar.jpg" width="135" alt="mobile stay ar"> <img src="docs/screenshots/mobile-checkout-ar.jpg" width="135" alt="mobile checkout ar"> <img src="docs/screenshots/mobile-payment-ar.jpg" width="135" alt="mobile payment ar"> <img src="docs/screenshots/mobile-confirmation-ar.jpg" width="135" alt="mobile confirmation ar"> <img src="docs/screenshots/mobile-my-bookings-ar.jpg" width="135" alt="mobile my bookings ar"></p>

### Staff admin

<p><img src="docs/screenshots/admin-dashboard.jpg" width="410" alt="admin dashboard"> <img src="docs/screenshots/admin-bookings.jpg" width="410" alt="admin bookings"></p>

## Local setup (Windows, PowerShell)

Needs Python 3.14, Node.js 24, PostgreSQL 17 and GNU gettext.

```powershell
winget install --id PostgreSQL.PostgreSQL.17 --exact   # if missing
winget install --id mlocati.GetText --exact            # if missing; then open a new terminal
```

Create the database role once, as the PostgreSQL superuser. The role needs CREATEDB (for tests) and no superuser rights.

```powershell
& "C:\Program Files\PostgreSQL\17\bin\psql.exe" -h localhost -U postgres
```

```sql
CREATE ROLE alma LOGIN CREATEDB PASSWORD 'choose-a-password';
CREATE DATABASE alma OWNER alma ENCODING 'UTF8' TEMPLATE template0;
```

Then, in the project folder. `requirements.lock` pins every Python package, including test tools, as tested on Windows with Python 3.14.5 (`npm ci` does the same for Node). `requirements.txt` and `requirements-dev.txt` list only the direct dependencies; after changing them, rebuild the lock from a clean environment with `pip freeze` and rerun the checks.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock   # exact tested versions
npm ci
npm run build                      # CSS, JavaScript, fonts and icons; no CDN
Copy-Item .env.example .env        # then edit it
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py compilemessages -l ar --ignore=.venv
.\.venv\Scripts\python.exe manage.py runserver
```

In `.env` set a long random `DJANGO_SECRET_KEY`, the database password, and the hotel phone, email and map link. For a local demo over plain HTTP set `DJANGO_DEBUG=True`; with `False`, Django redirects to HTTPS and cannot send email until `EMAIL_HOST` is set (local demo mail prints to the console only with `True`). Never commit `.env`.

`seed_demo` can be run again safely: it adds only what is missing and never overwrites edits. It creates no bookings and no accounts. It also attaches the demo photos in `static/images/` to rows that have none. To rebuild those from the originals, which stay outside git, run `.\.venv\Scripts\python.exe scripts\optimize_photos.py`. For an admin account run `manage.py createsuperuser`, then open `/admin/`. For a staff member, add the account there, tick Staff status and add the "Hotel Staff" group (`seed_demo` creates it).

After pulling newer code into an existing folder, run the `pip install`, `npm ci`, `npm run build`, `migrate` and `compilemessages` lines again and restart the server.

## Staff admin

`/admin/` is Django Admin with the [django-unfold](https://github.com/unfoldadmin/django-unfold) theme (MIT, version pinned). It changes presentation only: the lists, addresses, permissions and staff actions are Django's and ours.

- Colours and the sidebar groups are in `apps/core/admin_theme.py`; small fixes are in `static/admin-brand.css`. A new admin list must be added to a sidebar group (a test checks this).
- A new admin class should extend `AlmaModelAdmin` from `apps/core/admin_tools.py`, which keeps pages out of frames.
- `apps/core/templates/alma/` holds copies of three theme inputs: the two photo inputs, with names on their links, and the related-record menu, opened by a real button.
- `templates/unfold/helpers/` and `templates/admin/search_form.html` override other theme files: the header links, the title bar, the sign-in heading, the field row, the filter button, the account menu, the row delete, the site icon, the page actions, the list search, and the search palette and shortcut help, which are switched off.
- `static/admin-a11y.js` hides the theme's icons from screen readers and moves the keyboard into and out of its menus and modal forms. **A control named only by an icon needs its name in text or `aria-label`.**
- **When upgrading django-unfold, compare all these copies with the new version**, run `scripts/smoke_admin_a11y.py` in each browser, and recheck the Arabic strings in `apps/core/django_strings.py`: the theme ships no Arabic.

## Phone preview inside the editor

Pages refuse to be shown in a frame. To allow it for a local phone-preview extension, start a separate server with the opt-in below; it has no effect when `DJANGO_DEBUG` is `False`.

```powershell
$env:DJANGO_PREVIEW_FRAME="True"
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8002
```

Close that terminal when finished, and keep it local: while it runs, any page can frame the app, including the admin. Sign-in and booking may still not work inside an extension, because the browser can withhold the app's cookies from a framed page.

## Checks

```powershell
.\.venv\Scripts\python.exe -m pytest --cov
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m bandit -q -r apps config scripts
.\.venv\Scripts\python.exe -m pip_audit -r requirements.lock --no-deps --disable-pip
npm audit
.\.venv\Scripts\python.exe manage.py render_pdf_sample      # Arabic PDF in output/
.\.venv\Scripts\python.exe -m playwright install chromium   # once
.\.venv\Scripts\python.exe scripts\smoke_shell.py           # while runserver is running
.\.venv\Scripts\python.exe scripts\smoke_discovery.py       # same, on a seeded database
.\.venv\Scripts\python.exe scripts\smoke_accounts.py        # signs up a test guest; see the script
.\.venv\Scripts\python.exe scripts\smoke_booking.py         # makes bookings: throwaway database only
.\.venv\Scripts\python.exe scripts\smoke_stays.py           # makes accounts and bookings: throwaway database only
.\.venv\Scripts\python.exe scripts\smoke_admin_a11y.py      # admin keyboard checks; throwaway database only
.\.venv\Scripts\python.exe scripts\qa_audit.py URL axe.js    # page audit; throwaway database only
.\.venv\Scripts\python.exe scripts\smoke_refinement.py      # guest forms and layout behaviour; throwaway database only
.\.venv\Scripts\python.exe scripts\ui_screens.py URL NAME   # screenshots and axe, EN/AR; throwaway database only
```

```powershell
.\.venv\Scripts\python.exe scripts\smoke_motion.py          # motion, reduced motion and no-JavaScript; seeded database
.\.venv\Scripts\python.exe scripts\smoke_phone.py           # phone input; creates a guest: throwaway database only
```

## Layout

`config/` settings and URLs · `apps/` core, accounts, rooms, offers, bookings, payments · `templates/` · `assets/` Tailwind source and PDF fonts · `static/` · `locale/ar/` · `tests/`

After changing translatable text: `manage.py makemessages -l ar --ignore=.venv --ignore=node_modules --ignore=staticfiles --ignore=output`, translate, then `compilemessages`.

## Planning documents

- `CLAUDE.md`: standing instructions for Claude Code.
- `PROMPT.md`: log of the prompts actually sent, with outcomes. It contains the owner's phone and email.
- `docs/PROJECT_SPEC.md`: scope, approved requirements, seed data, acceptance risks.
- `docs/UI_UX_SPEC.md`: design system, 12 pages, supporting screens and reference image index.
- `docs/USER_FLOWS.md`: routes, navigation and booking flows.
- `docs/ARCHITECTURE.md`: proposed Django modules, database relationships and transactions.
- `docs/BUSINESS_RULES.md`: binding availability, pricing, payment and cancellation behavior.
- `docs/SECURITY.md`: access, secrets, validation and privacy requirements.
- `docs/TEST_PLAN.md`: acceptance and test scenarios as planned; what was run is in `docs/TEST_RESULTS.md`.
- `docs/STAGE_07_REPORT.md`: release closure and known limitations.
- `docs/IMPLEMENTATION_PLAN.md`: two-day schedule and gates.
- `docs/CONTENT.md`: hotel contact values, demo seed content, policy/FAQ drafts.
- `docs/references/`: actual design references discussed with the project owner, not site assets to embed as UI.
- `prompts/`: draft copy-paste prompts for Opus and Sonnet.

## Important limitations

The full list is in `docs/STAGE_07_REPORT.md`.

Original acceptance criteria say **exactly 10 pages** and **Claude Code throughout development**; the owner has since agreed to 12 core pages. Confirm these changes with the evaluator. Supporting screens, admin and errors are not counted as core pages in this plan, but this has not been confirmed by the evaluator. 
