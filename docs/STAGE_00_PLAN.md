# ALMA Hotel Amman: stage 00 architecture, UX and QA review

## Context

The kit holds nine specs, ten reference images and staged prompts. There is no code and no git repository yet. This review settles the design before stage 01, because the custom user model, booking constraints and lock order are expensive to change later.

**Status:** finalised with the owner's clarifications. D1 to D8 are approved (section 6). The stage 00 review is complete and its findings are resolved here. Amendments A1 to A6 are approved and applied to the specifications, and a final focused review found all six P1 corrections resolved. The owner authorised stage 01 on 2026-12-28 and approved it after the GPT review fixes; see `STAGE_01_REPORT.md`. Stage 02a was authorised on 2026-12-29; see `STAGE_02A_REPORT.md`.

**Verdict:** the specs are buildable as written. The main gaps are missing schema fields, an idempotency race, consequences of the cancellation rule, and screens with no visual reference. Nothing below adds a page or feature, and all approved UI/UX requirements and business rules stay unchanged.

**Owner decisions**

| Topic | Decision | Still open |
|---|---|---|
| Pages | 12 core pages are the final scope | Evaluator agreement with 12 is not confirmed |
| Photos | Owner supplies them before stage 02 | Files and usage rights |
| Hosting, SMTP | Neither; tested local demo, reset emails go to the console | Live deployment and real email stay "not verified" |

---

## 1. UX and acceptance review

### The 12 pages

| # | Page (test) | Reference | Corrections and gaps to settle in the build |
|---|---|---|---|
| 1 | Home (UI01) | 01 | Remove the header account icon on mobile. Use the exact copy "A Stay to remember" (the mockup has a capital R and a full stop). Prefill today, tomorrow and 2 guests; the mockup shows "Select date". Three carousel dots, not four. Add the Help link and desktop footer. |
| 2 | Rooms (UI02) | 02 | Remove Add Your Dates, type tabs, filters, hearts, Popular Choice, struck-out prices and "Breakfast". Keep the summary and Edit in search mode only. |
| 3 | Room Details + Select Your Stay (UI03) | 03, 04 | Remove hearts and the 25 JOD Taxes & Fees line. "Balcony" and the amenity list must match your photos. Add an offer line and selector. |
| 4 | Offers (UI04) | 05 | Only Book Early is valid. Replace Stay & Breakfast and Romantic Getaway with Stay Longer and Suite Escape. |
| 5 | Checkout (UI05) | 06 | The sample request says "late check-in": replace it. Add a Privacy link. Keep Edit, which returns to Select Your Stay. Show the approved offer name, not the mockup's "Early Booking Offer". |
| 6 | Payment (UI06) | 07 | Remove Visa, Mastercard, Mada and "secure and encrypted". Label the card "Online Payment (Demo)". Default to Pay at Hotel. Replace "upon check-in" with "Due at the hotel". Use approved offer names here too. |
| 7 | Confirmation (UI07) | 08 | "Total Paid" is wrong for Pay at Hotel: show "Total due at hotel". Use a random reference, not five digits. Ignore Download Confirmation in image 06. |
| 8 | Login (UI08) | 09 | Remove tabs, Google and Remember me. Add the reciprocal link. |
| 9 | Register (UI09) | 09 | Remove tabs and the Account Created popup. |
| 10 | My Bookings (UI10) | **none** | Compose from the approved card, tab and status styles. |
| 11 | Profile (UI11) | **none** | Compose from the same components. |
| 12 | Help (UI12) | **none** | Compact text header (no photo), three contact rows, FAQ, policies. |

Supporting screens (UI13): offer details, booking details, profile and password forms, four reset screens, Terms, Privacy, 403, 404, 500 and the CSRF failure page.

### Gaps across all pages

