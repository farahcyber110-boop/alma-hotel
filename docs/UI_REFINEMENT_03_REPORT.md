# UI refinement 03: interactive web and motion design

- **Date:** 2026-12-30. **Done by:** Claude Sonnet 5.6 in Claude Code. **Baseline:** `f069ea7`.
- **State:** implemented and tested; **motion design approved by the owner on 2026-12-30**; committed locally with the phone input below. Not pushed. Stage 07 and Android not started.

Design, layout, typography, colours, images, wording, booking logic and the admin are unchanged. The motion system adds no library; the phone input adds two.

## Implemented effects

All motion shares one easing curve, `cubic-bezier(0.22, 0.61, 0.36, 1)`, and three durations: 160, 260 and 650 ms. No bounce, loop or parallax.

| Area | Effect |
|---|---|
| Room, offer and Experience photos | Zoom to 104% inside their frame on hover or keyboard focus of the card |
| Cards | Gold border and soft shadow fade in, also on keyboard focus |
| Navigation and links | Gold underline grows from the centre in the desktop menu; underlines fade in on footer and arrow links; arrows move 3 px toward the reading direction's end |
| Buttons and tab bar | Slightly lighter and raised on hover; scale to 98% (tab bar 96%) when pressed |
| Home sections | Fade and rise 1.25rem, once, when scrolled to; cards arriving together are 90 ms apart |
| Rooms and Offers lists | The first three cards enter 90 ms apart; later ones rise when reached |
| Hero | Title, then subtitle, fade up (800 ms); the photograph settles from 106% to its approved framing over 7 s, once. Final positions are the approved ones |
| Page changes | 220 ms cross-fade with the phone tab bar held still, through CSS cross-document view transitions; other browsers change page as before. No script and no delay |
| Language menu, FAQ | Menu eases down and the chevron turns; answers open with a height transition where the browser supports it, otherwise a fade |
| Gallery, tabs | Smooth slide between photos; full-screen viewer fades; booking lists and empty states enter gently |
| Feedback | Error messages and notices ease in; field, payment-card and password-rule colours transition; the confirmation tick scales in once |

## Accessibility and fallbacks

- **Reduced motion:** every effect is inside `prefers-reduced-motion: no-preference`, on top of the existing global reset, and the script does nothing. No transition, zoom, entrance or page fade runs.
- **Without JavaScript:** nothing is hidden. Reveals are added by script only; the CSS entrances end fully visible.
- **Content is never stranded:** only content below the screen waits; its position is checked on scroll, so a jump past it (End key, fast fling) shows it too; keyboard focus inside a waiting block shows it at once. Printing is unaffected.
- **Screen readers:** waiting content is only transparent, so it stays in the reading and tab order.
- **RTL:** underlines grow from the centre and arrow movement is mirrored.
- **Hover** effects that have no focus equivalent are limited to devices that can hover.

## Performance

- Only opacity, position and scale move, so the pages do not reflow (the FAQ height transition is the one exception).
- CSS 50.4 → 54.7 KB, JavaScript 12.4 → 14.9 KB, both before compression.
- Layout shift on Home, Rooms and Offers was under 0.05 in Chromium at every tested width.
- Loading speed (Lighthouse) was not measured. The hero title now starts transparent for a fraction of a second, which a later measurement should check.

## Files

`assets/css/motion.css` (new, imported by `app.css`), `static/js/app.js`, `scripts/smoke_motion.py` (new), `scripts/ui_screens.py` (captures with reduced motion), and classes or data attributes only in `core/home.html`, `rooms/list.html`, `rooms/detail.html`, `offers/list.html`, `bookings/my_bookings.html`, `bookings/select_stay.html`, `bookings/confirmation.html` and the `header`, `footer`, `bottom_nav`, `room_card` and `empty_state` components.

## Test results

Run on throwaway databases, dropped afterwards.

