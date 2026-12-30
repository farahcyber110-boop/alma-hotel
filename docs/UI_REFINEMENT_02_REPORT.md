# UI refinement 02: guest interface

- **Date:** 2026-12-30. **Done by:** Claude Sonnet 5.6 in Claude Code. **Baseline:** `9d98e68`.
- **State:** **approved by the owner on 2026-12-30** and committed locally. Not pushed. Stage 07 and motion design not started.

## Screen by screen

| # | Screen | What changed |
|---|---|---|
| All | Shell | ألمى in Arabic (header, footer, titles); `EN` / `AR` language dropdown; footer pinned to the bottom of short pages; lighter cards and smaller corners |
| 4 | Home | Full-width hero with the header over it from 768 px; booking bar in one row from 1024 px; larger section headings; offers on a beige band with photos and gold badges; The ALMA Experience with one large and two stacked photos on large screens; espresso footer with contacts |
| 5 | Room cards, Rooms | Larger name, short description, divider, "View Details" as a directional link, border and shadow on hover; empty-result state |
| 6 | Room Details | Gallery and thumbnails on one side, all details, price and action on the other. Gallery behaviour unchanged |
| 7 | Select Your Stay | Single column until the room is found free, then two columns |
| 8 | Booking steps | Numbered, with ticks for done stages; all done on Confirmation; no links |
| 9 | Checkout | Two columns; bordered terms row; details kept across "Edit" |
| 10 | Payment | Two columns; beige selected card; payment-card icon; due-now and due-at-hotel on both cards |
| 11 | Confirmation | Beige reference card, larger photo on desktop, separate payment block, actions side by side |
| 12 | My Bookings | Thumbnail, coloured status badge, underlined tabs, compact row on desktop |
| 13 | Booking Details | Two columns; labelled guest details with icons; "Need help with your booking?" with phone and email |
| 14 | Empty states | Gold icon, title, one line, Explore Rooms where it applies |
| 15, 16 | Offers, Offer Details | Discount badge, primary booking button, details as a link; image beside the text on desktop |
| 17 | My Account | Larger initials, three groups with icons and arrows, red Log Out. Administration still staff only |
| 18, 19 | Profile and sign-in forms | Password checklist; current password shown once the email changes (always shown without JavaScript); "Forgot Password?" at the logical end; clearer Sign up link |
| 20 | Help | Arrows on rows, plus and minus on questions, beige open question |
| 21 | Terms, Privacy | Text and layout unchanged; only the shared shell and card style, and the page title |

## Shared design system

- **Arabic fonts** changed after the first review, at the owner's choice from a comparison: El Messiri for headings and Tajawal for text, replacing Noto Naskh Arabic and IBM Plex Sans Arabic on the site. Both are OFL, self-hosted through pinned `@fontsource` packages. The PDF keeps IBM Plex. The Arabic admin does not use the site fonts.
- Tokens in `assets/css/app.css`: error `#B42318`, info `#1F5A85`, surface `#FBF9F5`, smaller radii, two shadows.
- New components in `templates/components/`: `brand`, `booking_step`, `consent`, `empty_state`, `error_list`, `menu_link`, `offer_badge`, `password_rules`, `status_badge`. New Lucide icons in `templates/icons/`.
- Errors: red border, icon and message, focus and scroll to the first one. The page removes a message only for checks it can repeat: required, email shape, phone, password match, past check-in, check-out order. A taken email, wrong password, weak password, attempt limit and other date rules stay until the form is sent again.

## The ALMA Experience: owner-approved content and photos

Changed after the first review. The layout is unchanged: the restaurant leads, Spa & Bath and ALMA Lounge are stacked beside it on large screens, and all three stack in that order on phones. Information only: no buttons, links, pages or booking.

| Order | English / Arabic | Icon | Owner's file |
|---|---|---|---|
| 1 | Signature Restaurant / مطعم ألمى | Utensils | `ALMA-Signature-Restaurant.png` |
| 2 | Spa & Bath / السبا والحمّام | Flower2 | `ALMA-Spa-and-Bath.png` |
| 3 | ALMA Lounge / لاونج ألمى | Coffee | `ALMA-Executive-Lounge.png` |

Subtitle added under the title; descriptions and subtitle are the approved wording in both languages. Each photo's alternative text is "Photo of <name>" / "صورة <name>", so it follows an admin rename.

**Files:** `templates/core/home.html`, `apps/core/seed_data.py`, `apps/rooms/models.py` and migration `0004_experience_lounge_icon` (adds the Coffee choice; no table change), `templates/icons/coffee.svg`, `scripts/copy-assets.mjs`, `scripts/optimize_photos.py`, `locale/ar`, six WebP files in `static/images/`, `tests/test_ui_refinement.py`, `tests/test_pages.py`, `docs/CONTENT.md`, `docs/UI_UX_SPEC.md`.

