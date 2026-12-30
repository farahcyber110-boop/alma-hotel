# UI/UX specification — approved baseline

## Reference hierarchy
Use the first approved Home concept for brand and component consistency. These pictures are visual mockups (not exact screenshot targets or embeddable UIs). Text requirements below override incidental elements appearing in them. Do not implement rejected versions, copy unrelated proprietary UI, or reuse generated mockups as backgrounds.

| Image in docs/references/ | How to use |
|---|---|
| 00-brand-reference.webp | Original supplied hotel website: mood, logo direction, colors and photography only. Do not reproduce its long marketing layout. |
| 01-home-master.png | **Master visual reference** — original approved Home WITH the date/guest search visible in the floating card. Use approved marketing copy. No duplicated account icon. |
| 02-rooms.png | Card typography/images, two browse vs search modes; remove Add Your Dates, date icon, filters/sorting/favorites and unapproved discount labels in browse. |
| 03-room-details.png | Gallery/specifications and booking CTA; no favorites, unapproved taxes/fees, long date form. |
| 04-select-your-stay.webp | User-selected middle screen: compact **full-screen** stay picker, not a bottom sheet or long inline details page. |
| 05-offers.png | Editorial offer cards/details; use only the three approved offers and conditions. |
| 06-checkout.png | First screen for Checkout: booking summary, guest data, terms and CTA. |
| 07-payment.png | Side-by-side selectable cards; remove card brands, real card form and unapproved fees; clearly simulation. |
| 08-confirmation.png | Confirmed check, summary, reference copy, price and payment state; exactly View My Bookings + Share Confirmation as prominent actions. |
| 09-authentication.png | Typography, mood and forms. No decorative photo (amendment A7). Remove tabs, Google/social login, separate account-created screen. Use reciprocal bottom text links. |

## Design system
Warm Luxury Minimalism, app-first; warm editorial photography (limestone, walnut, ivory, Amman skyline). Use chosen palette as proposed tokens: ivory #F5F2EB, white #FFFFFF, sand #D8C9B5 / pale #E9E0D1, muted gold #B49A65 for accents, espresso #332B26 for primary buttons/headings, warm gray #70665C secondary text. Use darker gold #94763E only where measured contrast passes, otherwise espresso. Success #386641, error #A45A4D with icon + text, not color alone. English headings Cormorant Garamond, UI Inter; Arabic headings El Messiri, UI Tajawal (owner's choice, 2026-12-30; the PDF keeps IBM Plex Sans Arabic). Verify font licensing and self-host suitable WOFF2 with font-display swap. Accessible Lucide icons. Deliberate spacing (4/8/16/24/32/48/64/96), soft corners (roughly 8–12 px cards/forms), subtle borders/shadows, minimal transitions, no glass, giant marketing hero, excessive badges or decorative labels. Touch targets target 44–48px; legible body ~16px. Max desktop container ~1280px. Use real image assets optimized as WebP/AVIF; widths and heights to prevent layout shift; no automatic slideshow/video. Use native accessible controls or progressively enhanced custom controls; make dialogs focus-trapped/escape-close, restore focus. Respect safe area and reduced motion.

Global: English default with AR/EN switch, true lang/dir, logical CSS, mirrored layout/icons where directional, stable booking context; all UI including validation, content and PDF localized. Mobile bottom nav persistent on primary screens (Home, Rooms, Offers, My Stays, Account); desktop top navigation with account and language. Keep visible content clear above fixed bars; no permanent sidebar for guest UI. Booking/auth/detail flows use a back button and appropriate sticky action (no double bottom bar); checkout/payment use step indicator. Admin separate.

## UI refinement 02 (guest interface)
These rules replace the older wording above and below where they differ.