| Check | Result |
|---|---|
| `smoke_motion.py` (new): Chromium; Firefox; WebKit | 216 / 0; 190 / 0; 190 / 0 |
| `smoke_discovery.py`, `smoke_refinement.py`: all three engines | 0 failures |
| `smoke_accounts.py`, `smoke_booking.py`, `smoke_stays.py`, `smoke_shell.py`: Chromium | 0 failures |
| `ui_screens.py`: every guest screen, EN and AR, 390, 768, 1440 px, reduced motion | 162 screenshots, 0 problems (overflow, touch targets, console, axe) |
| Focused `pytest` (pages, refinement, shell, help, my bookings, checkout pages) | 105 passed |
| Ruff, `npm run build` | passed |

`smoke_motion.py` covers 320, 390, 768 and 1440 px in EN and AR: everything below the screen arrives and never hides again, a jump to the end leaves nothing hidden, no sideways scroll or console error, reduced motion runs no animation, no-JavaScript shows everything, hero text and photograph end in their approved positions, hover, menu, FAQ, gallery, page fade (Chromium) and keyboard focus. Layout shift is measured in Chromium only.

`smoke_accounts.py` and `smoke_refinement.py` now wait for a FAQ answer to unfold before looking at it.

## Found while testing and fixed

- In a freshly started Chromium, the first version (an intersection observer) left sections hidden after a quick scroll. Replaced by a position check on scroll, with a test for jumping to the end.
- Firefox logged a console error when it skipped a page fade; the rejection is now handled.

## Not covered and limits

- Real phones, real Safari, a screen reader and Lighthouse were not used. Smoothness was judged by automated checks, not by eye on a device: please judge the feel yourself.
- Page fades need a recent Chromium or Safari; the FAQ height transition needs a recent Chromium.
- The full `pytest` suite was not run; no Python behaviour changed.

## International phone input (added after approval)

**Where:** the two guest phone fields, Edit Profile (optional) and Checkout (required). Sign-up has no phone field. Each field keeps its required or optional status. The admin is unchanged.

**How it works:** a flag button opens a searchable list of countries, Jordan first and selected, with the dial code shown in the field. Names are in English or Arabic; the number itself stays left to right. The browser sends the number and the chosen country; the server checks it against that country's numbering rules and stores it in E.164 form (`+962790000000`). A number typed with `+` names its own country. Without JavaScript the plain field accepts Jordanian numbers as dialled and others with `+`.

**Libraries (pinned):** `intl-tel-input` 29.5.13 (MIT) for the list, self-hosted and loaded only on the two pages with a phone field (about 51 KB script, 17 KB styles, 39 KB flags, before compression); `phonenumbers` 9.0.46 (Apache 2.0) on the server.

**Existing numbers:** nothing is converted in the database. On Edit Profile a saved number that would not pass the new rules is kept as it is while unchanged; a valid one becomes E.164 at the next save. At Checkout the number must be valid, so a guest with an invalid saved number is asked to correct it. Old bookings are untouched. The local database holds no saved account numbers.

**Component:** `apps/accounts/phone.py` (`PhoneField`, `PhoneInput`), `templates/components/phone_assets.html`, `static/js/phone.js`, styles at the end of `app.css`.

**Accessibility:** the button is at least 44 px, opens from the keyboard, is named starting with the dial code it shows, the search box takes focus, arrows and Enter choose, Escape closes. axe (WCAG 2.0 to 2.2 A and AA) is clean with the list open and with errors.

**Tests:** `smoke_phone.py` (new), 320, 390 and 1440 px, EN and AR, and without JavaScript: 151 / 0 in Chromium; 145 / 0 in Firefox and WebKit (before the Checkout audit was added). `smoke_refinement.py`, `smoke_booking.py`, `smoke_accounts.py`, `smoke_stays.py` in Chromium: 0 failures. Focused `pytest`, including the new `test_phone.py`: 229 passed. `npm audit` and `pip_audit` on the new packages: no known vulnerabilities.

**Limits:** validity follows the numbering rules in the installed library version, which needs updating from time to time; it cannot tell whether a number is in service. Not tried on real phones or with a screen reader.

