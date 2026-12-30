# QA and release plan

This is the plan as written before implementation. What was actually run is recorded in `TEST_RESULTS.md`.
Test levels: pytest + pytest-django unit/service/integration against PostgreSQL, real concurrent connections for race tests; Playwright browser E2E (Chromium, Firefox, WebKit as feasible), visual/RTL manual, frontend accessibility axe, Lighthouse, Ruff, Bandit, pip-audit, Django deployment checks. Pin test deps. Do not mark anything passed until actually executed and attach evidence.

## Traceable page acceptance test checklist
| ID | Page | Must pass |
|---|---|---|
| UI01 | Home | Guest opens; hero copy matches; floating search works; date/guest validation; results correct; horizontal swipe and room/offer links work; amenities info only; language toggle/help/public policies |
| UI02 | Rooms | Browse active types, no redundant dates/filters; search shows available only & edit summary; offer mode eligible types only; no results recovery; correct details |
| UI03 | Room Details | Gallery/swipe/fullscreen/back; correct specs; sticky CTA, compact full-screen Select Your Stay; prefill context; quote availability/discount correct; changed selection invalidates old quote |
| UI04 | Offers | Three seeded active offers; terms details; eligible rooms; Suite direct; selected offer preserved, ineligible recovery and auto best |
| UI05 | Checkout | Auth required; prefilled booking/guest snapshot; required phone/terms; optional requests validate; back retains state; price change explicit acceptance |
| UI06 | Payment | Two clear selectable cards; simulation notice and no card form; identical amount; unpaid and paid success; controlled failure retry/switch; double-click protection |
| UI07 | Confirmation | Correct reference/copy/price/payment; view bookings; actual PDF EN/AR; Web Share file supported path/fallback/abort behavior; reload no duplicate; private owner only |
| UI08 | Login | Valid/invalid auth, show/hide, Forgot Password, link Sign up, safe return and preserved draft |
| UI09 | Register | Valid name/email/pass/confirm/terms; duplicate case-insensitive rejection; auto-login; login link; no privilege elevation |
| UI10 | My Bookings | Upcoming/Past/Cancelled accurate; only own bookings; details and correct historical amounts; valid share; cancelled not active confirmation; help contact; empty recovery |
| UI11 | Profile | Initials, edit name/email/phone and password with correct current password, field errors, language, links, logout; staff-only admin link |
| UI12 | Help | Phone displays +962 78 819 5186 with canonical tel URL, email and Maps exact links; FAQ opens/closes; policies; public; no hours/reception/contact form |
| UI13 | Supporting | Reset link flow with generic response and token expiration; validation errors; actual email in configured environment (console/test local not real); branded 404/500, correct HTTP status; keyboard modals and safe Back |
| UI14 | Tabs for a no-show, current stay, check-out today, early check-out and cancelled | Tab rules in UI_UX_SPEC.md §10; early check-out is in Past at once |
| UI15 | Payment and offer wording in both languages | "Due at the hotel"; approved offer names; no Remove control |