- **No desktop, Arabic or admin mockup exists.** Stage 02 therefore opens with Home and Rooms at 390 and 1440 px in both languages. You approve those before other pages copy the pattern.
- **Images 03 and 04 show the same three screens.** Only the middle screen of 04 is the stay-picker reference.
- **Mockups show whole-number prices.** The build shows three decimals everywhere, such as `85.000 JOD`, with Western digits in both languages.
- **Measured contrast limits the gold.** `#B49A65` reaches 2.71:1 on white, so it is decorative only. `#94763E` reaches 4.27:1, so it suits icons and large text, not body text. Links use espresso. Warm gray is fine on white and ivory, but not on sand.

### State rules the specs leave unclear

- **Bare `/rooms/`** always means browse mode and clears an explicitly chosen offer. Earlier dates stay in the session and prefill the stay picker.
- **An offer** travels as `?offer=<slug>` plus the draft. The banner has no Remove control: the Rooms tab clears the offer, and Select Your Stay offers "continue without offer".
- **More guests than the room holds:** the picker keeps the number, shows an error and links to types that fit.
- **Language switch on a half-filled form:** the switch submits that same form, saves the unvalidated draft, then changes language. Passwords are never saved.
- **My Bookings tabs** use status and `hotel_today()`:
  - **Cancelled:** status is Cancelled.
  - **Past:** status is Checked-out, or any other non-cancelled booking with check-out ≤ today. This is how a no-show leaves Upcoming (D5).
  - **Upcoming:** every other booking, including the current stay.
  - An early check-out moves to Past immediately. Its dates, room allocation and blocked nights do not change.
- **A cancelled booking's confirmation address** redirects its owner to booking details, where Share Confirmation is absent.
- **Return after login** goes only to an allow-listed local path. The draft survives login, and logout clears it.

---

## 2. Architecture

### App boundaries

Six apps, as specified. Views stay thin and dependencies run one way:

`core`, `accounts` → `rooms` → `offers` → `bookings` ↔ `payments` (services only)

| App | Owns |
|---|---|
| core | HotelProfile, Home, Help, policies, errors, money and date formatting, `hotel_today()` in Asia/Amman |
| accounts | User, auth, profile, reset, rate limiter |
| rooms | RoomType, Room, RoomImage, Amenity, RoomBlock, availability, `lock_inventory()` |
| offers | Offer, eligibility, best-offer choice |
| bookings | Draft, quote, `confirm_booking()`, lifecycle, BookingEvent, PDF |
| payments | Payment, PaymentAttempt, simulator, record payment, refund |

### Schema additions to `ARCHITECTURE.md`

| Model | Add or change | Why |
|---|---|---|
| Booking | `room_type` FK (PROTECT) | A physical room may later move to another type |
| Booking | `terms_version`, `language` | Shows which wording was accepted; PDF language only when no active language is available |
| Booking | `request_fingerprint` | Detects a reused key with different details |
| Offer | `priority` integer | Deterministic tie-break |
| PaymentAttempt | `attempt_id` (unique), `idempotency_key`, `attempt_number`, `outcome`, `reason_code`, nullable `payment` | Tells a real retry from a repeated submission |
| Payment | `refund_kind`: simulated or manual | Never implies that real money was sent |
| HotelProfile | `terms_version`; singleton check `id = 1` | One row, enforced by the database |

FAQs are translated template content, not a model.

### Constraints and indexes

- **User:** unique on `Lower(email)`.
- **Booking exclusion constraint:** GiST, `room WITH =` and `daterange(check_in, check_out, '[)') WITH &&`, where status is not Cancelled. The first rooms migration runs `BtreeGistExtension()`.
- **Booking checks:** check-out after check-in; guests at least 1; money at least 0; discount no more than subtotal; total equals subtotal minus discount.
- **Booking unique:** `reference` and `idempotency_key`.
- **PaymentAttempt unique:** `attempt_id`, and `(idempotency_key, attempt_number)`.
- **Payment:** one per booking; Paid requires `paid_at`; Refunded requires refund actor, time, `refund_kind` and a refund amount equal to the payment amount. The service also requires the payment amount to equal the booking total snapshot, because a check constraint cannot compare two tables.
- **RoomBlock:** end after start. **RoomImage:** one cover per type (partial unique). **Offer:** percent above 0 and at most 100.
- **Indexes:** Booking `(user, check_in)` and `(status, check_in)`; RoomBlock `(room, start_date, end_date)`; Room `(room_type, is_active)`.
- **Foreign keys** from historical records use PROTECT.

