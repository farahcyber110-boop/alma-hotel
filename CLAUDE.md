# ALMA — Claude Code standing instructions

Act as senior full-stack, UI/UX and QA engineer. Read docs/PROJECT_SPEC.md, UI_UX_SPEC.md, USER_FLOWS.md, ARCHITECTURE.md, BUSINESS_RULES.md, SECURITY.md, TEST_PLAN.md, IMPLEMENTATION_PLAN.md and CONTENT.md. Read the reference image index and inspect relevant images. Written final requirements override incidental UI content in generated mockups; 01-home-master.png is the master style reference.

## Non-negotiable decisions
- Single fictional/demo hotel: ALMA Hotel Amman. 12 core guest-facing pages under the owner's revised scope; confirm external evaluator's exact-10 rule separately. No unapproved pages or features.
- Django modular monolith, Python, templates, compiled Tailwind, HTMX for partial updates, Alpine.js for local interactions; PostgreSQL; Django session auth and responsive branded Django Admin. No separate REST/GraphQL, React, microservices, real payment gateway, Redis/Celery, external auth or mapping APIs.
- Mobile-first app-like UI, top nav desktop, bottom tabs mobile (Home, Rooms, Offers, My Stays, Account). Match brand, not marketing-site layout. English default, Arabic true RTL. JOD Decimal precision 3. Hero copy exactly as specified.
- Public browsing; require account at Book Now before Checkout, preserve context through auth/language change. Separate compact full-screen Select Your Stay interface (not a long inline form and not a bottom sheet). No repeated date controls in Rooms browse mode.
- One physical room per booking, date-only [check_in, check_out), no time fields or early/late check-in features.
- Allocate room only at final confirmation, no temporary hold, countdown, pending or expired booking. Atomic transaction, lock inventory and recheck, protect against overlapping bookings and duplicate confirmations.
- Offers independent of payment method; one eligible offer only, automatically best by default, explicitly selected eligible override, no stacking. Requote/revalidate; never silently change confirmed price. Pay at Hotel and Online Simulation share exact prices.
- Simulate online payment (no actual card details or logos; no bank contact). Pay at Hotel confirms with Unpaid status. Failed simulation never confirms/allocates.
- Guest cannot cancel. Authorized staff cancel before arrival for free, retain history and release inventory; simulated full refund for paid online booking. Never delete booking/payment history.
- Confirmation uses only View My Bookings + Share Confirmation primary/secondary actions; share PDF natively when supported, download fallback from same action; cancellation of share must not trigger download. Owner-only access.
- No favorites, guest reviews, separate amenities booking, contact form, chat, Loyalty, taxes/fees, guest self-cancellation or time-based booking.
- Hotel contact values from CONTENT.md, admin-editable. No invented address, hours, external accounts or fake links.

## Engineering discipline
Do not begin coding during Opus review. For implementation, work only on the requested stage. Identify assumptions/contradictions and request approval on changes that affect scope. Use models/forms/services rather than trusting client data. All sensitive mutations POST + CSRF and enforce access. No hardcoded secrets or demo credentials in source. Use local or licensed hotel photography, optimize it, never embed mockups as website screenshots. If missing production dependencies (SMTP, hosting, media storage), state blocker and do not claim live functionality.

At each stage: inspect current state; update task checklist; implement a focused vertical slice; run relevant tests; inspect UI in English and Arabic at real viewports; report exact commands/results, changed files, unresolved issues, next gate. Never claim tests passed without running them. Keep user able to explain code. Record only actual prompts/models/tools in PROMPT.md, with date, stage, exact text and evidence. Do not include secrets.
