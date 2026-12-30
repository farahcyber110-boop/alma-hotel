# Architecture baseline — review with Claude Opus before coding

Django modular monolith; single PostgreSQL database, same business services for guest UI and staff. HTML rendered using Django Templates, HTMX only where partial updates deliver useful UX, Alpine.js for gallery/dialogs/accordion/interactions. Tailwind compiled, no production CDN dependencies. Session-based auth, Django i18n and CSRF. No external REST API requirement. Use compatible supported Python/Django/PostgreSQL and dependencies pinned in setup; choose exact versions and local/deployment approach at Opus review (not verified here).

## Structure
```text
alma_hotel/
  config/               # settings, root urls, WSGI/ASGI
  apps/
    core/                # Home, hotel profile, informational content, policies/help
    accounts/            # custom User, auth, profile/password reset
    rooms/               # inventory, amenity, gallery, availability, maintenance
    offers/              # offer eligibility services
    bookings/            # draft, pricing, booking workflow, lifecycle, PDF
    payments/            # simulation, staff payment/refund, payment attempts
  templates/             # base, shared components, pages, partials, errors
  static/                # compiled CSS, JS, fonts, optimized bundled images
  media/                 # uploaded assets; production persistence required
  locale/                # EN/AR translation resources
  tests/                 # pytest/pytest-django, Playwright
  docs/; prompts/
  manage.py; requirements.txt; package.json; .env.example; .gitignore
  README.md; CLAUDE.md; PROMPT.md
```
Organize app-local models/services/forms/views/urls/admin/tests as appropriate, avoid premature microservices. Django custom email User defined and AUTH_USER_MODEL configured before first migration. Database migrations and seed command repeatable. Define robust concurrency-tested constraints; use PostgreSQL extension btree_gist where needed (verify hosting privileges/migration).

## Model baseline
Fields are suggested design, not final ORM code. Date fields only for stay and maintenance; timestamp fields audit actions. Use protected relationships or snapshot policy for historical confirmed records. All financial fields Decimal(appropriate max digits, 3 decimal places); money currency JOD. Validate max/min and consistent states.

- User (custom email authentication): unique case-insensitive normalized email, full_name, optional phone, Django password hash/flags/is_active/is_staff/is_superuser/date_joined; Groups & Permissions. Ensure unique lower-case email DB constraint, not only client validation.
- HotelProfile (single row): name, descriptions EN/AR, phone, email, address/display EN/AR, location_url, terms EN/AR, terms_version, privacy EN/AR; optional brand/image relevant config. No checkin/out hours. Enforce singleton or use clearly defined singleton settings.
- RoomType: bilingual name/description/bed/view, unique slug, nightly_price, max_guests, area_sqm, amenities M:N, active; protect linked records. Cover defined in gallery.
- Room: unique room_number, RoomType FK, active. No static booked boolean; derived availability by dates.
- RoomImage: RoomType FK, validated image, bilingual alt, display_order and is_cover; enforce consistent one main cover.
- Amenity: bilingual title/description, safe icon name, optional image, is_featured and active. M:N RoomType; home info-only content.
- Offer: bilingual title/description, unique slug, image, discount_pct, minimum_nights/advance_days nullable, priority (tie-break), eligible_room_types M:N, applies_to_all_rooms Boolean, valid_from/until nullable or configured, active. Validity interpreted as booking-date window, inclusive, in Asia/Amman, conditions conjunctive. No payment method field.
- Booking: unique random/reference, idempotency_key unique across all users, request_fingerprint, user FK, physical_room FK, room_type FK (PROTECT), stay DateFields, guests_count, guest_name/email/phone snapshot, requests, optional Offer FK, bilingual room/offer name snapshots (and other descriptor values needed for PDF), nightly rate, original total, discount amount, total, currency JOD, status Confirmed/Checked-in/Checked-out/Cancelled, accepted terms timestamp and terms_version, language, created_at/updated_at. No Pending/Expired hold. Preserve historic pricing and guest snapshot after admin/account changes.
- Payment: one-to-one Booking, method online_simulation/pay_at_hotel, amount, status Unpaid/Paid/Refunded (demo), unique optional transaction ref, paid_at, recorded_by staff, refund timestamp, amount, actor and refund_kind (simulated/manual), all required when Refunded, with the refund amount equal to the payment amount; the service checks that the payment amount equals the booking total, timestamps. No real card data/no pending external gateway. Failed is attempt status, not valid booking payment.
- PaymentAttempt: unique attempt_id, idempotency_key, attempt_number, user FK, optional payment FK (nullable, because failed simulation does not create booking/payment), outcome and safe reason_code, attempted amount, timestamps. idempotency_key and attempt_number are unique together. A failed simulation commits only its PaymentAttempt. No Booking, Payment or allocation is written. Don't log secrets. No random failure in demo; controlled test/admin configuration.
- RoomBlock: physical room FK, [start_date,end_date), reason, created_by and timestamps; use same lock as booking allocation.
- BookingEvent: booking FK, previous/new status, actor (user/staff or system), reason, created_at. Staff-sensitive transitions and refund/record payment audit; reuse built-in admin logs where useful but services must record operations.