### Locking: one order everywhere

**RoomType → Offer → Room → Booking → Payment**, and by primary key within a table. All use `SELECT … FOR UPDATE` at READ COMMITTED.

Locking the RoomType row serialises confirmations for that type. That is ample for 19 rooms and simple to explain. The exclusion constraint is the backstop. It cannot see RoomBlock rows, so maintenance uses the same type lock and checks both tables.

Each service locks only the rows it needs, always in that order, and holds them until commit:

| Service | Locks |
|---|---|
| Confirm booking | RoomType → Offer, if one is in the quote → Room → new Booking and Payment |
| Cancel booking, including the simulated refund | RoomType → Room → Booking → Payment |
| Maintenance block, room deactivation or move | RoomType, or both types → Room |
| Check-in, check-out | Booking |
| Record payment, record manual refund | Booking → Payment |

Payment and status-only actions do not change inventory, so they skip the inventory locks. Cancellation first reads the booking to learn its room type, takes the locks, then reads the booking again before checking any rule.

Inventory edits in admin go through the same helper. Moving a room between types locks both types. Deactivating or moving a room with current or future bookings is rejected.

### `confirm_booking()` sequence

1. Check login, CSRF, form and the signed checkout token. Run the **duplicate check** below.
2. Open the transaction and lock the RoomType, then the selected Offer.
3. **Run the duplicate check again**, then, for online payment, validate the `attempt_id`. A simultaneous duplicate has been waiting on the lock and now finds the first result.
4. **Revalidate against the signed quote.** Rules are listed below. Any difference ends the transaction, writes nothing (no attempt either) and asks the guest to accept the change.
5. Pick the first free active room by room number, checking bookings and blocks, and lock it. If none is free, return "unavailable" with Change Dates.
6. Run the simulator, a pure local function.
   - **Failure:** save only a failed PaymentAttempt and commit. No booking exists, and the attempt is durable without a second connection.
   - **Success or Pay at Hotel:** create Booking, Payment and BookingEvent, plus an attempt when online. Then commit.
7. Redirect to the confirmation page, which only reads.

On an `IntegrityError`, leave the rolled-back transaction first, then run the duplicate check. Only its "No" row allows a retry. The single retry is a **new transaction starting at step 2**, with the same locks held until commit. A second conflict reports "unavailable" and writes nothing.

### Revalidation against the signed quote

- **Comparison target:** the signed checkout token, not the session or any posted price. It carries the nightly rate, offer, offer choice (automatic, explicit or none), discount, total and terms version.
- **Recalculated:** `hotel_today()`, active status, capacity, date limits, rate, the quoted offer's eligibility and validity (D3), discount, total and current terms version.
- **The quoted offer is checked, never swapped.** An explicit eligible offer or an explicit no-offer choice always survives. A better offer added after the quote does not change it.
- **Explicit offer no longer eligible:** show the existing choice to edit dates or continue without it.
- **Automatic offer no longer eligible:** show a new quote with the current best offer for acceptance.
- **Terms changed:** return to Checkout to accept the new version.
- **After acceptance:** issue a new token and key.
- **Rounding:** one shared pricing function quantizes the discount and total to `0.001` with `ROUND_HALF_UP`, at quote and at confirmation.

### Date guards

All use `hotel_today()` in Asia/Amman.

- Arrival is from today up to the same calendar day 24 months ahead, and a stay is 1 to 365 nights (D8).
- Check-in needs check-in ≤ today < check-out. Cancellation needs today < check-in.
- Check-out changes status only. Stored dates never change, so they stay in the exclusion constraint.

### Duplicate check: one function for every path