- **Surfaces:** ivory page; cards use a near-ivory surface (#FBF9F5), a thin sand border, 8 px corners and no shadow. Only the Home booking bar and a hovered card are raised. Blocking errors use #B42318; success #386641.
- **Brand:** ALMA in English, ألمى in Arabic, in headers, footer and page titles.
- **Language:** a dropdown button (globe, `EN` or `AR`, chevron) with a subtle rounded border; white over the hero, dark brown elsewhere. Options English and العربية, gold check on the current one. Escape, an outside press or leaving it closes the menu.
- **Phone numbers:** a searchable country selector, Jordan by default; stored in E.164.
- **Errors:** message beside the field with an icon, red border, focus on the first one. A message is cleared in the page only for checks the browser can repeat (required, email shape, phone, password match, past check-in, check-out order); all others wait for the server.
- **Desktop layouts:** full-width Home hero with the header over it and a one-row booking bar; two columns on Room Details, Select Your Stay (after a successful check), Checkout, Payment, Booking Details and Offer Details. Phones keep the single column.
- **Booking steps:** numbered Checkout, Payment, Confirmation; done stages show a tick; none is a link; all are done on Confirmation.
- **Status badges:** confirmed green, checked in blue, checked out neutral, cancelled red.
- **Footer:** at the bottom of short pages; from 768 px, with hotel phone, email and location from hotel settings.
- **Motion (UI refinement 03):** hover, scroll-reveal, hero, page-fade and feedback effects as listed in `UI_REFINEMENT_03_REPORT.md`; all optional, off with reduced motion, and nothing depends on them.

## Main screens (12 core)
Route patterns are proposed in USER_FLOWS.md. Page 03 subview, offer details, booking details, password reset, policy/error templates are supporting screens, not standalone core pages. Do not hide actions behind fake links.

### 01 Home — master
- App header: logo (Home), language. Account only once in bottom tab on mobile; desktop account control in navbar.
- Compact creative hero with warm photo and exact heading **A Stay to remember** / **Where peaceful stays become unforgettable memories in Amman.**. Visible floating booking card overlapping hero (Option 1 chosen, not on-demand variant). Fields: Check-in, Check-out, Guests (1–4); no destination or room count. Check Availability primary CTA. Default proposal today/tomorrow, 2 guests; values editable and same valid search context preserved. Date picker clear labels, no past and checkout after checkin.
- Rooms & Suites horizontal swipe on mobile, next card partially visible; three columns desktop. Card: photo/name/capacity/size/from nightly JOD; card and View All lead to details/list.
- Exclusive Offers compact cards, View All; selected offer opens details. The ALMA Experience informative items Signature Restaurant, Spa & Bath, ALMA Lounge (owner-approved 2026-12-30); no separate service booking.
- Help link and compact desktop footer with Help, Privacy and Terms. No guest reviews, giant footer or duplicate CTA. Do not display availability if no verified dates.
- Valid search navigates to filtered Rooms with dates/guests; invalid shows inline errors.

### 02 Rooms & Suites / Search Results
- Browse mode when opened via Rooms tab or View All: heading, simple vertical large cards on mobile; three comparable cards desktop; all active types. No Add Your Dates/date icon/facets/sorting/favorites. Name, image, capacity, area, from nightly JOD, View Details.
- Search mode only after Home search: compact summary of dates, nights, guests with Edit (opens concise date/guest editor); display only types with available inventory and compatible capacity. No results: edit dates/guests and return to browsing. Changing dates revalidates. Preserve search context into details.
- Offer mode: selected offer banner with condition and applicable types; show potential discounted rates only as conditional until validated. Suite Escape may link directly to suite.

### 03 Room Details + Select Your Stay supporting view
- Large swipe gallery incl. thumbnails/dots where useful; fullscreen accessible viewer; room name, description, size/capacity/bed/view and amenity icons/labels. No long reservation form inside details.
- Mobile sticky booking bar From nightly price + Select Dates (when no verified stay); desktop side summary. Back to previous list preserving context.
- Select Dates opens compact full-screen **Select Your Stay** (middle screen of reference, dedicated subview). Show small room identity/summary, arrival date, departure date, guests, Check Availability, visible validation. Prefill previous Home search selections when provided; no time fields; one room. If dates already checked, let user review stay without redundant typing; verify again when needed.
- On available: display nights, nightly rate, subtotal, eligible chosen offer, discount and total; Book Now. If more than one eligible offer choose best by default with a compact selection control; allow another eligible one; no stacking. If explicitly chosen ineligible, explain change dates or continue without offer; no silent switch.
- On unavailable: clear message, Change Dates and alternative rooms. Changing any dates/guests invalidates stale quote. Book Now requires auth then checkout; no hold.

### 04 Special Offers
- Rich full-width vertical offer cards (desktop grid): image, title, discount, short terms and Book with This Offer. Compact Offer Details subview provides exact eligibility; no unnecessary marketing copy.
- Book with This Offer goes to eligible room list (all for Early/Longer, only suite -> direct suite details). Preserve selected offer throughout. Price labeled conditional until dates/eligibility validated.
- No extra offers from mockup. Clear ineligible state; same final total for both payment methods.

### 05 Checkout
- Focused booking shell, indicator Checkout → Payment → Confirmation; no main navigation. Back preserves draft.
- Booking summary: room photo/name, dates, occupants, nights, offer. Guest information prefilled from profile: name/email/phone (phone collected if not set); allow reservation-specific edits. Special Requests optional (not guaranteed, max 500 chars).
- Server price breakdown subtotal, discount if applied, total JOD. No extra taxes/fees.
- Required Terms & Conditions acknowledgement includes cancellation policy; Privacy link available. Continue to Payment validates and preserves details; revalidation when dates/prices/offer/inventory change, obtain explicit acceptance of changed price.

### 06 Payment
- Same step shell and summary, two **side-by-side** selectable radio cards on typical mobile and desktop; if tiny screen/RTL wrapping makes labels unusable, stack accessibly without overflow. Large icon, name, short method description, visible selected border and radio. Default selection proposal: Pay at Hotel to avoid accidental simulation; explicitly confirm.
- Pay at Hotel: due today 0, due at hotel final total, Confirm Booking.
- Online Payment (Demo): due now simulated final total; no actual payment or card inputs; Simulate Payment / Confirm action. Explicit no real charge notice. Disable double submit visually; enforce server idempotency.
- Failure stays on screen, friendly reason + retry or switch method. Price does not change on method switch.

### 07 Booking Confirmation
- Green confirmation check and Booking Confirmed!, brief thank-you, actual booking ref + copy, room image and summary (dates, guests, nights), price/offer/total and payment state (Paid — demo or Total Due at Hotel). No unsupported fees.
- Primary View My Bookings, secondary Share Confirmation ONLY as main actions; share PDF through native file sharing on supported HTTPS browser/device, fallback PDF download from same action. Cancelled share does not trigger fallback. No second download button.
- PDF file includes reference, hotel/contact, stay details, snapshot prices/discount and payment status, English/Arabic typography. Owner-only.
- Reload is read-only, same booking; no second confirmation.
- If the booking is cancelled, this address redirects its owner to Booking Details, without Share Confirmation.

### 08 Login
- Clean ALMA header (logo, no decorative photo), Welcome Back, Email, Password, show/hide, Forgot Password?, Log In, footer "Don't have an account? Sign up". No tabs, Google, social, OTP.
- If reached from booking, concise saved context and correct safe return; do not guarantee price/room. Error inline, password field may clear for security, other values preserved. Back allows guest browsing.

### 09 Register
- Same visual language as Login, no decorative photo. Full Name, Email, Password, Confirm Password, required terms/privacy acknowledgement, Create Account, "Already have an account? Log in". Phone requested at checkout or profile, not mandatory signup. No external auth.
- Valid signup auto signs in and navigates to original destination; no separate success popup/screen. Public signup always guest; preserve session.

### 10 My Bookings
- Authenticated only; tabs Upcoming (default, includes current stay), Past, Cancelled. Booking cards display room, reference/status, dates, guests/nights, payment and total; View Details. Empty tab copy and Explore Rooms when appropriate. Tab sorted sensibly.
- Tab rules:
  - **Cancelled:** status is Cancelled.
  - **Past:** status is Checked-out, or any other non-cancelled booking whose check-out date is today or earlier in Amman.
  - **Upcoming:** every other booking, including the current stay.
  - An early check-out moves to Past immediately. Its original dates and room allocation do not change, and its remaining nights stay blocked.
- Booking Details supporting full view: booking status, copy reference, photo, guest and stay, prices, payment, Share Confirmation when valid, Contact Hotel and policy. No edit or self-cancel. Cancelled booking never presented/shared as valid confirmation. Staff updates visible on refresh.
- Read-only snapshots reflect original sale even when admin modifies pricing/profile.

### 11 My Profile / My Account
- Initials avatar (no image uploads); name, email, phone (may be not added); Edit Profile supporting form, change password supporting form, language, Help & Contact, Privacy, Terms, Log Out; admin link only authorized staff. Desktop/guest nav account access.
- Guest Account/My Stays routes to Login; help/language reachable publicly from Home/header.
- Edit Profile allows name/email/phone; current password required for email changes; duplicate email rejected case-insensitively. Change Password current/new/confirm. Success and field errors. Logout via POST returns Home.

### 12 Help & Contact
- Compact text header "We're here for you." on the ALMA palette, no decorative photo (not a long marketing page).
- Contact Us rows labeled **Phone, Email, Location**, not Reception. Use actual supplied values via HotelProfile, tel/mailto/direct Maps URL, no API.
- FAQ accordion: cancellation, payment, confirmation, offers. Hotel Policies: Terms & Conditions, Privacy Policy.
- No Hotel Information hours section, no check-in/out times, early/late check-in or opening hours; no send-message form/ContactMessage, no chat/map embed. Public access, back navigation.

## Supporting screens
- Forgot Password → generic Check Your Email (same response for unknown email) → secure reset link → new/confirm password → Login. SMTP required for real delivery; console/test backend locally only.
- Privacy / Terms accessible text views/dialogs in both languages, cancellation section inside Terms. Explicit owner-approved wording before public deployment.
- Branded 404, 500 (and appropriate 403/CSRF fallback); back Home; preserve HTTP status, no debug traces. Never leak booking data.
- Loading feedback only for real requests, empty/no-results, retryable errors, inline field errors, disabled/in-flight submissions, successful feedback. No artificial delays.

## Acceptance and responsive
Mobile 320–430, tablet 768/1024, desktop 1440/1920; inspect all core pages and subviews in both languages; no horizontal document overflow; intentional horizontal room carousel is fine. No clipping, controls or fixed bars obscure content. Use keyboard/focus, semantic elements, useful alt, accessible status. See TEST_PLAN.md for tests. Any changes from references must support the agreed behavior, not invent new features.
