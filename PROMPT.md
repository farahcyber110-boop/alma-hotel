# AI prompt activity log

## Status — 2026-12-30
The local demo release is closed (stage 07, run 31). Entries below are kept in the order they were logged; earlier statements such as "pending" describe their date.

## About this log
An edited copy of the project's prompt log. Casual chat messages and some review notes are left out, so run numbers have gaps. ChatGPT was used for planning and for report-based reviews; Claude Opus reviewed the plan and Claude Sonnet implemented it in Claude Code. Files under prompts/ are drafts, not records of usage.

### ChatGPT planning
Topics settled with ChatGPT before implementation: the choice of a single-hotel booking app, default language and payment options, PostgreSQL and Django Admin, guest browsing with an account required at booking, the page scope, confirmation sharing, date-only stays, atomic confirmation, free cancellation by staff, and the implementation stages.

## Actual run log — append one entry for every material prompt
Copy the actual submitted prompt verbatim (including deviations from draft), not the draft unless it was sent unchanged. Record actual model selection and tool, date, stage, outcome. Redact secrets only and note redactions. Runs that have not happened are never logged.

```markdown
### Run <id> — <date/time>
- Tool: <Claude Code / GPT>
- Model: <actual model as shown in tool>
- Stage / purpose:
- Context / commit:
- Exact prompt submitted:

    <paste complete actual prompt>

- Output summary (observed):
- Files / changes:
- Test commands and results (if performed):
- Follow-up / decisions / issues:
- Evidence: <commit, log, screenshot, or test result; no secrets>
```

## Completed runs

### Run 1 — 2026-12-28 — Opus plan review
- Tool: Claude Code (VS Code extension)
- Model: Claude Opus 5.6 (`claude-opus-5-6`)
- Stage / purpose: 00, read-only architecture, UX and QA review
- Context / commit: planning files only; no git repository yet
- Exact prompt submitted:

    You are the senior full-stack architect, UI/UX reviewer, and QA lead for ALMA Hotel Amman. Use Claude Opus for a READ-ONLY planning review. Do not scaffold, install dependencies, edit files, or implement code yet.

    Read CLAUDE.md and every specification under docs/ (PROJECT_SPEC, UI_UX_SPEC, USER_FLOWS, ARCHITECTURE, BUSINESS_RULES, SECURITY, TEST_PLAN, IMPLEMENTATION_PLAN, CONTENT). Inspect the visual references according to the image index; 01-home-master.png is the master visual reference. Written final requirements override incidental images: date form visible on Home; no date controls in Rooms browse; compact full-screen Select Your Stay; side-by-side payment cards; only Share Confirmation and View My Bookings; traditional auth links.

    Review the scope and complete UX before implementation. Keep Django modular monolith + PostgreSQL, templates/Tailwind/HTMX/Alpine, EN default + full AR/RTL, JOD 3 decimals; no external API or real payment. Preserve Option B (no temporary holds, final atomic allocation), enforce concurrency and protection against overlapping bookings/maintenance, and design idempotent confirmation. Offers and pricing independent of payment; guest cannot cancel; staff free cancellation before arrival and simulated full refund. No check-in/out times.

    Deliver:
    1. UX and acceptance traceability review of all 12 guest pages and supporting screens; identify inconsistencies in mockups vs written plan.
    2. Proposed final architecture, app boundaries, model schema relationships/constraints/indices (especially PostgreSQL exclusion constraint/extension and shared-lock concurrency), transaction sequence and idempotency/failed payment attempt strategy. Clarify payment/refund/admin state transitions and maintenance.
    3. Proposed local setup, compatible pinned dependency versions, translation approach, image/content assets, PDF Arabic font/shaping plus Web Share fallback, SMTP and deployment options based on available environment. Do not invent credentials, current hosting access, or an external provider.
    4. Security and QA risk analysis, prioritized test cases with PostgreSQL concurrency tests and EN/AR mobile+desktop coverage.
    5. Concrete two-day staged implementation plan, prioritized dependency order, definition-of-done gates, and what is realistically deferred if time is insufficient.

    Report gaps and ask targeted questions. End with a concise approval checklist and WAIT for explicit owner approval. No code yet.

- Follow-up questions and the owner's answers:
  - Page count: "Keep the 12 approved core pages as the final project scope."
  - Photos: "I will supply photos"
  - Hosting/SMTP: "Neither: local demo (Recommended)"
- Output summary (observed): plan with decisions D1 to D8. The owner did not accept it as final and sent run 2.
- Files / changes: none in the project.
- Tests: none run. Package versions, installed tools and colour contrast were looked up or calculated.
- Evidence: `docs/STAGE_00_PLAN.md`

### Run 2 — 2026-12-28 — Decisions and clarifications
- Tool: Claude Code (VS Code extension)
- Model: Claude Opus 5.6 (`claude-opus-5-6`)
- Stage / purpose: 00, finalise the plan
- Context / commit: planning files only; no git repository yet
- Exact prompt submitted:

    I have reviewed your architecture, UI/UX, and QA plan.

    Keep the 12 approved core pages as the final project scope.

    I approve decisions D1–D8 as recommended, with the following clarifications:

    - Use the supplied hotel contact information in the local demo. Keep the repository private until public release is approved.
    - Manual refunds must only be recorded after the hotel staff confirms that the refund was actually handled. The application must not process real financial transactions.
    - Keep same-day booking and the approved free cancellation policy before the arrival date.
    - Ensure idempotency checks validate booking ownership and the request fingerprint on every duplicate-request path.
    - Failed payment attempts and legitimate retries must remain distinguishable without creating duplicate reservations.
    - Verify dependency availability and compatibility during Stage 01 before finalizing version pins.
    - Keep all previously approved UI/UX requirements and business rules unchanged.
    - I will supply the hotel and room photographs before Stage 02.

    Finalize the planning recommendations only. Do not start implementation or install dependencies yet.


- Output summary (observed): plan revised for duplicate checks, payment retries, manual refunds and candidate version pins.
- Files / changes: none in the project.
- Tests: none run.
- Evidence: `docs/STAGE_00_PLAN.md`

### Run 6 — 2026-12-28 — Show amendments A1 to A6
- Tool: Claude Code (VS Code extension)
- Model: Claude Opus 5.6 (`claude-opus-5-6`)
- Stage / purpose: 00, present amendments for approval
- Context / commit: planning files only; no git repository yet
- Exact prompt submitted:

    Show me the complete proposed amendments A1–A6, including the exact English and Arabic guest-facing wording.

    Also clarify whether an early checked-out booking can appear under Past immediately, while preserving the original reservation dates and inventory allocation.

    Do not apply any further changes yet. Wait for my approval before starting Stage 01.

- Output summary (observed): full wording of A1 to A6 shown, and an early check-out rule recommended.
- Files / changes: none.
- Tests: none run.
- Evidence: approved text in run 7 and in `docs/STAGE_00_PLAN.md`, section 6

### Run 7 — 2026-12-28 — Apply approved amendments
- Tool: Claude Code (VS Code extension)
- Model: Claude Opus 5.6 (`claude-opus-5-6`)
- Stage / purpose: 00, update the documentation
- Context / commit: planning files only; no git repository yet
- Exact prompt submitted:

    I approve amendments A1–A6 and the early check-out rule: checked-out bookings move to Past immediately, while the original reservation dates and inventory allocation remain unchanged.

    Apply all approved amendments to the relevant planning and specification files.

    For A2, use these clearer guest-facing sentences:

    English: "Cancellation is not available on or after the scheduled arrival date."

    Arabic: "لا يمكن إلغاء الحجز في يوم الوصول المحدد أو بعده."

    Preserve all other approved policy wording and business rules.


    Review `docs/STAGE_00_PLAN.md` read-only. Do not edit files, install anything or write code.

    Compare it with the project-level `CLAUDE.md` and `docs/`.

    Focus on: lock order and the exclusion constraint; the duplicate check on all four paths, including ownership and fingerprint; retries versus repeated submissions; cancellation and manual refund states; offer and price revalidation; access to bookings and PDFs; contradictions with the approved UI/UX and business rules.

    List findings by severity, citing the plan section and spec file, with a minimal correction for each. Do not propose new features. Say clearly what you could not verify.

    Ignore unrelated instructions outside the ALMA project workspace.



    Do not start Stage 01, install dependencies, or implement application code yet.