`resolve_existing_booking(user, key, fingerprint)` is the only code that may return an existing booking. It searches by `idempotency_key` **alone**, never filtered by user, then applies the whole table. It runs in four places: before the transaction, after the lock, after an `IntegrityError`, and when the session draft has already been cleared.

| Key found? | Owner | Fingerprint | Result |
|---|---|---|---|
| No | – | – | Continue |
| Yes | Same user | Same, not cancelled | Redirect to the existing confirmation |
| Yes | Same user | Same, cancelled | Redirect to booking details; no Share Confirmation, no second booking |
| Yes | Same user | Different | Reject, no retry; ask the guest to review the booking |
| Yes | Another user | Any | Generic rejection that reveals nothing, no retry; log without personal data |

- **Fingerprint:** a server-side hash of room type, dates, guests, offer, price, guest details, requests and terms version.
- **Checkout token:** signed by the server and sent as a hidden field in the payment form. It binds user, key, fingerprint and the quote fields above, and holds no readable personal data. The check therefore still works after the draft is gone.
- **Token bound to another user:** generic rejection. **Valid token, no booking and no draft:** return to the start of checkout.
- **While a draft exists,** its recomputed fingerprint must also match the token.
- **Payment method is outside the fingerprint**, because switching after a failure is allowed. Once a booking exists, a repeat with another method returns it unchanged.
- **The database decides, not the session.** Parallel requests can overwrite each other's session data.
- **The key** is issued when Payment opens, survives failures and method switches, and is replaced when any fingerprinted detail changes.

### Retry or repeated submission?

The key identifies the checkout. A server-issued `attempt_id` identifies one online submission. It is a keyed hash of the idempotency key and the next attempt number, so the server can always work out the one unused id for a checkout without storing it. Rules apply from top to bottom:

| Submission | Result |
|---|---|
| Booking exists for the key, whatever the `attempt_id` or method | Duplicate check applies; no new attempt |
| No booking, `attempt_id` already recorded as failed | Repeat: show the recorded failure, write nothing, and render the current unused id |
| No booking, `attempt_id` is the current unused id | First try or real retry: one new row with the next `attempt_number` |
| No booking, any other `attempt_id` | Rejected in the generic way |
| No booking, Pay at Hotel | `attempt_id` is ignored; one booking, and failed attempts stay as history |

Repeating a failed submission any number of times always leads to the same unused id until that id is used, so the guest can never be stuck on a spent one.

### States

| Record | Transition | Guard |
|---|---|---|
| Booking | Confirmed → Checked-in | Staff; check-in ≤ today < check-out |
| Booking | Checked-in → Checked-out | Staff |
| Booking | Confirmed → Cancelled | Staff; today < check-in; reason required |
| Payment | Unpaid → Paid | Staff, once, full amount; booking not Cancelled |
| Payment | Paid → Refunded (simulated) | Online demo payment; automatic, inside cancellation |
| Payment | Paid → Refunded (manual) | Hotel payment; booking already Cancelled; staff confirm the refund was handled |

- **Unpaid and cancelled:** payment stays Unpaid, shown as "No payment due".
- **Paid online and cancelled:** simulated full refund in the same transaction. The refund actor is the cancelling staff member, with the time, full amount and `refund_kind=simulated`.
- **Paid at the hotel, then cancelled:** cancellation releases the room at once, but payment stays Paid and shows "Manual refund pending". This is a derived label, not a new status.
- **Record manual refund** is a separate, one-time staff action for the full amount. It requires confirmation that the hotel has actually handled the refund, and records actor, time and note. The application moves no money.
- **Admin:** status, amounts and snapshots are read-only. Changes are POST actions calling these services. Booking and payment deletion is disabled, including bulk delete.
- **Roles:** Staff handle bookings, payments, blocks and room status. Super Admin alone handles rates, offers, settings and staff.

---

## 3. Setup and technical choices

### What this PC has (checked today)

| Item | State |
|---|---|
| PostgreSQL, gettext | **Missing**; both listed in winget |
| Docker, WSL, uv | Missing and not needed |
| Bash `python` | Hits the Store shortcut; use PowerShell or the virtual environment |