Relations: User 1:N Booking; RoomType 1:N Room, RoomImage; RoomType M:N Amenity, Offer; Offer 1:N Booking (optional); Room 1:N Booking, RoomBlock; Booking 1:1 Payment, 1:N BookingEvent; Payment 1:N PaymentAttempt with optional link; User staff actor references. Guest snapshot is fields on Booking, not independently editable profile record.

## Core services
- availability: active types/rooms + capacity + no overlapping confirmed/in-house/historical occupied reservation as applicable + no maintenance. Half-open date interval; use correct stay/date filters, not UTC timestamp comparison. Query optimization select_related/prefetch as needed.
- offer: validate eligible types, active and date window, min nights/advance; independent of payment; best default deterministic tie-break, explicit eligible override/no-offer choice preserved.
- pricing: Decimal, JOD quantize three decimals, price from DB, validated nights; original subtotal, discount rounded to .001 (ROUND_HALF_UP, same function at quote and confirmation), total subtotal minus discount. Snapshot exact values only at final confirmation.
- booking: owns transaction, lock and allocate room, revalidate terms/quote/permissions, idempotent confirmation, staff status/cancel transitions and audit. Use thin Django views/forms.
- payment: deterministic simulation success/fail, pay-at-hotel unpaid, staff record paid once, simulated refund (no real money). Once confirmed prevent duplicates, separate booking/payment states.
- confirmation: authorized PDF generation in requested language with embedded shaping-capable Arabic fonts; choose one local PDF library based on actual environment/Arabic support (e.g., HTML-to-PDF after validating dependencies). No paid API. File sharing client checks; fallback download.

## Critical transaction design (Option B)
Draft and quote are server session context, not inventory hold. On final POST:
1. Verify login, CSRF, draft ownership/token and inputs. Run the duplicate check defined below.
2. In atomic transaction lock inventory in the order defined below, then run the duplicate check again. Re-read active status, capacity, overlapping bookings/maintenance. Lock/revalidate mutable rate/offer as appropriate so quote snapshot matches actual confirmed price. If quote/conditions changed, stop and request explicit acceptance; if no inventory, show change dates/room. Never create an allocated room on failure.
3. Process deterministic simulation (no network) or pay-at-property; if simulation fails, persist attempt outcome without creating confirmed booking/payment or holding room, allow retry.
4. Create Booking and Payment atomically with unique reference and idempotency, save snapshots and event as appropriate. Handle uniqueness/exclusion conflicts outside the failed transaction, using the duplicate check and the single retry defined below. Commit then redirect to confirmation.
5. Same lock/order and overlap check for RoomBlock creation, inventory status changes affecting active reservations, and staff cancellations/transitions where inventory consistency matters.