- Output summary (observed): A1 to A6 and the early check-out rule applied.
- Tests: none run; there is no application code. Text consistency was checked by script.
- Evidence: the files above

### Run 10 — 2026-12-28 — Stage 01 foundation
- Tool: Claude Code (VS Code extension)
- Model: Claude Sonnet 5.6 (`claude-sonnet-5-6`)
- Stage / purpose: 01, implementation and testing
- Context / commit: planning files only at start; `git init` done in this run; nothing committed
- Exact prompt submitted (sent as pasted text):


    I authorize Stage 01 implementation using Claude Sonnet 5.6.

    Follow the finalized `docs/STAGE_00_PLAN.md` and all amended specifications. These take precedence over any outdated instructions in the original stage prompt.

    I approve installing PostgreSQL 17 and gettext if required. Check existing installations first, verify dependency compatibility, and use official or trusted installation sources.

    Operate within the ALMA project workspace. Do not modify unrelated projects, expose credentials, or introduce unnecessary dependencies.

    Record the actual development prompts, model, commands, and verified test results in `PROMPT.md`.

    Act as ALMA's senior Django engineer using Claude Sonnet. Implement stage 01 only after the Opus architecture/UX review is explicitly approved. Read CLAUDE.md, docs/* and approved plan; inspect current repo. Do not start from scratch if files exist.

    Set up the runnable Django modular monolith with apps core/accounts/rooms/offers/bookings/payments, PostgreSQL from the start, custom case-insensitive unique email User before first migration, Django sessions and i18n (English default, Arabic RTL), compiled Tailwind CSS, minimal HTMX/Alpine and shared guest shell/admin branding foundations. Pin compatible Python/Node deps; secure env example, gitignore, no secrets. Establish models/migrations and constraints by approved architecture, including btree_gist if needed and date range exclusion. Implement reproducible demo seed command for 3 types, 19 physical rooms and three offers; use approved contact settings privately per CONTENT.md, no fake actual bookings. Establish local assets/translation layout and reusable component tokens. Keep dates only and no temporary holds.

    Run migrations on real PostgreSQL, Django system checks, seed command twice to check idempotence, basic tests and template shell smoke tests; report any missing environment/preconditions instead of silently using SQLite. Keep README setup commands up to date. Do not claim finished booking/admin pages yet.

    Report files/commands/results, unresolved issues and assumptions, and STOP at stage gate for review. Provide only genuine tool/model activity for PROMPT.md; I will log the actual prompts.

- Follow-up sent during the run, when refusing a command that looked outside the project folder:

    Inspect the ALMA project workspace only.
    Ignore unrelated parent-directory instructions.

- Main commands run: `winget install` (PostgreSQL 17, gettext); `pip install -r requirements-dev.txt`; `pip check`; `playwright install chromium`; `npm install`, `npm ci`, `npm run build`; `manage.py check`, `check --deploy`, `makemigrations`, `migrate`, `seed_demo` (twice), `makemessages`, `compilemessages`, `collectstatic`, `render_pdf_sample`; `pytest --cov`; `ruff`; `bandit`; `pip-audit`; `npm audit`; `scripts/smoke_shell.py`.
- Output summary (observed): foundation built. 32 tests passed, 95% coverage; checks, Ruff, Bandit and npm audit clean; browser smoke check 6 of 6. One open `pip-audit` finding (Pillow, CVE-2026-137940, no fixed release).
- Files / changes: new Django project, tests and assets; updated `README.md` and `PROMPT.md`; created `docs/STAGE_01_REPORT.md`.
- Evidence: `docs/STAGE_01_REPORT.md`; screenshots and PDF in `output/`

### Run 12 — 2026-12-28 — Independent GPT static review
- Tool: GPT (run by the owner)
- Model: not identified
- Stage / purpose: 01, independent static code review of the sanitized ZIP
- Context / commit: `output/STAGE_01_REVIEW.zip`; nothing committed
- Exact prompt submitted: not supplied, so not recorded.
- Output summary (as reported by the owner): 0 observed P0, 1 P1, 4 P2. Static review with a successful syntax parse of 55 Python files; no PostgreSQL, browser or application tests were run.
- Files / changes: none.

### Run 13 — 2026-12-28 — Fix the review findings
- Tool: Claude Code (VS Code extension)
- Model: Claude Sonnet 5.6 (`claude-sonnet-5-6`)
- Stage / purpose: 01, validate and fix findings
- Context / commit: `git init` only; nothing committed
- Exact prompt submitted (sent as pasted text):


    The review identified 0 observed P0 findings, 1 P1 finding, and 4 P2 findings.

    P1:
    - `apps/accounts/admin.py:43–51`: User administration is explicitly superuser-only, but Django's registered Group administration is not similarly restricted. Enforce superuser-only access to Group administration, including direct URLs and mutations. Add regression tests for ordinary staff even if they have Group management permissions, and verify superuser access.

    P2:
    - `config/settings.py:103–108`: prevent console email fallback in production. Preserve local demo behavior, but keep production password reset unavailable until SMTP is properly configured.
    - `README.md:29`: document reproducible installation using the tested `requirements.lock`.
    - `templates/500.html:2–14`: respect the active language and RTL while keeping the error page independent and safe.
    - `tests/test_constraints.py`: add focused database tests for RoomImage cover uniqueness, Offer discount bounds, and RoomBlock date ordering.

    Validate each finding independently and apply minimal valid fixes only.

    Preserve the approved architecture, scope, seed data and UI/UX decisions.

    Keep the known Pillow vulnerability and PDF text extraction limitation documented. Reassess them at their appropriate later gates.

    Rerun the relevant tests, Django checks, migrations check, Ruff and Bandit. Capture actual command exit codes, including when piping output through tail.

    Update STAGE_01_REPORT.md and PROMPT.md with the review and verified results. Correct the stale Stage 01 authorization checklist item in STAGE_00_PLAN.md.

    The GPT review was a static review of the sanitized ZIP, including a successful syntax parse of 55 Python files. It did not execute PostgreSQL, browser or application tests independently.


    Do not start Stage 02 or commit yet. Stop and report the results.

- Output summary (observed): all five findings accepted and fixed. Tests went from 6 failed / 44 passed (new tests, before fixes, exit 1) to 50 passed (exit 0), 95% coverage.
- Test commands and results: `pytest --cov`, `manage.py check`, `check --deploy`, `makemigrations --check`, `migrate --check`, `ruff check`, `ruff format --check`, `bandit` and `compilemessages`, each exit 0; lock file installed in a new environment, `pip check` exit 0.
- Files / changes: `apps/accounts/admin.py`, `apps/core/mail.py` (new), `config/settings.py`, `.env.example`, `templates/500.html`, `locale/ar/`, `README.md`, tests, `docs/STAGE_00_PLAN.md`, `docs/STAGE_01_REPORT.md`, `PROMPT.md`.
- Evidence: `docs/STAGE_01_REPORT.md`

### Run 14 — 2026-12-28 — Stage 01 approval and initial commit
- Tool: Claude Code (VS Code extension)
- Model: Claude Sonnet 5.6 (`claude-sonnet-5-6`)
- Stage / purpose: 01, record approval and commit
- Context / commit: no commits before this run
- Exact prompt submitted (sent as pasted text):

    Stage 01 is approved.

    Update the stale status paragraph in STAGE_00_PLAN.md.
    Mark the owner approval in STAGE_01_REPORT.md.

    Verify that secrets and local environment files are excluded from Git.

    Create the initial local Git commit with the message:
    "feat: complete ALMA project foundation"

    Record the commit hash and approval in the documentation.

    Do not push to a remote repository or start Stage 02 yet.


