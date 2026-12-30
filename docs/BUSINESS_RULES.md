# Binding business rules — ALMA

| ID | Rule |
|---|---|
| B-01 | One hotel, one physical room per booking. Guests may create multiple bookings. Auto-allocate eligible active room at final commit. |
| B-02 | Date-only stay; hotel today in Asia/Amman. Arrival today/future, departure strictly after arrival, >=1 night. No hours or early/late arrival/departure. Same-day booking allowed if available. |
| B-03 | Guests 1..room type capacity (max 4 in demo). Never book inactive inventory or incompatible capacity. |
| B-04 | Use half-open interval [arrival,departure): overlap iff existing start < requested end and existing end > requested start; departure same day next arrival allowed. Maintenance and occupied reservations block overlapping ranges. Cancelled releases inventory. |
| B-05 | Before final commit all selection is draft/session only; no hold, pending/expired bookings, timer or background worker. Confirmation automatic on successful validation/payment selection, no admin approval. |
| B-06 | Recheck inventory, price, offers and terms before confirmation under safe atomic transaction/locks and DB constraints. Failure creates no confirmed booking/room allocation. No silent price change. |
| B-07 | Server-issued idempotency key + owner validation; duplicate same confirmation returns same booking, cannot double allocate or record payment. Unique reference; refresh only reads. |
| B-08 | Staff actions cannot bypass availability; conflicting maintenance rejected. No arbitrary historic edits or deletion of booking/payments. |
| B-09 | Login required before checkout/payment; preserve selection across signup/login/language; no slot guarantee. Public browsing. |
| B-10 | Guest details snapshot, requests optional <=500 chars/not guaranteed, terms accepted before confirmation. Preserve previous confirmations despite edited account/room/offer prices. |
| O-01 | Book Early & Save 10% for all room types when arrival is >=14 calendar days from booking date. |
| O-02 | Stay Longer 15% for all room types when stay >=4 nights. |
| O-03 | Suite Escape 10% only ALMA Suite. Also require active offer and validity window. |
| O-04 | Maximum one offer; detect eligible set, select best default (proposed stable tie-break), allow alternative eligible offer and explicit continue without offer. No stacking. |
| O-05 | If explicit offer not eligible, show condition and permit editing or continue at regular price, not silently choose another. Recheck after changes; show updated quote and obtain confirmation. |
| O-06 | **All offers support both payment methods; offer eligibility and total do not depend on payment method. No prepay-only offer, non-refundable rate or payment-dependent discount.** |
| O-07 | Admin changes to offer apply to future/unconfirmed quotes; confirmed snapshots immutable. |
| P-01 | Nights=departure-arrival; subtotal=nightly_rate*nights; discount=subtotal*percent/100; total=subtotal-discount. Python Decimal with three decimals JOD. No taxes/extra fees. |
| P-02 | Pay at Hotel confirms with Booking Confirmed, Payment Unpaid, due today 0 and due at hotel total. Authorized employee records full payment once (Paid). |
| P-03 | Online is simulated, no real payment/card info. Success confirms Paid (Demo); failure records independent attempt and no confirmed booking; retry or switch method. Use deterministic controlled test failure. |
| P-04 | Payment changes do not alter quote. Payment states separate from booking; payment status not client-controllable. |
| C-01 | No guest cancellation/edit button. Guest can contact hotel by phone. Authorized staff may cancel Confirmed before arrival date for free. Normal cancellation on/after arrival prohibited. |
| C-02 | Keep Cancelled record, actor/reason/date, release inventory. Unpaid: no refund. Simulated paid online: mark full simulated refund atomically. No real financial transfers, partial refunds, cancellation fees. A Pay at Hotel payment already recorded as Paid stays Paid after cancellation. Authorized staff record a manual full refund only after confirming that the hotel has actually handled it. The application moves no money. |
| C-03 | Same cancellation policy with every deal and both methods. |
| C-04 | Staff confirmed → checked-in → checked-out via controlled actions; reject invalid transitions. No specific check-in/out time. |
| A-01 | Guest can only view own booking/details/PDF, staff permission checks server-side; public signup always guest. |
| A-02 | Guest data used only for reservation/account; no real payment card details etc. |
| A-03 | Share Confirmation shares actual authorized PDF if file-sharing supported; otherwise download PDF with same action; explicit user dismissal no fallback; no duplicate Download button. Cancelled booking cannot be presented as valid confirmation. |

## Example acceptance calculation
Classic Room 85.000 JOD × 4 nights = 340.000. Stay Longer 15% = 51.000; total 289.000 for both Pay at Hotel and Simulated Online. At hotel: 0 due now, 289.000 due later. Simulation success: 289.000 simulated paid, 0 due at hotel. Online failure: no reservation. Book Early exactly 14 days qualifies; 13 does not; 4 nights qualifies Long; 3 does not.

## Clarifications for review, not new requirements
Owner approved date-only, Option B and free cancellation before arrival. If staff had already recorded an offline payment before a permitted cancellation, do not imply actual money is sent; staff record a manual refund under C-02; no payment gateway. Resolved in the stage 00 review (`STAGE_00_PLAN.md`, section 6): offer tie-break D2, validity window D3, no-shows D5; booking tabs are defined in `UI_UX_SPEC.md` §10. Keep separate records for failed attempts (nullable payment link). Real payment/refund implementation outside scope.