### Locks (approved in stage 00)
Order: RoomType → Offer → Room → Booking → Payment. Each service locks only the rows it needs and holds them until commit.

| Service | Locks |
|---|---|
| Confirm booking | RoomType → quoted Offer, if any → Room → new Booking and Payment |
| Cancel, including simulated refund | RoomType → Room → Booking → Payment |
| Maintenance, deactivate or move a room | RoomType, or both types → Room |
| Check-in, check-out | Booking |
| Record payment or manual refund | Booking → Payment |

### Transaction rules (approved in stage 00)
- **Signed quote:** the payment form carries a signed token with the user, key, fingerprint, rate, offer, offer choice, discount, total and terms version. Confirmation compares against this token only. Any difference writes nothing and asks for acceptance.
- **Offers:** the quoted offer is checked, never swapped. An explicit eligible offer or no-offer choice is kept.
- **Duplicates:** look up the key alone, then check owner and fingerprint on every path. Same owner and details: open the existing confirmation, or booking details if cancelled. Same owner, different details: reject and ask the guest to review. Another user: generic rejection.
- **Conflict:** retry once in a new transaction with the same locks, and only when the duplicate check finds no booking. A second conflict reports unavailable and writes nothing.
- **Payment attempts:** repeating a failed attempt writes nothing and returns the current unused ID. Using that ID is a real retry. Once a booking exists, no attempt is added.
- **Rounding:** discount and total use `0.001`, `ROUND_HALF_UP`.
- **Dates:** all rules use the Amman date. Arrival is at most 24 months ahead and a stay at most 365 nights. Check-out changes status only; stored dates never change.

Full detail: `STAGE_00_PLAN.md`, section 2.

Database protections: CHECK check_out > check_in; guest count > 0; prices/discount/total nonnegative; discount <= subtotal; percent 0..100; room/date constraints; unique IDs/email. PostgreSQL exclusion constraint on physical room equality and overlapping date range for statuses occupying inventory (exclude Cancelled; checked-out historical occupancy not reusable within past, preserve history). Use btree_gist extension and appropriate index. Separate bookings/RoomBlock cannot be enforced by one table exclusion constraint alone: use shared room-level locks and recheck across both tables; admin must not bypass services. Add indexes for status/date/user/reference/room/type; verify query performance. Test actual concurrent PostgreSQL connections.

## Admin
Use Django Admin with the django-unfold theme in ALMA's colours (owner-approved UI refinement 01, 2026-12-29; presentation only), a sidebar grouped by staff workflow, no new SPA/dashboard or analytics. Modules Overview (index), Bookings, Payments, Room Types, Rooms, Offers, Amenities, Guests, Hotel Settings, Staff & Access. Search by booking ref/guest; filter status, payment, dates, type. Details include assigned room, guest snapshots, requests, price, status. No arbitrary status/payment/amount editing: controlled POST actions calling same services, confirm irreversible actions, record actor. Disable delete for historical bookings/payments; protect related entities. Staff can manage bookings/inventory and record payments/cancel; Super Admin manages pricing/offers, hotel settings, staff/permissions. Restrict Guests data and user edit access; staff cannot grant privileges. Public signup guest only. No charts required. Verify admin mobile access and real operations.

## Stage 00 review outcome
- Decided in `STAGE_00_PLAN.md`: local PostgreSQL and candidate version pins (finalised in stage 01), PDF and sharing approach, offer tie-break and validity (D2, D3), no-shows (D5), input limits (D8), quote acceptance, no-offer choice and retry idempotency. Booking tabs are defined in `UI_UX_SPEC.md` §10.
- Still open: evaluator agreement on 12 pages; approval to publish contact details and policy texts; hosting, media persistence and SMTP for any live deployment. No scope changes without approval.