### Run 15 — 2026-12-29 — Stage 02a shared services
- Tool: Claude Code (VS Code extension)
- Model: Claude Sonnet 5.6 (`claude-sonnet-5-6`)
- Stage / purpose: 02a, availability, offer, pricing and stay-context services
- Context / commit: on `76cf604`, with the uncommitted run 14 hash edits
- Attached file: the stage 02 draft, identical to `prompts/02_SONNET_DISCOVERY_UI.md`
- Exact prompt submitted (sent as pasted text):

    Stage 01 is approved and committed. Proceed with Stage 02a only.

    Read CLAUDE.md, the current docs/, STAGE_00_PLAN.md,
    STAGE_01_REPORT.md and prompts/02_SONNET_DISCOVERY_UI.md.
    Inspect the existing repository and build on the current foundation.

    Implement the shared services for:
    - Room availability and date validation.
    - Guest capacity, active rooms and maintenance blocks.
    - Offer eligibility, selection and validation.
    - Decimal pricing, discounts and quote calculation.
    - Search and stay context according to the approved architecture.

    Follow all approved business rules, including Asia/Amman dates,
    half-open date ranges, three-decimal JOD pricing, ROUND_HALF_UP,
    explicit offer selection and no offer stacking.

    UI/UX amendment:
    Remove decorative photos from Help, Login and Register.
    Keep their layouts clean, functional and consistent with ALMA's
    visual identity. Update the relevant documentation.

    The 16 hotel images are available in ../ALMA_Photos/.
    Preserve the originals outside Git. Image optimization and
    discovery page implementation belong to Stage 02b.

    Run relevant tests on real PostgreSQL, including availability
    boundaries, maintenance blocks, capacity, offer conditions
    and price calculations. Run Django checks, migration checks,
    Ruff and Bandit.

    Preserve the existing architecture, dependencies and seed data.
    Do not create bookings, temporary holds or payment flows.
    Do not introduce new features.

    Document the implemented files, actual commands, test results,
    unresolved issues and assumptions in STAGE_02A_REPORT.md.
    Record genuine activity in PROMPT.md.

    Do not commit or start Stage 02b.
    Stop at the Stage 02a review gate.

- Output summary (observed): services, `StayForm`, Arabic messages and amendment A7 written. No views, templates, models, migrations or dependencies changed. Not committed; stage 02b not started.
- Test commands and results: baseline `pytest --cov` 50 passed; first run with new tests 2 failed / 128 passed (Arabic not yet added); final `pytest --cov` 130 passed, 97%, exit 0. `check`, `check --deploy`, `makemigrations --check`, `migrate --check`, `ruff check`, `ruff format --check`, `bandit`, `compilemessages`, `msgfmt --check` and `pip check` exit 0.
- Files / changes: `apps/rooms/` (`stay.py`, `availability.py`, `forms.py`), `apps/offers/services.py`, `apps/bookings/` (`pricing.py`, `quotes.py`, `draft.py`), tests, `locale/ar/`, `docs/UI_UX_SPEC.md`, `docs/STAGE_00_PLAN.md`, `docs/STAGE_02A_REPORT.md`, `PROMPT.md`.
- Evidence: `docs/STAGE_02A_REPORT.md`

### Run 16 — 2026-12-29 — Approve and commit 02a; stage 02b discovery pages
- Tool: Claude Code (VS Code extension)
- Model: Claude Sonnet 5.6 (`claude-sonnet-5-6`)
- Stage / purpose: record the 02a approval and commit; 02b
- Review noted by the owner: ChatGPT (GPT-6.2), report-based; it did not execute the 02a tests
- Exact prompt submitted (sent as pasted text):

    Stage 02a is approved based on the reported test results.

    I am using ChatGPT (GPT-6.2) as my review collaborator.
    The current review is report-based, not an independent
    execution of the Stage 02a tests.

    Image usage rights are confirmed. The two low-resolution
    covers have been replaced with high-resolution AI-generated
    versions in ../ALMA_Photos/.

    Validate any remaining assumptions against the approved specs.
    Ask me only if a genuine business decision is required.

    Commit Stage 02a, then proceed with Stage 02b using
    prompts/02_SONNET_DISCOVERY_UI.md and the approved plan.

    Implement all Stage 02b screens using the selected images,
    approved reference designs, responsive layouts, and EN/AR RTL.

    Run tests and browser checks, capture screenshots, and report
    the results. Stop for visual review before committing
    Stage 02b or starting Stage 03.

- Output summary (observed): 02a committed as `75f5006`. Stage 02b built: Home, Rooms and search, Room Details, Select Your Stay, Special Offers and offer details in EN/AR, with optimised photos. Not committed; stage 03 not started.
- Test commands and results: `pytest --cov` 159 passed, 97%; `smoke_discovery.py` 0 failures; `smoke_shell.py`, `check`, `check --deploy`, `makemigrations --check`, `migrate --check`, `ruff`, `bandit`, `msgfmt --check` and `collectstatic` exit 0. Visual defects found in screenshots were fixed and rechecked.
- Files / changes: views, templates, `apps/core/templatetags/`, `static/images/`, `static/js/app.js`, `assets/css/app.css`, seed photo attachment, `scripts/optimize_photos.py`, `scripts/smoke_discovery.py`, `tests/test_pages.py`, `locale/ar/`, `README.md`, `docs/STAGE_02B_REPORT.md`.
- Follow-up: owner visual review.
- Evidence: `docs/STAGE_02B_REPORT.md`, `output/screens/02b/`

### Run 17 — 2026-12-29 — Approve and commit 02b; stage 03 accounts and help
- Tool: Claude Code (VS Code extension)
- Model: Claude Sonnet 5.6 (`claude-sonnet-5-6`)
- Stage / purpose: record the 02b approval and commit; 03
- Exact prompt submitted (sent as pasted text):

    Stage 02b is approved to proceed.

    Final visual refinements will be reviewed after all
    functional stages are complete.

    Commit Stage 02b, then implement Stage 03 following
    prompts/03_SONNET_ACCOUNTS_HELP.md and the approved
    documentation, including amendment A7.

    Run the required tests and report actual results.
    Stop at the Stage 03 review gate.
    Do not start Stage 04.

- Output summary (observed): 02b committed as d5828e7. Stage 03 implemented; pytest 228 passed (97% coverage); accounts, discovery and shell browser checks passed; Django, migration, Ruff, Bandit and translation checks exit 0. Real email delivery unverified. Stopped at the stage 03 review gate, uncommitted (docs/STAGE_03_REPORT.md).

### Run 18 — 2026-12-29 — Approve and commit 03; stage 04 booking and payment
- Tool: Claude Code (VS Code extension)
- Model: Claude Sonnet 5.6 (`claude-sonnet-5-6`)
- Stage / purpose: record the 03 approval and commit; 04
- Exact prompt submitted (sent as pasted text):

    Stage 03 is approved to proceed. Commit Stage 03, then
    implement Stage 04 following
    prompts/04_SONNET_BOOKING_PAYMENT.md and the current
    approved documentation.

    Implement Checkout, Payment and Booking Confirmation,
    including:

    - Final server-side validation of availability, prices,
      offers and accepted terms.
    - PostgreSQL transactions, approved lock ordering,
      exclusion constraints and idempotency.
    - Pay at Hotel and simulated Online Payment.
    - Failed payment attempts, retries and method switching
      without duplicate bookings.
    - Booking and payment persistence with price snapshots.
    - Owner-protected bilingual PDF confirmation and the
      approved Share Confirmation behavior.

    Strictly follow STAGE_00_PLAN.md, including the resolved
    P1 corrections. Do not introduce temporary holds,
    real payment gateways or card data collection.

    Preserve the approved UI/UX, Arabic RTL, and existing
    functional behavior. Leave final visual refinements
    for the later review.

    Run the full relevant test suite on real PostgreSQL,
    including concurrency, duplicate submissions, price
    revalidation, payment failures and PDF access.

    Report actual results, known limitations and assumptions
    in STAGE_04_REPORT.md and update PROMPT.md.

    Do not commit Stage 04 or start Stage 05.
    Stop at the review gate.

- Output summary (observed): 03 committed as 884f8a7. Stage 04 implemented; pytest 298 passed (97% coverage); concurrency tests 20/20 runs; booking, accounts, discovery and shell browser checks passed; Django, migration, Ruff, Bandit, npm audit and translation checks exit 0; pip-audit reports the known Pillow CVE-2026-137940. Real-device sharing and email unverified. Stopped at the stage 04 review gate, uncommitted (docs/STAGE_04_REPORT.md).

