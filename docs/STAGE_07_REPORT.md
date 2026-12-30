# Stage 07: closure of the local demo release

- **Date:** 2026-12-30. **Done by:** Claude Sonnet 5.6 in Claude Code. **Code revision closed:** `62263fb` (the commit adding this report changes documentation only).
- **Result:** closed at the owner's instruction as a **local demo**. Not deployed, not pushed, and **not fit for public release** (see below).
- **This stage ran no tests, installs or builds.** Every result quoted here comes from earlier stages.

## What is delivered

The bilingual (English and Arabic, RTL) guest site with discovery, accounts, booking with Pay at Hotel or simulated online payment, confirmation PDF, My Bookings, the staff admin, UI refinements 01 to 03 and the international phone input. Set-up and seed steps are in `README.md`; the prompt log is `PROMPT.md`.

## What the last tests cover

| Run | Code tested | Result |
|---|---|---|
| Full `pytest` | UI refinement 02, before the room address change | 392 passed |
| Focused `pytest` | `62263fb` content | 229 passed |
| Phone check | `62263fb` content | Chromium 151 / 0; Firefox and WebKit 145 / 0 |
| Motion check | before the phone input | Chromium 216 / 0; Firefox and WebKit 190 / 0 |
| Booking, accounts, My Bookings, refinement journeys | `62263fb` content, Chromium | 0 failures |
| Full page audit, Lighthouse, admin keyboard checks, `check --deploy` | stage 06 and UI refinement 01 | see `TEST_RESULTS.md`; not repeated since the guest interface changed |

**The full test suite and the full audit have not been run on the final code.**

## Known limitations

### Block a public release

1. With `DJANGO_DEBUG=False` uploaded room, offer and Experience photos return 404: media storage and hosting are not chosen.
2. Password-reset email cannot be sent in production: no SMTP service.
3. No deployment exists, so HTTPS behaviour and real-host performance are untested.

### Security and privacy

- Behind a reverse proxy the sign-in limit would be shared by all visitors until the proxy's client address is configured.
- Pillow CVE-2026-137940 had no fixed release when last checked (the app does not call the affected function).
- **The repository contains the owner's phone number and email address** in `PROMPT.md` and `docs/CONTENT.md`, including in Git history. Keep it private, or remove them and rewrite history, before sharing it.
- The footer shows the configured contact email on every desktop page; it looks like a personal address. It is editable in the admin.

### Not tested

Real phones, real Safari, native share sheets, a screen reader, real email, field performance, and loading speed since the new hero photo and motion.

### Behaviour to know

- Phone numbers: an old invalid number stays on a profile until changed, but Checkout requires a valid one. Admin phone fields are plain text. Validity follows the installed numbering rules, not whether a number is in service.
- A database seeded before UI refinement 02 keeps the old Experience rows; running `seed_demo` there adds new ones beside them. Unfeature the old rows in the admin first.
- Experience photos are slightly cropped around 768 px.
- Uploaded photos are served as uploaded, without resized copies.
- Page cross-fades and the FAQ height transition appear only in browsers that support them.
- The smaller items in the "Open issues" table of `TEST_RESULTS.md` still apply.

### To confirm with the owner or evaluator

- The requirement says exactly 10 pages; 12 core pages were built.
- Rights to the photographs rest on the owner's statement that they supplied and approved them.
- The demo terms, privacy text and new Arabic wording are not legally reviewed.