## Service/database cases (critical)
| ID | Scenario | Expected |
|---|---|---|
| AV01 | past arrival / same or reverse dates | rejected |
| AV02 | today, 1 night with room available | accepted |
| AV03 | capacity excessive/zero, disabled type/room | rejected |
| AV04 | overlapping dates vs boundary same departure | overlap rejected; adjacent allowed |
| AV05 | maintenance overlaps or staff creates conflicting block | unavailable/rejected |
| AV06 | cancel reservation | inventory released; history kept |
| AV07 | two independent simultaneous connections request last room | one confirms; other unavailable; no overlapping records |
| AV08 | direct conflicting insert under PostgreSQL exclusion constraint | rejected |
| AV09 | concurrent maintenance vs final booking | no conflicting confirmed booking/block (shared locking) |
| AV10 | Conflict forced on the first try, then on the retry | Retry takes the locks again; second conflict reports unavailable and writes nothing |
| AV11 | Arrival at and past 24 months; 365 and 366 nights | Limit accepted; past it rejected |
| AV12 | Early check-out | Stored dates unchanged; remaining nights still blocked |
| AV13 | Same-day booking, then staff cancellation that day | Booking accepted; cancellation refused |
| OF01 | Early 13 vs 14 days | ineligible vs eligible 10% |
| OF02 | Long 3 vs 4 nights | ineligible vs eligible 15% |
| OF03 | Suite offer on Classic Room vs suite | rejected vs 10% |
| OF04 | multiple eligible, equal ties, explicit eligible override | best default deterministically; one only; explicit selection respected |
| OF05 | ineligible explicit offer | explain; edit or explicit no-offer; never silent price change |
| OF06 | disabled/expired offer | rejected; new quote/confirmation required |
| OF07 | online vs hotel on same eligible stay | exact same discount/total |
| OF08 | tamper price/offer in POST | server-derived price; no unapproved discount |
| OF09 | Better offer added after the quote; explicit offer; explicit no-offer | Quoted choice kept in every case |
| PR01 | Classic Room 4 nights with Long | 340.000 -51.000 = 289.000 JOD; decimal exact |
| PR02 | admin changes room rate/offer after confirmation | immutable historical prices |
| PR03 | rate/availability/eligibility change after quote | explicit reapproval or unavailability; no silent confirmation |
| PR04 | Terms version changes before confirmation | Return to Checkout; no booking, no attempt |
| PR05 | Midnight in Amman moves a stay from 14 to 13 days | New quote needs acceptance; no booking, no attempt |
| PR06 | Rate that needs rounding at the fourth decimal | `ROUND_HALF_UP`; quote and booking identical |
| PY01 | successful simulation | confirmed+paid simulated in one transaction |
| PY02 | failing simulation | failed attempt durable; no confirmed booking, allocation or payment |
| PY03 | retry failure/switch hotel | successful valid confirmation; no duplicates |
| PY04 | pay at hotel | confirmed+unpaid; due today 0 |
| PY05 | double submit/concurrent same idempotency key/refresh | one booking/payment, same reference |
| PY06 | staff record payment twice | once only |
| PY07 | Every duplicate-check rule on all four paths, including another user's key and a cleared draft | Result matches the table; no retry on a match |
| PY08 | Same failed `attempt_id` sent three times, then the new id | One failed row, same unused id each time, then a second row |
| PY09 | Fail, fail, succeed; and fail, then Pay at Hotel | Three attempts and one booking; one attempt and one booking |
| PY10 | Successful submission repeated, including with another method | Same booking, payment unchanged, no new attempt |
| PY11 | Duplicate submission after staff cancellation | Booking details, no Share Confirmation, no new booking |
| CA01 | guest attempts cancel by direct POST | denied |
| CA02 | staff cancels before arrival | cancelled + releases inventory + retains audit/history |
| CA03 | unpaid cancel / simulated paid cancel | no refund / full simulated refund |
| CA04 | cancel on/after arrival, invalid status transitions | rejected |
| CA05 | Paid online booking cancelled | Refund has actor, time, full amount and kind `simulated` |
| CA06 | Hotel-paid booking cancelled; manual refund without confirmation, before cancellation, and twice | Stays Paid until confirmed; the other attempts are refused |
| CA07 | Payment recorded on a cancelled booking | Refused |
| SE01 | unauthorized guest visits admin or private pages | denied/redirect appropriately |
| SE02 | foreign booking detail, confirmation and PDF | not found/denied without leaking |
| SE03 | staff tries edit own permissions | denied |
| SE04 | CSRF absent; malicious external next; untrusted HTML | rejected/safe behavior |
| SE05 | profile/email change without current pass, duplicate email | rejected |
| SE06 | stale/used reset token, unknown email | invalid token/generic response |
| SE07 | attempted history deletion/unsafe status mutation | denied; record intact |
| SE08 | PDF opened by owner, other guest, staff, signed-out visitor, and after cancellation | Only the owner of a booking that is not cancelled gets it; headers are correct |