### Run 19 — 2026-12-29 — Approve and commit 04; stage 05 My Bookings and admin
- Tool: Claude Code (VS Code extension)
- Model: Claude Sonnet 5.6 (`claude-sonnet-5-6`)
- Stage / purpose: record the 04 approval and commit; 05
- Exact prompt submitted (sent as pasted text):

    Stage 04 is approved based on the reported test results.
    Commit Stage 04, then implement Stage 05 following
    prompts/05_SONNET_ADMIN_BOOKINGS.md and the current
    approved documentation.

    Implement the complete My Bookings and Booking Details
    experience, including Upcoming, Past and Cancelled tabs,
    owner-only access, and valid confirmation sharing.

    Implement the branded Django Admin with the approved
    staff permissions and management functions for:
    - Bookings and payments.
    - Rooms, room types and maintenance blocks.
    - Offers, amenities and hotel settings.
    - Guests, staff and access permissions.

    Implement controlled check-in, check-out, cancellation,
    payment recording and simulated/manual refund actions
    according to the approved business rules.

    Preserve booking history and price snapshots.
    Enforce lock ordering, inventory constraints, permission
    checks and audit records. Fix cancelled-booking redirects
    and prevent sharing cancelled confirmations.

    Do not add guest self-cancellation, real money transfers,
    analytics dashboards or unapproved features.

    Run relevant PostgreSQL concurrency, authorization,
    transition and end-to-end tests in English and Arabic.

    Update STAGE_05_REPORT.md and PROMPT.md with actual results.
    Do not commit Stage 05 or start Stage 06.
    Stop at the review gate.

- Output summary (observed): committed 04 as `de4ee51`; built My Bookings, Booking Details and the staff admin with lifecycle actions. 350 tests passed (98% coverage), 20 of 20 concurrency runs passed, five browser scripts passed; `pip-audit` reports the known Pillow advisory. Browser screenshots led to four Arabic admin fixes. Admin field labels remain mostly English. Details in `docs/STAGE_05_REPORT.md`. Not committed; stage 06 not started.

### Run 20 — 2026-12-29 — Approve and commit 05; stage 06 QA and fixes
- Tool: Claude Code (VS Code extension)
- Model: Claude Sonnet 5.6 (`claude-sonnet-5-6`)
- Stage / purpose: record the 05 approval and commit; 06
- Exact prompt submitted (sent as pasted text):

    Stage 05 is approved based on the reported test results.
    Commit Stage 05, then implement Stage 06 following
    prompts/06_SONNET_QA_DEBUG.md and the approved documentation.

    Perform full functional QA across all guest pages,
    supporting screens and Django Admin.

    Verify:
    - All booking journeys and both payment methods.
    - Failed payments, retries, duplicate submissions and
      concurrent booking protection on real PostgreSQL.
    - Cancellation, refunds, maintenance and staff permissions.
    - Account security, booking ownership and PDF protection.
    - English and Arabic translations, RTL and responsive layouts.
    - Accessibility, navigation, forms, and error states.

    Complete Arabic admin translations, including field labels
    and column headings.

    Reassess the known Pillow advisory, photo-upload validation,
    production media handling and previously documented limitations.

    Fix verified defects and regressions. Do not redesign
    the interface or introduce new features. Final aesthetic
    changes require separate owner review.

    Run the relevant automated tests, browser checks,
    accessibility and dependency/security checks.

    Record actual results, unresolved issues and severity
    in docs/TEST_RESULTS.md and update PROMPT.md.

    Do not claim untested functionality has passed.
    Stop for final visual review before committing Stage 06
    or starting Stage 07.

- Output summary (observed): committed 05 as `d473cc6`; full QA of guest, supporting and admin pages in Chromium, Firefox and WebKit with axe and Lighthouse. Translated the Arabic admin labels and columns, fixed the Payments list links, viewer focus on WebKit, constraint error messages, admin accessibility gaps and an unbounded photo dimension. 362 tests passed (98% coverage), 20 of 20 concurrency runs passed, all browser scripts passed. Open release blockers: media not served with DEBUG off, no SMTP. Details in `docs/TEST_RESULTS.md`. Not committed; stage 07 not started.

## Phone preview opt-in (2026-12-29, Claude Sonnet 5.6, Claude Code)

- Prompts (exact): a pasted note describing a "Mobile Preview: Show" extension followed by "بعرف انو في هاي الطريقة", then "اوكي" in reply to: "بدك أضيف هالخيار بإعدادات Django للمشروع؟"
- Outcome: added `DJANGO_PREVIEW_FRAME`, honoured only with `DEBUG=True`, to allow framing for a local preview; `tests/test_preview_frame.py`; README note. The extension itself was not tried.

## UI refinement 01: themed staff admin (2026-12-29, Claude Sonnet 5.6, Claude Code)

- Tools: file, shell and PowerShell tools; pip; Playwright (Chromium, Firefox, WebKit); axe-core. No subagents, no web search for this task.
- Prompt (exact, pasted by the owner with no other text):

    Implement approved UI/UX refinement 01: ALMA Django Admin.

    Integrate Django Unfold using a compatible pinned version
    with the existing Django and Python environment.

    Redesign the admin presentation using:
    - A modern, clean light theme.
    - ALMA's existing ivory, beige, espresso and muted gold palette.
    - An organized sidebar grouped by hotel staff workflows.
    - Clear tables, filters, forms, icons and action buttons.
    - Responsive layouts, full English/Arabic support and RTL.

    Preserve all existing admin models, routes, permissions,
    staff actions, validation, audit records and business rules.

    Do not expose restricted menu items to unauthorized staff.
    Do not add dashboard analytics or new functionality.
    Do not modify the guest-facing website.

    Inspect compatibility with existing admin templates and
    custom actions. Update dependency pins and documentation.

    Rerun the relevant regression, permission, admin, security
    and browser tests. Capture English and Arabic screenshots.

    Record the changes and actual results in PROMPT.md and
    the QA report.

    Do not commit, start Stage 07 or apply any other visual
    refinements. Stop for visual approval.

- Outcome: django-unfold 0.113.0 integrated; paused before final re-verification. Not committed; stage 07 not started.
- Pause prompt (exact, pasted by the owner):

    Pause work safely for today. Stop any running background
    tests, preserve all code changes, and document completed
    work, the three accessibility issues, and remaining tests.

    Update PROMPT.md with the exact resume point.
    Do not commit, revert changes, or start another task.

### Resume point (2026-12-29)

Superseded by "UI refinement 01, resumed" below.

1. **State:** branch `main` at `d473cc6`. The working tree holds uncommitted Stage 06 QA, the phone preview opt-in and UI refinement 01 together. Nothing was reverted. The tree just before the refinement is git object `28e23d48a3db26f97ec2a0a5576d5cffdee1cf30`.
2. **Next action:** on the current code, run `pytest --cov`; then `smoke_stays.py` in Firefox and WebKit (`SMOKE_BROWSER`), `qa_audit.py`, Ruff, `check --deploy`, `collectstatic`, and retake the admin screenshots. Browser scripts need a fresh throwaway database each, never the development one.
3. **Then:** finish the "Remaining before approval" list in `docs/TEST_RESULTS.md`, update its results table, and stop for the owner's visual approval.
4. **Open:** accessibility issues A1 to A3 in that section; do not start them or Stage 07 without the owner's word.

## UI refinement 01, resumed: accessibility fixes and final verification (2026-12-29, Claude Sonnet 5.6, Claude Code)

- Tools: file and shell tools; Playwright (Chromium, Firefox, WebKit); axe-core; pytest. No subagents, no web search.
- Prompt (exact):

    Resume from last saved checkpoint.

    Read PROMPT.md and check the current git status.
    Continue the unfinished Django Unfold accessibility fixes
    and complete the remaining QA and regression tests.

    Preserve all existing changes and functionality.
    Do not restart the implementation from scratch.
    Do not commit or start any other UI refinements yet.

    Stop and provide the final verification report.

- Follow-up prompts (exact): "continue but i want run code for website and for the admin dashboard"; "okay continue what you wad doing or you finished?"; "continue"
- Outcome: A1 to A3 fixed, plus keyboard access to the modal form and two unnamed photo links; `scripts/smoke_admin_a11y.py` added. 380 tests passed (98% coverage); keyboard check 212 / 0 and admin journey 363 / 0 in three engines. Also started the development server on port 8000 at the owner's request. Details in `docs/TEST_RESULTS.md`. Not committed; stage 07 not started; waiting for visual approval.