### Candidate pins, not final

These are the latest releases on PyPI or npm today unless noted. They have not been installed together. Stage 01 finalises them only after this gate:

1. Confirm each version is still available and has a Windows wheel for Python 3.14 where it needs one.
2. Install into a clean virtual environment; `pip check` and `npm ls` report no conflicts.
3. Run Django checks, migrations with `btree_gist`, the Tailwind build, the Arabic PDF sample and one Playwright launch.
4. Run pip-audit and `npm audit`. Record any replacement and its reason, then write exact pins and lock files.

| Area | Pin |
|---|---|
| Framework | Django **5.2.20 LTS**, not 6.1: longer support, and it declares Python 3.14 |
| Database | PostgreSQL 17, psycopg[binary] 3.3.11 |
| Runtime | django-environ 0.14.0, django-htmx 1.29.0, whitenoise 6.12.0, Pillow 13.0.0, tzdata 2026.6, waitress 3.0.2 |
| PDF | fpdf2 2.9.0, uharfbuzz 0.57.0 |
| Front end | tailwindcss and @tailwindcss/cli 4.3.5, alpinejs and @alpinejs/focus 3.17.6, htmx 2.0.11, lucide-static 1.96.0 |
| Test | pytest 9.2.0, pytest-django 4.14.0, pytest-cov 7.1.0, playwright 1.66.1, axe-core 4.14.1, ruff 0.17.8, bandit 1.9.4, pip-audit 2.10.1 |

The database role owns its database and has CREATEDB for tests. `btree_gist` is a trusted extension, so the role needs no superuser rights.

### Approach

- **Translation:** gettext for interface text, paired `_en` and `_ar` fields for content, cookie-based language and one set of URLs. Tailwind logical classes (`ms-`, `pe-`) handle RTL. Phone, email, references and prices are isolated left-to-right. A test fails on empty or fuzzy Arabic entries.
- **Images:** you supply at least three per room type, three offer images, three experience images and the Home header: 16, supplied in `../ALMA_Photos/`. Help, Login and Register have no decorative photos (A7). Originals stay outside git, and a script produces sized WebP. The mockups are never cropped for use.
- **Fonts:** self-hosted WOFF2 for the four specified families, plus TTF files for the PDF. Licence files are stored beside them.
- **PDF:** fpdf2 with HarfBuzz shaping avoids the native GTK libraries WeasyPrint needs on Windows. **Early gate:** stage 01 renders one Arabic page with mixed digits, and you check that it reads correctly.
- **Share:** the page fetches the PDF in advance, because fetching after the tap can lose the browser's share permission. Dismissal does nothing. An unsupported browser or other error downloads the file. Native sharing needs HTTPS, so a phone on local HTTP gets the download.
- **PDF access:** GET, for the booking's owner only, with `Cache-Control: private, no-store`. Signed-out visitors go to Login. Any other signed-in user gets 404, including staff, who use the admin record. A cancelled booking returns 404. The advance fetch uses this same response, and the PDF uses the active language.
- **Rate limiting:** one small limiter on Django's database cache covers login and reset, keyed by IP plus email.
- **SMTP:** environment settings only. Console backend locally, in-memory backend in tests.
- **Deployment later:** any host with HTTPS, PostgreSQL with `btree_gist`, persistent media and environment secrets. No provider is assumed.

---

## 4. Risks and tests