## E2E scenarios
- E2E01 new anonymous guest search → details/stay → register → checkout → simulation → confirmation → My Bookings/PDF.
- E2E02 signed-in returning guest browse → select dates → Pay at Hotel → confirmed unpaid → staff records paid.
- E2E03 Offer-first all/suite and eligibility/invalid condition; compare both method totals; preserve state.
- E2E04 controlled simulated failure → retry or switch payment; no duplication or blocked inventory.
- E2E05 staff searches, filters reservation, valid check-in/out, protected inventory/admin functions; test dates and role.
- E2E06 authorized cancellation of future paid/unpaid → booking retained, inventory free, guest sees Cancelled, no valid confirmation sharing.
- E2E07 Arabic true RTL complete journey, switch language mid-flow, PDF EN/AR content/readability, keyboard.
- E2E08 password reset (test email backend, real SMTP when configured), edit profile/password, logout, direct access protection.
- E2E09 unsupported file sharing fallback downloads actual PDF; supported file sharing tested via capability mock plus real device if available; user dismissal no fallback. Test copy reference and direct contact links without initiating calls/messages.

## Browser/responsive/accessibility/performance
Inspect 320/375/390/430 mobile, 768/1024 tablet, 1440/1920 desktop in EN+AR; minimum 390 and 1440 across every core page as time priority. Test Chromium/Firefox/WebKit; genuine Safari/iOS and Android share if devices available, record unavailable hardware. No page-level overflow, clipped labels, obscured sticky controls, unreadable text or missing translation. Primary CTA touch 44–48px target; semantic form labels/required/errors, keyboard navigation, focus visible, modal focus/escape, proper contrast (normal text target 4.5:1, large 3:1), alt text and reduced motion. WCAG 2.2 AA design target, not certification.
Lighthouse mobile public page targets Performance >=90/Accessibility >=95/Best Practices >=95/SEO >=90 where meaningful; LCP <=2.5s, CLS <=0.1; INP <=200ms target needs suitable actual interaction/field data; lab proxy not field proof. Identify images/fonts/JS/query bottlenecks. Optimize, no synthetic delays. Coverage target >=85% Python, all critical business tests passing regardless of coverage %. Record actual measured scores/coverage and environment, not fabricated.

## Release gates
P0 security/data corruption/double booking or P1 unusable critical booking/auth/payments/required major page = block release. P2 limitations fix or document with owner; P3 polish as time permits. 0 known P0/P1, all critical tests and automated suite pass; 12 accessible working primary views and supporting scope; both languages; no dead buttons. Insufficient SMTP/host/device/evaluator approval must be marked not verified, not passed.

## Demo script (5–8 minutes)
1. Open ALMA anonymous, show compact search, rooms, gallery, Arabic briefly, offer terms (explain no prepay).
2. Search available future 4-night stay, choose Classic Room, see 340 -> 289 JOD; sign up/login with demo account (not personal credentials), checkout and simulated online success; show reference/PDF and My Stays.
3. New valid search/reservation with pay-at-hotel, show exact same quote for same stay when inventory allows; confirm unpaid. Demonstrate controlled failure separately to avoid accidental demo failure.
4. Staff access /admin/ with authorized demo credentials provided privately, find booking, record payment, cancel a future reservation and show released inventory/history, demonstrate status updates on guest refresh. Use another booking for check-in/out rather than same cancelled one.
5. Show code structure/services, PostgreSQL constraint/transaction, tests and actual PROMPT.md. Show desktop/mobile screenshots/actual demo; note unverified tests if any. No real payment or email addresses used for tests.
6. Source code + confirmed deployment URL or clearly labeled local runnable demo; record evaluator approval of page count and tool use separately.

## Actual result template
Date / commit / environment / test ID / exact command / expected / observed / PASS FAIL BLOCKED NOT RUN / evidence / severity / owner / fix / retest. No results yet.