## Approval, Arabic brand name and phase closure (2026-12-29, Claude Sonnet 5.6, Claude Code)

- Tools: file and shell tools; Playwright (Chromium, Firefox, WebKit); axe-core; pytest; git. No subagents, no web search.
- Prompt (exact, pasted by the owner with `docs/TEST_RESULTS.md` selected in the editor; "continue" followed once during the run):

    Stage 06 and UI Refinement 01 (Django Unfold Admin)
    are approved for the local demo.

    Before closing this phase, complete the following:

    1. Arabic Brand Name
    - Standardize the Arabic brand name throughout the project.
    - Use "ألمى" instead of "ألما" in all Arabic UI text,
      admin branding, translations, hotel-owned content,
      PDF confirmations, and documentation.
    - Keep the English brand name ALMA unchanged.
    - Do not modify booking references, identifiers,
      or existing customer data.
    - Recompile translations and verify the affected pages
      and PDF confirmations.

    2. Documentation and Final Verification
    - Update TEST_RESULTS.md to distinguish the historical
      362 tests from the latest 380 passing tests.
    - Correct outdated statements about the admin redesign.
    - Explain the nine remaining audit findings and the
      109 English strings reported on Arabic pages.
    - Confirm that truncated email addresses remain
      accessible in full.
    - Preserve all documented release blockers and
      known limitations.
    - Update PROMPT.md and all relevant project records.
    - Rerun the checks affected by the final changes and
      document the actual results.

    3. Git and Phase Closure
    - Check Git status.
    - Ensure secrets, environment files, local data,
      database dumps, and generated QA artifacts are excluded.
    - Commit Stage 06 and UI Refinement 01 locally.

    4. Scope Restrictions
    - Do not push.
    - Do not start Stage 07.
    - Do not begin any guest UI redesign.
    - Do not start Interactive Web Design or Motion Design.
    - Do not begin Android development.
    - The Arabic brand-name correction from "ألما" to "ألمى"
      is the only permitted guest-facing text change.
    - Preserve all existing business logic, permissions,
      architecture, and functionality.

    5. Final Report
    Provide:
    - A summary of the completed changes.
    - Actual verification and test results.
    - The final local commit hash.
    - Remaining known issues and public release blockers.
    - Confirmation that Stage 06 and UI Refinement 01
      are complete.

    Stop and wait for the next instructions.

- Outcome: Arabic name changed to ألمى (two existing booking snapshots left as recorded); sidebar e-mail tooltip added; `docs/TEST_RESULTS.md` brought up to date. 381 tests passed (98% coverage), all browser scripts passed in three engines, one open dependency advisory (Pillow). Committed locally; not pushed; stage 07 not started.

## Run 21 — 2026-12-30 — UI refinement 02: guest interface

