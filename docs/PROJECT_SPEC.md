# Project specification — ALMA Hotel Amman

## Purpose & scope
A direct guest-facing hotel room booking web application for one demo boutique hotel in Amman, Jordan, with a genuine database-backed booking workflow and secure internal hotel administration. Two days is a target, not a guarantee. Use an adaptive mobile-first responsive web app (not native, not a generic marketplace, not a hotel marketing site with fake CTAs).

| Area | Decision |
|---|---|
| Architecture | Django modular monolith |
| Stack | Python/Django templates, Tailwind compiled locally, HTMX, Alpine.js, PostgreSQL |
| Design | ALMA Warm Luxury Minimalism; first Home reference approved |
| Languages | English default; Arabic complete RTL; translated static and dynamic content |
| Currency | JOD; three decimal monetary precision |
| Auth | Guest mode first, email/password required before Checkout |
| Booking | One room, dates only, atomic final allocation, confirmation automatic |
| Payment | Pay at Hotel + simulated online (no real charges) |
| Offers | Three functional independent offers; no payment-dependent conditions |
| Admin | Branded internal Django Admin, desktop and mobile |
| Security | Server-side validation, ownership and staff permission checks |
| Main guest pages | 12 under owner's revised scope, listed in UI_UX_SPEC.md |

## Deliverables
- Complete organized runnable source repository and migrations, reproducible seed command, local static assets and translations, setup instructions and env example.
- 12 complete core pages plus supporting screens; admin accessible to explicitly authorized staff only.
- Booking workflow: search or browse or offer → room → select stay → authentication → checkout → payment → confirm → My Bookings.
- All links/buttons/forms work; useful states and error handling; no placeholder actions.
- Actual PROMPT.md with genuine tool/model prompts across planning, implementation, debugging and testing.
- Test evidence (commands and outcomes), documented known limitations, live demo (deployed URL if feasible, otherwise clearly label local demo pending external hosting), and explanation of architecture and code.

## Acceptance risks — open, do not disguise
Original brief requires exactly 10 distinct functional pages, Claude Code throughout development, Claude Opus for planning, Sonnet for implementation/debugging/testing, reviewed UX plan before implementation, actual prompts, source code, demo and final acceptance. Owner later approved 12 core guest pages (never fewer than 10), plus supporting screens and Django Admin. **Evaluator agreement pending**; do not claim mandatory compliance until confirmed. If strict 10 required, propose merging Profile/Help into existing surfaces or another agreed adjustment, but do not implement an unapproved scope change. GPT planning complements Opus, not a substitute.

## In scope
Availability/room inventory, 3 room types, 3 offers, real booking records, historical snapshots, profile/password reset, gallery, share/printable PDF fallback, bilingual UI and content, hotel help/FAQ/policy, admin inventory/booking/payment management, accessible error states. Seed is demo hotel data, not real property inventory.

## Not in scope
Multiple hotels/rooms per reservation, external REST/API, real charges/cards, prepaid-only discounts or non-refundable rates, temporary holds, real-time sockets, guest cancellation/editing, independent spa/dining bookings, hours for arrival/departure, early/late check-in, contact form, support tickets, chat/WhatsApp API, social login, guest reviews/favorites, loyalty, avatar upload, native apps, offline booking, advanced analytics, tax/fee rules, automated booking email confirmations (only password reset SMTP). PWA installability optional after mandatory features pass; no service-worker caching private bookings.

## Completion
Follow TEST_PLAN.md. A feature is done only after implementation, relevant passing tests, matching UX, EN/AR responsive checks, accessibility/validation and no dead controls. Performance targets are targets, not measured outcomes. Keep scope fixed unless owner agrees.