| Pri | Risk | Control | Proof |
|---|---|---|---|
| P0 | Double booking | Type lock, exclusion constraint | AV04, AV07, AV08 |
| P0 | Maintenance races a booking | Same lock, both tables checked | AV09 |
| P0 | Duplicate submission | Key recheck after lock | PY05, PY07 |
| P0 | Another guest's booking or PDF exposed | Owner-filtered queries, 404, `private, no-store` | SE02, SE08 |
| P0 | Price tampering or silent change | Signed quote and explicit acceptance | OF08, PR03, PR04, PR05 |
| P0 | Admin bypasses rules | Read-only fields, service actions | SE03, SE07, CA04 |
| P1 | Guest stuck after a failed payment | Derived `attempt_id` | PY08 |
| P1 | Refund state wrong or misleading | Actor, kind and amount required; manual refund separate | CA05, CA06 |
| P1 | Draft lost at login or language switch | State rules in section 1 | E2E01, E2E07 |
| P1 | Broken Arabic layout or PDF | Early approval gates | E2E07 |
| P1 | Demo cannot trigger a payment failure safely | Per-account switch **[D6]** | PY02, PY03 |
| P1 | Personal contact details published | Private repository, values from `.env` **[D1]** | Search before each push |

**Order:** AV, PR, OF → PY and concurrency → CA and SE → E2E01–09 → visual, accessibility and performance.

**Concurrency tests** use `transaction=True`, real threads, separate connections and a barrier:

1. Two guests, last room: one booking.
2. Same key sent twice at once: one booking and one payment.
3. Booking against maintenance: only one succeeds.
4. Cancellation against a new booking on the last room: no overlap.
5. Two staff record one payment: recorded once.
6. Direct conflicting insert: the database rejects it.

**Added acceptance tests.** They are also in `TEST_PLAN.md` (amendment A5).

| ID | Scenario | Expected |
|---|---|---|
| AV10 | Conflict forced on the first try, then on the retry | Retry takes the locks again; second conflict reports unavailable and writes nothing |
| AV11 | Arrival at and past 24 months; 365 and 366 nights | Limit accepted; past it rejected |
| AV12 | Early check-out | Stored dates unchanged; remaining nights still blocked |
| AV13 | Same-day booking, then staff cancellation that day | Booking accepted; cancellation refused |
| OF09 | Better offer added after the quote; explicit offer; explicit no-offer | Quoted choice kept in every case |
| PR04 | Terms version changes before confirmation | Return to Checkout; no booking, no attempt |
| PR05 | Midnight in Amman moves a stay from 14 to 13 days | New quote needs acceptance; no booking, no attempt |
| PR06 | Rate that needs rounding at the fourth decimal | `ROUND_HALF_UP`; quote and booking identical |
| PY07 | Every duplicate-check row on all four paths, including another user's key and a cleared draft | Result matches the table; no retry on a match |
| PY08 | Same failed `attempt_id` sent three times, then the new id | One failed row, same unused id each time, then a second row |
| PY09 | Fail, fail, succeed; and fail, then Pay at Hotel | Three attempts and one booking; one attempt and one booking |
| PY10 | Successful submission repeated, including with another method | Same booking, payment unchanged, no new attempt |
| PY11 | Duplicate submission after staff cancellation | Booking details, no Share Confirmation, no new booking |
| CA05 | Paid online booking cancelled | Refund has actor, time, full amount and kind `simulated` |
| CA06 | Hotel-paid booking cancelled; manual refund without confirmation, before cancellation, and twice | Stays Paid until confirmed; the other attempts are refused |
| CA07 | Payment recorded on a cancelled booking | Refused |
| SE08 | PDF opened by owner, other guest, staff, signed-out visitor, and after cancellation | Only the owner of a booking that is not cancelled gets it; headers are correct |
| UI14 | Tabs for a no-show, current stay, check-out today, early check-out and cancelled | Tab rules in section 1; early check-out is in Past at once |
| UI15 | Payment and offer wording in both languages | "Due at the hotel"; approved offer names; no Remove control |

**Coverage:** 12 pages × English and Arabic × 390 and 1440 px is 48 required views. Then key flows at 320, 768 and 1920 px. Chromium runs everything; Firefox and WebKit run the critical journeys. Real iOS and Android sharing stays "not verified" without devices.

**Speed:** unit, concurrency and browser suites run in parallel against separate test databases, with no tests dropped.

---

## 5. Two-day staged plan