- Tool/model: Claude Code, Claude Sonnet 5.6. Stage: UI refinement 02.
- Actual prompt (pasted by the owner, copied from the session transcript):

    Implement UI Refinement 02: ALMA Guest Interface
    Visual and UX Improvements.

    Baseline: commit 9d98e68.
    Stage 06 and UI Refinement 01 are complete.

    Read the existing project specifications, UI/UX decisions,
    architecture, security documentation, and TEST_RESULTS.md
    before starting.

    Implement the following refinements across all existing
    guest-facing screens.

    ========================================
    1. GLOBAL DESIGN SYSTEM
    ========================================

    - Maintain ALMA's luxury boutique hotel identity.
    - Use the existing warm ivory, beige, espresso brown,
      and muted gold palette.
    - Preserve the existing hotel photography, branding,
      typography direction, and approved content.
    - Use ALMA in English and "ألمى" in Arabic.
    - Refine typography, spacing, alignment, borders,
      shadows, icons, buttons, and form controls.
    - Reduce heavy white cards, excessive rounded corners,
      and unnecessary shadows where appropriate.
    - Maintain clear visual hierarchy and consistent styling.
    - Preserve the existing mobile bottom navigation.
    - Position the footer at the bottom of short pages
      using layout rather than a fixed overlay.
    - Preserve all existing responsive functionality.
    - Do not introduce decorative elements or unnecessary
      text that adds no value to the user experience.

    ========================================
    2. LANGUAGE SWITCH
    ========================================

    Replace the current guest-facing language button with
    a compact segmented language toggle:

    EN | عربي

    - Clearly indicate the active language using an
      espresso-brown background.
    - Switch languages with a single interaction.
    - Preserve the current page, booking context,
      and existing form-state behavior.
    - Support full RTL and LTR layouts.
    - Apply consistently across guest interfaces,
      including authentication and account screens.
    - Maintain keyboard and screen-reader accessibility.

    ========================================
    3. GLOBAL ERROR AND SUCCESS STATES
    ========================================

    Create consistent validation and feedback styles.

    Blocking errors must use a clear, accessible red,
    such as #B42318, rather than muted brown.

    - Display errors near the relevant fields.
    - Add a red field border where appropriate.
    - Use readable messages and meaningful error icons.
    - Move focus to the first invalid field when appropriate.
    - Ensure errors outside the viewport are brought
      into view after submission.
    - Clear errors when the relevant issue is corrected
      and validation confirms the correction.
    - Do not rely on color alone.
    - Use consistent green success feedback.

    This applies to registration, authentication, checkout,
    payment, profile editing, date validation, password
    validation, and other existing guest forms.

    Preserve all server-side validation and security checks.

    ========================================
    4. HOME PAGE
    ========================================

    Refine Home toward an elegant, editorial luxury hotel
    website rather than a collection of generic cards.

    - Use the existing dusk hero photograph.
    - Create a full-width, immersive desktop hero.
    - Visually integrate the desktop header with the hero.
    - Maintain sufficient navigation and text contrast.
    - Avoid excessive dark overlays that obscure the image.
    - Preserve the existing hero heading and subtitle.
    - Integrate the booking bar with the lower hero area.
    - On desktop, arrange check-in, check-out, guests,
      and Check Availability horizontally where space allows.
    - Preserve the existing mobile-friendly booking form.
    - Do not introduce a room-count field.
    - Improve Rooms & Suites presentation.
    - Make Exclusive Offers more visually prominent.
    - Give The ALMA Experience a refined editorial layout
      using the existing selected photos and content.
    - Refine the footer with the ALMA identity and
      existing useful navigation and contact links.
    - Preserve the existing sections and their order.
    - Do not add testimonials, new services, or new sections.

    ========================================
    5. ROOMS & SUITES / SEARCH RESULTS
    ========================================

    Refine the reusable room cards.

    - Use prominent, wide room photographs.
    - Use modest corner rounding and lighter card styling.
    - Integrate card backgrounds with the ivory page palette.
    - Increase the visual prominence of room names.
    - Add a short, accurate room description.
    - Use consistent guest-capacity and room-area icons.
    - Add a subtle divider before price information.
    - Refine View Details into an elegant directional action.
    - Align prices and actions across cards even when
      descriptions have different lengths.
    - Add only the previously requested subtle hover styling.
    - Preserve current browsing, search, availability,
      and offer contexts.

    Apply the same visual language to Home room cards,
    Rooms, and relevant search results.

    Do not introduce new filters or sorting features.

    ========================================
    6. ROOM DETAILS
    ========================================

    Improve desktop space utilization.

    Desktop:
    - Keep the large image gallery and thumbnails on one side.
    - Place the room name, description, specifications,
      amenities, price, and Select Dates action on the other.
    - Maintain a balanced layout without excessive empty space.

    Mobile:
    - Preserve the current stacked layout.
    - Preserve the existing sticky bottom booking action.
    - Keep the gallery experience unchanged.

    Important:
    - Preserve the existing horizontal gallery scrollbar.
    - Preserve swipe, thumbnails, full-screen viewing,
      image counters, and keyboard navigation.
    - Do not remove or replace the existing gallery controls.

    ========================================
    7. SELECT YOUR STAY
    ========================================

    Before availability is checked, retain a clear,
    focused stay-selection form.

    After successful availability checking:

    Desktop:
    - Use a two-column layout.
    - Place date selection, guest selection, availability
      feedback, and offer selection in the first column.
    - Place Your Stay Summary, the total price, and Book Now
      in the second column.

    Mobile:
    - Preserve the existing vertical sequence and scrolling.

    Refine the form, cards, borders, and shadows.

    Preserve all pricing calculations, offer eligibility,
    availability checks, selected dates, and booking notices.

    ========================================
    8. BOOKING STEPPER
    ========================================

    Create a consistent three-step progress indicator:

    Checkout -> Payment -> Confirmation

    - Use clear numbered or completed step indicators.
    - Distinguish active, completed, and upcoming stages.
    - Show all stages completed on successful confirmation.
    - Support RTL and LTR.
    - Do not make unavailable stages navigable.
    - Keep the stepper compact on mobile.

    ========================================
    9. CHECKOUT
    ========================================

    Desktop:
    - Use a two-column layout.
    - Guest details and special requests in the main column.
    - Room details, booking dates, price summary, terms
      acceptance, and Continue to Payment in the other.

    Mobile:
    - Preserve the current stacked layout and reading order.

    Additional refinements:
    - Apply the shared booking stepper.
    - Improve the terms checkbox touch target.
    - Preserve account-data prefill.
    - Apply consistent blocking-error feedback.
    - Preserve entered details when using the existing
      terms links and booking-edit functionality.
    - Preserve terms acceptance and all revalidation.

    Do not change the checkout business logic.

    ========================================
    10. PAYMENT
    ========================================

    - Apply the shared booking stepper.
    - On desktop, organize payment methods and the booking
      summary into a balanced two-column layout.
    - Preserve the existing mobile arrangement where it
      remains readable; allow stacking on narrow screens.
    - Improve the selected payment option with a subtle
      beige background and a clearly distinguishable border.
    - Align the payment cards and radio controls.
    - Make the entire payment-option label easy to select.
    - Use a payment-card icon rather than a phone icon
      for simulated online payment.
    - Clearly distinguish the amount due now from the
      amount due at the hotel.
    - Preserve the explicit simulated-payment disclaimer.
    - Preserve payment validation, failure, retry,
      concurrency, and duplicate-submission protections.

    Do not integrate a real payment gateway.

    ========================================
    11. BOOKING CONFIRMATION
    ========================================

    Keep the centered confirmation layout.

    - Use the completed booking stepper.
    - Refine the green success indicator.
    - Apply a warm beige background to the booking
      reference card.
    - Preserve the existing copy-reference functionality
      and green "Reference copied" feedback.
    - Slightly increase room-image prominence on desktop.
    - Improve payment-status and amount presentation.
    - Arrange View My Bookings and Share Confirmation
      horizontally on desktop where space permits.
    - Keep the actions vertically stacked on mobile.
    - Preserve all confirmation details, PDF functionality,
      ownership protections, and sharing behavior.

    ========================================
    12. MY BOOKINGS
    ========================================

    - Add a small room thumbnail to each booking card,
      using the existing room photography.
    - Improve the information hierarchy and alignment.
    - Use clear, consistent status badges:
      confirmed: green;
      checked in: blue/informational;
      completed: neutral;
      cancelled: red.
    - Preserve the existing status definitions.
    - Refine Upcoming, Past, and Cancelled tabs.
    - Use a more compact horizontal arrangement on desktop.
    - Preserve mobile-friendly booking cards and
      the existing bottom navigation.
    - Preserve booking details, prices, payment information,
      references, and permitted actions.

    ========================================
    13. BOOKING DETAILS
    ========================================

    Desktop:
    - Use a balanced two-column layout.
    - Main column: booking reference, status, room details,
      stay information, price, payment summary, and sharing.
    - Secondary column: guest details, special requests,
      hotel contact options, and cancellation information.

    Mobile:
    - Preserve the current stacked layout.

    Additional refinements:
    - Reuse the confirmation reference-card styling.
    - Add clear labels and suitable icons to guest details.
    - Use "Need help with your booking?" for the contact
      section, with an appropriate Arabic translation.
    - Preserve cancellation rules, contact details,
      and booking ownership restrictions.

    ========================================
    14. EMPTY STATES
    ========================================

    Create a consistent empty-state design.

    - Use simple muted-gold icons.
    - Show concise, meaningful titles and descriptions.
    - Improve spacing and alignment.
    - Preserve the existing Explore Rooms action
      where it is already relevant.
    - Apply to empty booking tabs and other relevant
      existing guest screens.

    Do not add large decorative images or unrelated actions.

    ========================================
    15. SPECIAL OFFERS
    ========================================

    - Preserve the three existing offers and their photos.
    - Display the discount prominently over each image
      using a restrained muted-gold badge.
    - Apply the refined room-card visual language.
    - Make Book with This Offer the primary action.
    - Present Offer Details as an elegant secondary
      directional link with an accessible touch target.
    - Maintain consistent card heights and action alignment.
    - Preserve all existing offer terms and booking routes.

    ========================================
    16. OFFER DETAILS
    ========================================

    Desktop:
    - Place the existing offer image beside the offer
      title, discount, description, terms, and booking action.

    Mobile:
    - Preserve the current stacked layout.

    Improve image presentation, spacing, and discount styling.

    Keep all offer terms complete.
    Do not change discounts, eligibility, pricing,
    or offer-selection logic.

    ========================================
    17. MY ACCOUNT
    ========================================

    - Refine the profile summary and initials avatar.
    - Group existing account options into:
      Account Settings;
      Support & Information;
      Administration, when authorized.
    - Add consistent muted-gold icons and directional arrows.
    - Use the shared EN | عربي language toggle.
    - Refine Log Out with an accessible red text/icon style.
    - Preserve the current mobile bottom navigation.
    - Hotel Administration must remain visible only
      to properly authorized users.

    Do not change permissions or account functionality.

    ========================================
    18. EDIT PROFILE / CHANGE PASSWORD
    ========================================

    Preserve the simple, focused form layouts.

    Edit Profile:
    - Refine field, button, error, and success styling.
    - Show the current-password field when required for
      changing the email address.
    - Keep the server-side password requirement unchanged.
    - Maintain a usable fallback without JavaScript.
    - Preserve all existing security protections.

    Change Password:
    - Present existing password requirements as a concise,
      readable checklist.
    - Provide immediate feedback for locally verifiable
      requirements without implying server-side acceptance.
    - Preserve password visibility controls.
    - Preserve all server-side password validators.

    ========================================
    19. LOGIN / SIGN UP / PASSWORD RESET
    ========================================

    Keep the existing simple, photo-free layouts.

    Login:
    - Align Forgot Password with the logical end of the
      password field, respecting RTL and LTR.
    - Improve Sign Up link visibility.

    Sign Up:
    - Reuse the password-requirements presentation.
    - Improve the terms checkbox touch target.
    - Clearly display password-mismatch errors.

    Password Reset:
    - Preserve neutral account-existence-safe feedback.
    - Preserve the current notice when email is unavailable.

    Apply the shared language toggle, form styling,
    and error-feedback system across these screens.

    Do not add social login or new authentication methods.

    ========================================
    20. HELP & CONTACT
    ========================================

    Preserve the existing vertical layout and
    "We're here for you." heading.

    - Keep the existing contact details and FAQ content.
    - Add appropriate directional indicators to links.
    - Make contact rows appropriately actionable using
      configured phone, email, and existing map destinations.
    - Preserve the FAQ accordion.
    - Use plus/minus expanded-state indicators.
    - Apply a subtle beige background to expanded questions.
    - Preserve keyboard navigation and accessible states.
    - Refine the Hotel Policies links.

    Do not add photos, maps requiring new services,
    or new support functionality.

    ========================================
    21. TERMS & CONDITIONS / PRIVACY POLICY
    ========================================

    Keep these pages exactly as approved:

    - Preserve their current continuous text layout.
    - Preserve all existing content.
    - Do not split content into new sections.
    - Do not add accordions, badges, images,
      or additional headings.
    - Only apply the short-page footer positioning fix
      and necessary shared shell styling.

    ========================================
    22. RESPONSIVENESS AND ACCESSIBILITY
    ========================================

    - Preserve the existing mobile experience throughout.
    - Desktop improvements must not break mobile layouts.
    - Check English and Arabic at representative mobile,
      tablet, and desktop widths.
    - Preserve keyboard navigation, visible focus,
      meaningful labels, readable contrast, and touch targets.
    - Avoid text clipping and horizontal page overflow.
    - Preserve relevant no-JavaScript fallbacks.
    - Reuse shared templates and CSS rather than duplicating
      per-page styling.
    - Preserve image quality and optimize existing assets
      where necessary without replacing approved photos.

    ========================================
    23. SCOPE RESTRICTIONS
    ========================================

    This is a guest-facing visual and usability
    refinement, not a business-logic rewrite.

    - Do not redesign the admin again.
    - Do not change database models or booking rules
      unnecessarily.
    - Do not change permissions, pricing, availability,
      payments, cancellation, or refund logic.
    - Do not modify historical customer records.
    - Do not add new pages or features.

    Interactive Web Design and Motion Design will be
    implemented as a separate refinement.

    Do not introduce scroll animations, page transitions,
    parallax, animation libraries, or an overall motion
    system in this phase.

    Do not implement Android, iOS, or onboarding screens.
    The approved native-app onboarding will be handled
    during the later Android release phase.

    Do not start Stage 07 or public deployment work.

    ========================================
    24. EFFICIENT QA AND VERIFICATION
    ========================================

    Use focused, risk-based verification for this phase.

    - Establish a baseline before editing.
    - Run the relevant tests for each affected group
      of functionality.
    - Check representative desktop and mobile screenshots
      in English and Arabic.
    - Verify booking, authentication, gallery, offers,
      account forms, and navigation after the changes.
    - Run relevant accessibility checks and static checks.
    - Capture actual test results and exit codes.
    - Correct genuine regressions before presenting
      the work for review.

    Avoid repeatedly running the entire three-browser
    matrix and full page audit after every visual edit.

    Use broader testing where the risk justifies it.
    The final comprehensive regression, browser matrix,
    accessibility audit, and performance verification
    will follow the separate Motion Design refinement.

    ========================================
    25. DOCUMENTATION AND REVIEW GATE
    ========================================

    Update the relevant UI/UX specifications,
    PROMPT.md, and QA documentation.

    Create:
    docs/UI_REFINEMENT_02_REPORT.md

    Include:
    - A screen-by-screen implementation summary.
    - Shared design-system changes.
    - Actual verification results.
    - Remaining issues and any deviations.
    - Desktop and mobile screenshots in both languages.

    Save screenshots in a dedicated output/screens
    subfolder excluded from Git.

    Preserve all known public-release blockers and
    documented limitations.

    Complete the approved refinements and stop at the
    visual review gate.

    Do not commit or push until the visual review
    has been completed and approval is given.