**Photos:** resized and converted to WebP at quality 86, with no retouching or cropping of the files. The originals are copied byte for byte to `../ALMA_Photos/experience/`, outside Git.

| Photo | Original PNG | 1280 px | 640 px | PSNR (1280 px) |
|---|---|---|---|---|
| Restaurant | 2372 KB | 175 KB | 53 KB | 38.8 dB |
| Spa & Bath | 2432 KB | 113 KB | 30 KB | 38.4 dB |
| Lounge | 2470 KB | 140 KB | 40 KB | 37.5 dB |

**Cropping on screen** (share of each photo that stays visible):

| Width | Restaurant | Spa, Lounge |
|---|---|---|
| 390 px | 100% | 100% |
| 768 px (three columns) | 83% | 75% |
| 1024 px | 88% | 100% |
| 1440 px | 94% | 100% |

At 768 px the sides of the two wide photos are trimmed; the lounge loses part of its left window.

**Verification:** `pytest` 390 passed (2 new tests); Ruff, `manage.py check`, `makemigrations --check`, `msgfmt --check` passed, no untranslated Arabic string; Home at 390, 768, 1024, 1440 px in English and Arabic with no sideways scroll, console error or axe violation; `smoke_discovery.py` in Chromium, 0 failures. Not rerun for this change: other browsers, the all-screens script, Lighthouse.

**Data:** the local database's three featured rows were updated in place, only those rows; they remain editable in the admin. Old photos stay in `static/images/` and `media/`. A database seeded **before** this change keeps its old rows, and running `seed_demo` there would add new ones beside them: rename or unfeature the old rows in the admin first.

## Room type names and language dropdown

**Names:** Deluxe Room is now Classic Room / غرفة كلاسيك and Executive Room is Premium Room / غرفة بريميوم, including photo descriptions, seed data, the PDF sample, tests and current specifications. ALMA Suite is unchanged. IDs, room numbers, prices, inventory and booking logic are unchanged. Web addresses are now `/rooms/classic-room/` and `/rooms/premium-room/`; the old ones (room and stay pages) redirect permanently, keeping the query. Migration `0005_rename_room_types` renames the addresses, and the names where staff have not changed them, in any existing database. At the owner's request the stored room name was also updated on the two local test bookings that had the old one; no other booking field changed. The local database's six photo descriptions were updated in place; in any other database seeded before this change they keep the old wording until edited in the admin.

**Language menu:** globe, `EN` or `AR` and a chevron, replacing the segmented toggle. White over the Home photograph (from 768 px, where the header overlays it), dark brown elsewhere. English and العربية, with a gold check on the current one. It is a native disclosure, so it works from the keyboard and without JavaScript; with JavaScript it also closes on Escape, an outside press, leaving it or choosing the current language. Typed details still survive a switch. The admin's switcher is unchanged.

**Verification:** `pytest` 392 passed; Ruff, `manage.py check`, `makemigrations --check` passed; menu open and closed on Home, Rooms and Room Details at 320, 390, 768, 1440 px in EN and AR in Chromium, Firefox and WebKit (on screen, not covered, 44 px options, no overflow; axe clean in Chromium), and on Account at 390 px; `ui_screens.py` 162 screenshots, 0 problems; `smoke_refinement.py`, `smoke_discovery.py`, `smoke_shell.py`, `smoke_accounts.py`, `smoke_booking.py`, `smoke_stays.py` in Chromium, 0 failures. The browser scripts and one Help test were adjusted to open the menu and to tell it apart from the FAQ. Screenshots: `output/screens/ui02/language/`.

**After the address change:** 295 focused tests and `smoke_discovery.py` (Chromium) passed; the full suite, other journeys and screenshots were not rerun, as the owner asked.

## Follow-up corrections

- **Home hero:** title and subtitle are centred on the height of the photograph (they were 64 to 73% down on tablet and desktop). Horizontal position, image size, header and booking bar are unchanged, measured before and after at 320, 390, 768, 1440 and 1920 px in EN and AR, with no sideways scroll. Screenshots: `output/screens/ui02/hero-center/`; the Home shots in `after/` predate this.
- **Hero title:** the last word ("remember", "الذاكرة") is on its own line at every width, set by a maximum width in `em`; the wording is unchanged. Checked at 320, 390, 768, 1440, 1920 px in Chromium, Firefox and WebKit.
- **Test bookings:** "جناح ألما" corrected to "جناح ألمى" on the two local ALMA Suite bookings, in the stored room name and the stored offer name. No other field changed; this is local data, not part of the commit.

## Server-side changes

Apart from the icon choice and the room rename above, no model, migration, permission, price, availability, payment, cancellation or refund change.

- `apps/core/context_processors.py`: hotel contacts for the footer.
- `apps/bookings/my_stays.py`: the room's cover photo for each list entry.
- `apps/accounts/forms.py`, `apps/rooms/stay.py`: error codes added to four existing messages. Rules and wording are the same.
- `locale/ar`: new Arabic strings; four entries no page uses any more were removed.