The kit's 16 hours is a person-scale budget. Writing all the code is about 25 minutes of generation at my speed; installs, test runs and fixes come on top. Your photos, approvals and stage reviews set the calendar.

Each stage ends with tests run, English and Arabic checked, a review by the owner, a `PROMPT.md` entry, a commit and the owner's approval. Claude Sonnet implements stages 01 to 07.

| Day | Stage | Depends on | Done when |
|---|---|---|---|
| 1 | 01 Foundation | Owner's go-ahead, PostgreSQL | Dependency gate passes and pins are final; migrations run on PostgreSQL; seed runs twice without duplicates; overlap insert rejected; Arabic PDF sample readable |
| 1 | 02a Services | 01 | Availability, offer and price tests pass, including 340 − 51 = 289.000 |
| 1 | 02b Discovery pages | 02a, photos | You approve Home and Rooms in both languages and sizes; all three entry routes reach a quote |
| 1 | 03 Accounts and Help | 01, 02b shell | Draft survives register, login and language switch; reset works through the console |
| 2 | 04 Booking and payment | 02a, 03 | Concurrency tests 1, 2, 3 and 6 pass; both methods work; failure leaves no booking; PDF is owner-only |
| 2 | 05 My Bookings and admin | 04 | Staff actions, refunds and permissions pass; concurrency tests 4 and 5 pass |
| 2 | 06 QA | 05 | No open P0 or P1; `docs/TEST_RESULTS.md` holds real output |
| 2 | 07 Release | 06 | Clean setup from a fresh clone works; demo script rehearsed |

**Stage 01 starts with:** run `git init` in the kit folder, add `.gitignore`, and read the specifications in `docs/`, which already include amendments A1 to A6.

**If time runs short, defer in this order:** PWA, Lighthouse tuning beyond obvious fixes, Firefox and WebKit beyond critical journeys, 1920 px polish, admin styling beyond logo and colours.

**Never deferred:** concurrency, ownership, Arabic, password reset, staff cancellation, the PDF.

---

## 6. Approved decisions

The owner approved D1 to D8 on 2026-12-28; D1 and D4 include the owner's clarifications.

| ID | Question | Decision |
|---|---|---|
| D1 | May the hotel phone and email appear publicly? They are also in `CONTENT.md`, `PROMPT.md` and image 00. | Use the supplied details in the local demo. Keep the repository private until public release is approved. |
| D2 | Which offer wins a tie? Suite Escape and Book Early are both 10% on a suite 14+ days ahead. | Largest discount, then priority: Suite Escape, Stay Longer, Book Early. |
| D3 | What does offer validity mean? | The date the booking is made, in Amman time, inclusive. Blank means no limit. |
| D4 | Cancelling after staff recorded cash? | Allow it. The refund is recorded separately, only after staff confirm it was actually handled. |
| D5 | How are no-shows handled? | No new status. The booking stays Confirmed, moves to Past on the check-out date and keeps its nights blocked. |
| D6 | How is payment failure triggered? | Membership of an admin-managed "Simulate payment failure" group. Never random, and no guest-facing control. |
| D7 | Are the policy texts approved? | Use the drafts marked as demo wording. You review both languages before any public release. |
| D8 | Are there input limits? | Arrival within 24 months and stays up to 365 nights, as technical limits only. |

**Known consequences**

- Same-day booking and free cancellation before the arrival date both stay. So a booking made for today cannot be cancelled in the system.
- Early check-out moves the booking to Past immediately, but does not change its dates or release the remaining nights.
- A confirmation page opened before a staff cancellation may already hold the PDF in memory, so that copy can still be shared. New requests return 404.

### Specification amendments: approved and applied

The owner approved these on 2026-12-28, with clearer A2 wording and the early check-out rule. They are applied in the files below.