- Outcome: implemented; 388 tests passed (98% coverage); guest browser journeys and axe checks passed. Evidence: `docs/UI_REFINEMENT_02_REPORT.md`, `output/screens/ui02/`. Not committed or pushed: waiting for visual review.

## Run 24 — 2026-12-30 — The ALMA Experience content and photos (UI refinement 02)

- Tool/model: Claude Code, Claude Sonnet 5.6. Stage: UI refinement 02, visual review.
- Actual prompt (pasted by the owner with three attached PNG photos, copied from the session transcript):

    Continue UI Refinement 02 with the final approved
    changes to The ALMA Experience section on the Home page.

    I am happy with the current guest interface redesign,
    including the new footer and the existing Experience
    section layout.

    However, I have selected new images, facility names,
    and marketing content for this section.

    I am attaching three new owner-approved PNG images.
    Use these exact images to replace the existing Experience
    images according to the mapping below.


    1. APPROVED CONTENT

    Section title:
    EN: The ALMA Experience
    AR: تجربة ألمى

    Section subtitle:
    EN: Thoughtfully curated spaces to make every moment of your stay exceptional.
    AR: مساحات صُممت بعناية لتجعل كل لحظة من إقامتك استثنائية.


    First experience:

    EN: Signature Restaurant
    AR: مطعم ألمى

    EN description:
    A refined dining experience featuring local and international cuisine, with stunning views of Amman.

    AR description:
    تجربة طعام راقية تجمع بين الأطباق المحلية والعالمية، مع إطلالة خلّابة على مدينة عمّان.


    Second experience:

    EN: Spa & Bath
    AR: السبا والحمّام

    EN description:
    A peaceful space to relax, refresh, and enjoy a moment of calm.

    AR description:
    مساحة هادئة للاسترخاء وتجديد النشاط والاستمتاع بلحظات من الراحة.


    Third experience:

    EN: ALMA Lounge
    AR: لاونج ألمى

    EN description:
    A welcoming space to meet, connect, and enjoy a coffee in an elegant atmosphere.

    AR description:
    مساحة تجمع بين الأناقة والراحة، مثالية للقاءات وتبادل الأحاديث والاستمتاع بالقهوة.

    Use the approved content exactly in both languages.


    2. NEW APPROVED IMAGES

    Use the three attached PNG files as follows:

    - ALMA-Signature-Restaurant.png
      Use for Signature Restaurant.

    - ALMA-Spa-and-Bath.png
      Use for Spa & Bath.

    - ALMA-Executive-Lounge.png
      Use for ALMA Lounge, despite the original filename.

    These are the final owner-approved images.

    Do not generate alternative images, retouch them,
    or change their lighting, colors, or composition.

    Optimize the images to WebP for web performance
    while preserving their visual quality.

    Retain the original PNG files separately.
    Do not remove existing assets used elsewhere
    in the project.


    3. LAYOUT AND VISUAL DESIGN

    Preserve the existing editorial layout on desktop:

    - Signature Restaurant: large featured image.
    - Spa & Bath: upper secondary image.
    - ALMA Lounge: lower secondary image.

    Add the approved subtitle beneath the section title.

    Maintain the existing luxury visual identity, colors,
    image proportions, spacing, and typography hierarchy.

    Use appropriate and consistent gold Lucide icons:

    - Restaurant: Utensils
    - Spa: Flower2
    - Lounge: Coffee

    Maintain responsive behavior across desktop,
    tablet, and mobile.

    Ensure correct layout, alignment, and reading order
    in both English and Arabic (RTL).

    On mobile, display the three experiences vertically
    in the same content order.

    Ensure responsive image cropping does not hide
    important visual details.


    4. FUNCTIONAL SCOPE

    The Experience section remains informational
    and promotional only.

    Do not add:

    - View More buttons.
    - Separate facility detail pages.
    - Gym or fitness facilities.
    - Facility booking functionality.
    - Additional navigation items.

    Preserve the existing admin-managed content workflow,
    if applicable.

    Do not introduce unnecessary database changes
    or overwrite unrelated existing data.

    Do not change unrelated guest screens, the approved
    footer, admin design, booking logic, pricing, payments,
    availability, authentication, or permissions.


    5. ACCESSIBILITY AND PERFORMANCE

    Ensure:

    - Meaningful localized image alt text.
    - Semantic heading hierarchy.
    - Accessible decorative icons.
    - Readable text and sufficient contrast.
    - Responsive image sizing.
    - Appropriate lazy loading.
    - No unexpected layout shifts.
    - No horizontal overflow.
    - Consistent English and Arabic presentation.

    Do not introduce new animations or motion effects
    at this stage.

    Interactive Web Design and Motion Design will be
    handled in a separate phase.


    6. VERIFICATION AND DOCUMENTATION

    Run focused tests relevant to the modified section.

    Capture updated Home page screenshots in both
    English and Arabic at:

    - 390 px
    - 768 px
    - 1440 px

    Verify the new images, approved content,
    responsive layout, RTL behavior, and accessibility.

    Update UI_REFINEMENT_02_REPORT.md and PROMPT.md
    to document the approved images, content, changes,
    and verification results.

    Preserve all existing documented release blockers
    and known limitations.

    Report:
    - Modified files.
    - Image optimization results.
    - Verification results.
    - Screenshots.
    - Any remaining issues.

    Do not commit or push.
    Do not start Stage 07, Motion Design,
    or Android development.

    Stop and wait for my visual approval.

- Outcome: new owner photos, names, descriptions, subtitle and Coffee icon on Home; local demo database updated. 390 tests passed; Home checked in English and Arabic (no overflow, console error or axe violation); `smoke_discovery.py` in Chromium 0 failures. Evidence: `docs/UI_REFINEMENT_02_REPORT.md`, `output/screens/ui02/experience/`. Not committed or pushed: waiting for visual approval.

