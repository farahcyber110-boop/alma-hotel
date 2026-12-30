# User flows and navigation

## Proposed routing (Django named routes; exact path conventions can be reviewed by Opus)
12 core guest views; same templates/language system for English and Arabic, not duplicated pages. Supporting subviews can use routes or modal states, not primary navigation destinations.

| Page | Path | Access |
|---|---|---|
| Home | / | Public |
| Rooms/Search Results | /rooms/ | Public, GET search params |
| Room Details | /rooms/<slug>/ | Public |
| Offers | /offers/ | Public |
| Checkout | /checkout/ | Login + valid draft |
| Payment | /payment/ | Login + reviewed valid draft |
| Confirmation | /confirmation/<reference>/ | Owner |
| Login | /login/ | Public |
| Register | /register/ | Public |
| My Bookings | /my-bookings/ | Login |
| Profile | /account/ | Login |
| Help & Contact | /help/ | Public |

Supporting examples: /rooms/<slug>/stay/ full-screen stay selector; /offers/<slug>/ details; /my-bookings/<reference>/ details; owner-only PDF endpoint; profile/password edit subviews; password reset request/done/confirm/complete (no account enumeration); policies; language POST; logout POST; /admin/ internal. 404/500 are error templates, not menu items. Use Django reverse, no dead links. Endpoint count is not core guest page count; evaluator confirmation pending.

## 3 entries, one booking engine
1. Search first: Home dates+guests → available Rooms → Room Details → Select Your Stay prefilled (review/check, no repeated input) → Book Now.
2. Browse first: Home card or Rooms tab → all active types → Room Details → full-screen Select Your Stay → check availability and pricing → Book Now.
3. Offer first: Offer card → compact Offer Details → eligible room types (or direct ALMA Suite) → Room Details → Select Your Stay → validate eligibility/availability → Book Now.
All converge: save draft in server-side session → if anonymous Login / Register (auto-login on signup) → revalidate → Checkout guest details/terms → Payment → confirm atomic → Confirmation → My Bookings.

No user cancellation: My Stays → View Details → Contact Hotel / phone → authorized staff cancel, future inventory freed, visible on refresh. Confirmed booking can share PDF via Share Confirmation. Cancelled record remains visible but cannot be shared as an active confirmation.

## Navigation & state
- Mobile primary bottom tabs: Home, Rooms, Offers, My Stays, Account. Active label+icon state. Desktop top nav corresponding items with account/language. No permanent guest sidebar. Logo links Home; language available on primary and booking/auth pages where appropriate.
- Hide primary mobile nav on details, stay selector, offer detail, auth, checkout/payment/confirmation, booking details, Help and policy/error subviews; use logical Back via explicitly valid destination (not only browser history). On desktop retain focused checkout shell without distracting main navigation, with back and steps.
- Account tab or My Stays when anonymous redirects to login; after login return to intended profile/bookings. Public Help accessible via Home/footer; language switch available publicly.
- Search parameters may use GET; booking draft fields and selected offer persisted via server session (room type, dates, guests, explicit offer selection including no-offer preference, guest form, accepted quote/version, checkout attempt token, intended route). Never store card data or trust prices from client. Keep minimal personal data in server-side session only as needed; clear draft after successful confirmation/logout as appropriate without losing idempotency response.
- Validate safe local return path; preserve context across register/login/session rotation and language switch; prevent direct access to checkout/payment without complete valid draft; show actionable message and route back to relevant stage.
- Back/edit room/dates/guests invalidates old quote and stale terms/payment data as needed; confirm new price explicitly before final submit. Store booking reference in completed request mapping to redirect duplicate POST to same owner confirmation.
- The payment form carries the signed checkout token, so a repeated submission is recognised even after the session draft is cleared. A cancelled match opens Booking Details.
- Successful mutations use POST-redirect-GET; HTMX partial updates are optional enhancement, not separate pages. On error retain valid fields; no sensitive details in URL or logs.

## Navigation action checks
Logo/Home→Home; Check Availability→results or stay quote; View All→Rooms/Offers; View Details→correct room/booking; Select Dates→full-screen picker; Edit Search→compact date editor; Book with This Offer→eligible types; Book Now→auth/checkout; login/register links→other auth route with context; Continue to Payment→payment; Confirm/Simulate→validated idempotent booking or error; View My Bookings→owner list; Share Confirmation→share supported PDF or download; Copy Reference→clipboard with feedback/fallback; Edit Profile→form; Save Changes→validated update; Change Password→native Django; logout→Home; Phone/Email/Location→direct links; Help/Policies→public information; no placeholders.