| ID | File | Change |
|---|---|---|
| A1 | `BUSINESS_RULES.md` C-02 | Add: a recorded Pay at Hotel payment stays Paid after cancellation until staff record a manual refund the hotel has already handled. |
| A2 | `CONTENT.md` cancellation policy | Add the guest wording below. |
| A3 | `ARCHITECTURE.md` | Add the schema additions, lock table, signed quote, duplicate check, attempt rules and rounding from this plan. |
| A4 | `UI_UX_SPEC.md` §07 and §10, `USER_FLOWS.md` | Add the tab rules, the cancelled-confirmation redirect and the token in the payment form. |
| A5 | `TEST_PLAN.md` | Add the acceptance tests in section 4. |
| A6 | `CONTENT.md` privacy text, `SECURITY.md` | State that staff see booking details in admin, but confirmation PDFs open only for the account holder. |
| A7 | `UI_UX_SPEC.md` reference table, §08, §09, §12 | Owner, 2026-12-29: remove decorative photos from Help, Login and Register. Layouts stay clean, functional and consistent with ALMA. This overrides image 09. |

**A2 final wording**

> Cancellation: contact the hotel by phone before the scheduled arrival date. Authorized staff process free cancellation and release inventory. Simulated online paid reservations receive a full simulated refund; unpaid reservations require no refund. Cancellation is not available on or after the scheduled arrival date. If you already paid at the hotel, the hotel handles your refund directly. This demo application does not transfer money.

> الإلغاء: يُرجى التواصل مع الفندق هاتفيًا قبل تاريخ الوصول المحدد. يتولى الموظفون المخوّلون إلغاء الحجز مجانًا وإتاحة الغرفة من جديد. تحصل الحجوزات المدفوعة إلكترونيًا بشكل تجريبي على استرداد تجريبي كامل، ولا يلزم أي استرداد للحجوزات غير المدفوعة. لا يمكن إلغاء الحجز في يوم الوصول المحدد أو بعده. إذا كنت قد دفعت في الفندق، يتولى الفندق ردّ المبلغ إليك مباشرةً. هذا التطبيق التجريبي لا يحوّل أي أموال.

**A6 final wording**

> Your booking details are visible to you and to authorized hotel staff who need them to manage your reservation. Your confirmation PDF can be opened only from your own account. For privacy inquiries, contact the hotel.

> تظهر تفاصيل حجزك لك ولموظفي الفندق المخوّلين الذين يحتاجون إليها لإدارة الحجز. ولا يمكن فتح ملف تأكيد الحجز (PDF) إلا من حسابك. للاستفسارات المتعلقة بالخصوصية، يُرجى التواصل مع الفندق.

Both remain demo wording. You review the texts again before any public release (D7).

**Still open:** the evaluator has not confirmed 12 pages against "exactly 10". It is not recorded as compliant until they reply.

**Setup note:** `Desktop\CLAUDE.md` loads instructions for an unrelated React project. I will ignore them for ALMA.

---

## Verification

| Check | Method |
|---|---|
| Database | `migrate` on an empty PostgreSQL database, then `seed_demo` twice with equal row counts |
| Services and races | `pytest` with coverage; concurrency suite repeated 20 times without failure |
| Journeys | Playwright E2E01–09 against the running app |
| Appearance | Screenshots of the 48 required views, reviewed by you |
| PDF | Open the English and Arabic files; check shaping, digits and totals |
| Security | `check --deploy`, Ruff, Bandit, pip-audit |
| Release | Fresh clone, follow the README, complete the demo script |

## Approval checklist

- [x] 12 core pages are the final scope
- [x] D1 to D8, with clarifications
- [x] Same-day booking and the cancellation policy unchanged
- [x] All P1 and P2 findings resolved in this plan
- [x] Amendments A1 to A6 approved by the owner and applied to the specifications
- [x] Early check-out moves to Past immediately; dates and inventory unchanged
- [x] Owner's go-ahead for stage 01, including installing PostgreSQL 17 and gettext (given 2026-12-28; `PROMPT.md`, run 10)
- [ ] Photos and usage rights supplied before stage 02 (owner)
- [ ] Evaluator reply on 12 pages (owner)

**Accepting this document finalises planning only.** It does not authorise code, installation or stage 01. Each stage needs its own go-ahead.