## Verification

Run on a throwaway database, which was dropped afterwards.

| Check | Result |
|---|---|
| Baseline before editing: `pytest`, Ruff | 381 passed; clean |
| `pytest --cov` after | **388 passed**, 98% coverage (7 new tests) |
| `ui_screens.py`: every guest screen, EN and AR, 390, 768, 1440 px | 162 screenshots; no sideways scroll, small touch target, console error or axe violation (WCAG 2.0 to 2.2 A and AA) |
| `smoke_refinement.py` (new): Chromium, Firefox, WebKit | 34 / 0 in each |
| `smoke_discovery.py`: Chromium, Firefox, WebKit | 194 / 0 in each |
| `smoke_booking.py`: Chromium; Firefox and WebKit | 146 / 0; 145 / 0 |
| `smoke_accounts.py`, `smoke_stays.py`: Chromium | 591 / 0; 363 / 0 |
| `smoke_shell.py`: Chromium | 6 / 0 |
| Ruff, Bandit, `manage.py check`, `makemigrations --check`, `msgfmt --check`, `npm audit` | passed |

Found by these checks and fixed: the toggle's spoken names did not contain its visible text; grey text on beige was below contrast; the guest-details list had invalid markup; the footer links were 36 px high.

After the Arabic font change, `ui_screens.py` (162, no findings), the shell, discovery, accounts and booking journeys (Chromium) and 60 targeted tests were run again and passed; the other rows were not repeated.

`smoke_discovery.py` needed one selector change, because "Offer Details" is now a link and no longer a bordered button.

**Not run** (planned for after motion design): the full `qa_audit.py`, Lighthouse, `pip_audit`, `smoke_admin_a11y.py` (the admin was not edited), `check --deploy`, the repeated concurrency loop, real devices, real Safari, a screen reader. Accounts, My Bookings and shell journeys were run in Chromium only.

## Deviations and things to review

1. **Contact details are now on every desktop page.** The new footer shows the phone, email and location from hotel settings. The email there now looks like a personal address; change it in the admin if it should not be that visible.
2. **Hover styling:** the request mentions hover styling asked for earlier, which is not recorded in the project. It is a gold border and soft shadow, without movement.
3. **Editing the stay from Checkout** keeps typed details (in this browser tab, for this account) but not the terms tick, so a new price is accepted again.
4. **Online payment card** has an added "Due at the hotel 0.000" line, to separate the two amounts.
5. **Hero photo:** after the review the owner supplied a sharper 2882 × 1314 copy, now used, with much lighter shading and a soft text shadow. A 2880 px version (258 KB) serves large and very dense screens, including some phones; the earlier largest was 89 KB. Loading speed was not measured again. Only the home journey (`smoke_discovery.py`, Chromium) was rerun.
6. **New Arabic wording** (empty states, password checklist, account groups, help heading on Booking Details) needs your reading.
7. The footer stays hidden below 768 px, as before.

## Still open from stage 06

Unchanged: uploaded photos are not served with `DEBUG=False` and password-reset email has no SMTP (both block a public release); the sign-in limit behind a proxy; Pillow CVE-2026-137940; and the other items in `TEST_RESULTS.md`. Whether exactly 10 pages are required remains the evaluator's decision.

## Screenshots

In `output/screens/ui02/` (not in Git, so the images below show only on this computer). `after/` was retaken after the latest changes; the section and menu close-ups are in `experience/` and `language/`. `after/` has every screen as `<screen>-<en|ar>-<width>.png`; `before/` has the baseline at 390 and 1440 px, without Booking Details, which the script first captured wrongly. The footer in them shows the configured contacts.

| | English | Arabic |
|---|---|---|
| Home, desktop | ![](../output/screens/ui02/after/home-en-1440.png) | ![](../output/screens/ui02/after/home-ar-1440.png) |
| Home, mobile | ![](../output/screens/ui02/after/home-en-390.png) | ![](../output/screens/ui02/after/home-ar-390.png) |
| Checkout errors, desktop | ![](../output/screens/ui02/after/checkout-errors-en-1440.png) | ![](../output/screens/ui02/after/checkout-errors-ar-1440.png) |
| Payment, mobile | ![](../output/screens/ui02/after/payment-en-390.png) | ![](../output/screens/ui02/after/payment-ar-390.png) |
| Home, tablet | ![](../output/screens/ui02/after/home-en-768.png) | ![](../output/screens/ui02/after/home-ar-768.png) |
| Experience section, desktop | ![](../output/screens/ui02/experience/section-en-1440.png) | ![](../output/screens/ui02/experience/section-ar-1440.png) |
| Booking Details, desktop | ![](../output/screens/ui02/after/booking-detail-en-1440.png) | ![](../output/screens/ui02/after/booking-detail-ar-1440.png) |