## Run 25 — 2026-12-30 — Room type names and language dropdown (UI refinement 02)

- Tool/model: Claude Code, Claude Sonnet 5.6. Stage: UI refinement 02, visual review.
- Actual prompt (pasted by the owner, copied from the session transcript):

    Two additional changes for UI Refinement 02:

    1. Rename the existing room types throughout the project:

    - Deluxe Room → Classic Room | غرفة كلاسيك
    - Executive Room → Premium Room | غرفة بريميوم
    - ALMA Suite | جناح ألمى remains unchanged.

    Update the names consistently in the UI, admin, translations,
    and seed data without changing room IDs, prices, inventory,
    booking logic, or historical booking records.

    2. Replace the current segmented language switcher with
    a minimal, elegant dropdown:

    - Globe icon + EN/AR + small downward chevron.
    - Subtle border and rounded corners.
    - Dropdown options: English and العربية.
    - Gold checkmark beside the selected language.
    - Transparent with white text on the hero.
    - Dark brown text on regular headers.
    - Consistent across desktop and mobile, including RTL
      and keyboard accessibility.

    Preserve all other approved changes.

    Run focused tests and update the project documentation.

    Do not commit, push, or start the next phase.

- Outcome: room types renamed to Classic Room and Premium Room; segmented toggle replaced by a dropdown. 392 tests passed; menu checked in Chromium, Firefox and WebKit; guest browser journeys in Chromium passed. Evidence: `docs/UI_REFINEMENT_02_REPORT.md`, `output/screens/ui02/`. Not committed or pushed.

## Run 26 — 2026-12-30 — Room addresses, test bookings, approval and commit (UI refinement 02)

- Tool/model: Claude Code, Claude Sonnet 5.6. Stage: UI refinement 02, closure.
- Actual prompt (pasted by the owner, copied from the session transcript):

    All existing local bookings are test bookings.
    Update their stored room names to Classic Room
    and Premium Room in both English and Arabic.

    Also update the room URL slugs to:

    - /rooms/classic-room/
    - /rooms/premium-room/

    Redirect the old URLs to the new ones.

    Keep ALMA Suite unchanged and preserve all booking
    references, room IDs, prices, and other booking data.

    UI Refinement 02 is approved.

    Run only focused tests for these final changes.
    Do not rerun the full test suite or full screenshot audit.

    Update the relevant documentation, check Git status,
    ensure secrets and local data are excluded, and commit
    UI Refinement 02 locally.

    Report the commit hash and any remaining issues.

    Do not push or start the next phase. Stop and wait.

- Outcome: room addresses renamed with 301 redirects; room names on two local test bookings updated (no other field changed); 295 focused tests and `smoke_discovery.py` (Chromium) passed. Approved by the owner and committed locally; not pushed.

## Run 27 — 2026-12-30 — Hero text position and Arabic spelling (UI refinement 02 follow-up)

- Tool/model: Claude Code, Claude Sonnet 5.6. Stage: UI refinement 02, follow-up.
- Actual prompt (pasted by the owner, copied from the session transcript):

    Two final minor corrections to UI Refinement 02:

    1. Move the Home page hero title and subtitle upward
       to approximately the vertical center of the hero image.
       Preserve their horizontal alignment, hero image size,
       header, and booking bar position.

    2. Correct the Arabic spelling in the two existing
       ALMA Suite test bookings to "جناح ألمى".

    Run focused checks only, update the documentation,
    and create a local follow-up commit.

    Do not push or start the next phase.

- Outcome: hero title and subtitle centred vertically; old Arabic spelling corrected on the two local ALMA Suite test bookings. Focused checks passed. Committed locally; not pushed.

## Run 29 — 2026-12-30 — UI refinement 03: interactive web and motion design

- Tool/model: Claude Code, Claude Sonnet 5.6. Stage: UI refinement 03.
- Actual prompt (pasted by the owner, copied from the session transcript):

    Start UI Refinement 03: Interactive Web Design & Motion Design.

    Preserve the approved ALMA Hotel design, layout, typography,
    colors, images, content, and existing functionality.

    Introduce a refined and cohesive motion system that reflects
    a modern luxury boutique hotel.

    Implement:

    1. Hover Effects
    - Subtle image zoom on room, offer, and Experience images.
    - Smooth gold border and shadow transitions on cards.
    - Elegant navigation underline and link transitions.
    - Refined button hover and pressed states.

    2. Scroll Animations
    - Gentle fade-in and upward reveal of homepage sections.
    - Subtle staggered reveals for room and offer cards.
    - Animate elements once, without repetitive effects.

    3. Hero Section
    - Smooth entrance animation for the title and subtitle.
    - Subtle cinematic image movement without changing
      the approved composition or text position.

    4. Page Transitions
    - Smooth, lightweight transitions between guest pages,
      using progressive enhancement and browser fallbacks.
    - No artificial loading delays.

    5. Micro-interactions
    - Language dropdown and FAQ accordion transitions.
    - Gallery and tab transitions.
    - Subtle feedback for form validation, selections,
      buttons, and booking confirmation.

    Use consistent, natural easing and appropriate durations.
    Avoid excessive movement, bouncing, flashing, distracting
    effects, aggressive parallax, and unnecessary animations.

    Prioritize CSS and lightweight JavaScript.
    Maintain performance, responsive behavior, Arabic RTL,
    keyboard accessibility, and prefers-reduced-motion support.

    All content and functionality must remain accessible
    with animations disabled or JavaScript unavailable.

    Do not modify business logic, the admin interface,
    or previously approved UI decisions.

    Run focused verification across supported browsers
    and screen sizes. Document the implemented effects,
    accessibility considerations, and test results.

    Update PROMPT.md and create UI_REFINEMENT_03_REPORT.md.

    Do not commit, push, start Stage 07, or begin Android
    development until I approve the result.

- Outcome: motion system implemented in CSS and a small script. Motion, discovery and refinement browser checks passed in Chromium, Firefox and WebKit; other guest journeys passed in Chromium; 162 screen captures with no problems; 105 focused tests passed. Evidence: `docs/UI_REFINEMENT_03_REPORT.md`. Not committed or pushed: waiting for approval.

## Run 30 — 2026-12-30 — Motion approval, international phone input and commit

- Tool/model: Claude Code, Claude Sonnet 5.6. Stage: UI refinement 03.
- Actual prompt (pasted by the owner, copied from the session transcript):

    UI Refinement 03 (Motion Design) is approved.

    One final usability improvement:

    Replace all guest phone number inputs with a standard
    international phone input with a searchable country
    code selector.

    Default to Jordan (+962), validate according to the
    selected country, and store numbers in E.164 format.

    Preserve existing phone numbers and each field's
    required or optional status.

    Use a reusable component consistent with the ALMA design,
    supporting English, Arabic, RTL, accessibility, and mobile.

    Run focused tests only and update the documentation.

    Commit UI Refinement 03 and the phone input improvement
    locally, ensuring secrets and local data are excluded.

    Report the commit hash and remaining issues.

    Do not push or start Stage 07. Stop and wait.

- Outcome: UI refinement 03 approved; searchable country phone input added with server-side validation and E.164 storage (`intl-tel-input`, `phonenumbers`). Focused tests passed. Committed locally; not pushed.

## Run 31 — 2026-12-30 — Stage 07: closure of the local demo release

- Tool/model: Claude Code, Claude Sonnet 5.6. Stage: 07. The draft `prompts/07_SONNET_RELEASE.md` was not sent.
- Actual prompt (pasted by the owner, copied from the session transcript):

    Close Stage 07 for the local demo release.

    Finalize the existing README.md, PROMPT.md, and project
    documentation. Record the known limitations.

    Do not run additional tests, reinstall dependencies,
    rebuild the project, or make functional or UI changes.

    Check Git status, ensure secrets and local data are
    excluded, and commit the final documentation locally.

    Report the commit hash and stop.

- Outcome: documentation finalized and known limitations recorded in `docs/STAGE_07_REPORT.md`; no tests, installs, builds or code changes. Committed locally; not pushed.

