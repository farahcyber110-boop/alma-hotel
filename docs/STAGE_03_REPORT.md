# Stage 03 report: accounts, help and policies

- **Date:** 2026-12-29. **Implemented by:** Claude Sonnet 5.6 in Claude Code.
- **Gate:** approved to proceed by the owner on 2026-12-29 and committed.
- **Before this stage:** 02b was committed as `d5828e7`.

## Checklist

- [x] Log In, Sign Up (with automatic sign-in), Log Out by POST
- [x] My Account, Edit Profile, Change Password
- [x] Forgot Password, reset link, new password, invalid-link state
- [x] Help & Contact, FAQ, Terms, Privacy, in EN and AR
- [x] Safe return address and booking context kept across sign-in, sign-up and language switch
- [x] Rate limiting, CSRF, private pages require sign-in
- [x] Admin editing of hotel contact details and policy text
- [x] Backend tests and EN/AR browser checks
- [ ] Real email delivery (no SMTP service is configured)
- [ ] Owner review of demo policy and FAQ wording and of the public contact details

## What was built

| Screen | Address | Notes |
|---|---|---|
| Log In, Sign Up | `/login/`, `/register/` | No photo (A7), show/hide password, link to the other form, reminder of the chosen stay |
| My Account | `/account/` | Initials, details, links, language, Log Out; admin link for staff only |
| Edit Profile, Change Password | `/account/edit/`, `/account/password/` | Current password needed to change the email |
| Password reset | `/password-reset/`, `/reset/...` | Same answer for known and unknown addresses; link works once, for one hour; email in the visitor's language |
| Help & Contact | `/help/` | Phone, email and location as direct links; four FAQ; no hours or contact form |
| Terms, Privacy | `/terms/`, `/privacy/` | Text comes from the hotel settings, per language |

**Book Now** now sends a signed-out guest to Log In and back to the same stay. A signed-in guest sees it disabled until checkout exists. No booking, hold or payment is created.

**Security choices**

- Attempts are limited to 5 per address and connection, and 30 per connection, in 15 minutes: guest and admin sign-in, reset requests and current-password checks.
- Return addresses are accepted only for a fixed list of local pages.
- Only superusers edit the hotel settings. Changing the terms text raises the terms version.

**Schema:** one migration, `accounts.0002_cache_table`, creates the database table the limiter uses. No dependency was added.

## Commands and results (final code)

Windows 11, Python 3.14.5, PostgreSQL 17 (local). The browser is Playwright Chromium against `runserver` on port 8765.

| Command | Exit | Result |
|---|---|---|
| `python -m pytest --cov=apps --cov=config -q` | 0 | 228 passed, 97% coverage (69 more than stage 02b) |
| `python scripts/smoke_accounts.py URL` | 0 | 590 passed, 0 failures: sign-up, sign-in and language journeys, and 12 screens in EN/AR at 320, 390, 768 and 1440 px |
| `python scripts/smoke_discovery.py URL` | 0 | 194 passed, 0 failures |
| `python scripts/smoke_shell.py URL` | 0 | passed |
| `python manage.py check`, and `check --deploy` with `DJANGO_DEBUG=False` | 0 | no issues |
| `makemigrations --check --dry-run`, `migrate --check` | 0 | nothing pending |
| `python -m ruff check .`, `ruff format --check .` | 0 | clean |
| `python -m bandit -q -r apps config scripts` | 0 | no findings; one line carries `# nosec B105` (a page name read as a password) |
| `python -m pip check` | 0 | no broken requirements |
| `msgfmt --check` | 0 | 243 translated messages, none fuzzy |
| `collectstatic` with `DJANGO_DEBUG=False` | 0 | completed |

`pip-audit` and `npm audit` were not rerun.

## Defects found and fixed during the stage

| Defect | Found by | Fix |
|---|---|---|
| Edit Profile crashed with a server error | tests | Load the user through the model, not the request wrapper |
| Change Password showed Django's long unstyled hint and "Old password" | screenshot | Same labels and short hint as Sign Up, also on the reset form |
| The new browser check held a fixed password in source | Bandit | A random password on each run |

Three older tests expected the earlier state (no account or help links, a disabled Book Now for guests) and were updated.

## Screenshots

In `output/screens/03/` (not committed). Rerunning the discovery check replaced `output/screens/02b/`; the earlier set is in `output/screens/02b-reviewed/`.

## For the review

1. **Terms, Privacy and FAQ** are demo wording. They already describe cancellation, confirmation PDF and payment, which stages 04 and later build.
2. **Public contact details** shown on Help come from your local settings. Confirm that they should be public before any deployment.
3. **Arabic wording** written in this stage needs your review.

## Limits and unresolved

- **Real email delivery is unverified.** Locally the reset message is printed in the server console. With no email service in production, the page says reset is unavailable.
- **The limiter is approximate:** parallel requests can pass the limit by a few, and it counts by the connecting address, so a proxy would need configuring.
- **Sign Up reveals that an email is registered,** because a duplicate has to be reported.
- **Reset timing** can differ between known and unknown addresses once real email is sent.
- **Browser check scope:** the new-password form opened from a real reset link is covered by tests, not in the browser. Error pages 403, 404 and 500 are covered by tests and were not re-captured.
- **Not run:** Firefox, WebKit, real iOS or Android devices, axe-core, Lighthouse.
- **Not built:** checkout, payment, My Stays, admin operations.
- **Run `migrate` once** on any other existing database.
