You are the senior full-stack architect, UI/UX reviewer, and QA lead for ALMA Hotel Amman. Use Claude Opus for a READ-ONLY planning review. Do not scaffold, install dependencies, edit files, or implement code yet.

Read CLAUDE.md and every specification under docs/ (PROJECT_SPEC, UI_UX_SPEC, USER_FLOWS, ARCHITECTURE, BUSINESS_RULES, SECURITY, TEST_PLAN, IMPLEMENTATION_PLAN, CONTENT). Inspect the visual references according to the image index; 01-home-master.png is the master visual reference. Written final requirements override incidental images: date form visible on Home; no date controls in Rooms browse; compact full-screen Select Your Stay; side-by-side payment cards; only Share Confirmation and View My Bookings; traditional auth links.

Review the scope and complete UX before implementation. Keep Django modular monolith + PostgreSQL, templates/Tailwind/HTMX/Alpine, EN default + full AR/RTL, JOD 3 decimals; no external API or real payment. Preserve Option B (no temporary holds, final atomic allocation), enforce concurrency and protection against overlapping bookings/maintenance, and design idempotent confirmation. Offers and pricing independent of payment; guest cannot cancel; staff free cancellation before arrival and simulated full refund. No check-in/out times.

Deliver:
1. UX and acceptance traceability review of all 12 guest pages and supporting screens; identify inconsistencies in mockups vs written plan.
2. Proposed final architecture, app boundaries, model schema relationships/constraints/indices (especially PostgreSQL exclusion constraint/extension and shared-lock concurrency), transaction sequence and idempotency/failed payment attempt strategy. Clarify payment/refund/admin state transitions and maintenance.
3. Proposed local setup, compatible pinned dependency versions, translation approach, image/content assets, PDF Arabic font/shaping plus Web Share fallback, SMTP and deployment options based on available environment. Do not invent credentials, current hosting access, or an external provider.
4. Security and QA risk analysis, prioritized test cases with PostgreSQL concurrency tests and EN/AR mobile+desktop coverage.
5. Concrete two-day staged implementation plan, prioritized dependency order, definition-of-done gates, and what is realistically deferred if time is insufficient.
6. Open decisions needing owner review: original exactly-10 rule vs later 12 core pages, public contact consent, simulator tests, policy review, SMTP/deployment, offer validity/tie-break and date/no-show handling. Do not silently change scope or claim evaluator approval.

Report gaps and ask targeted questions. End with a concise approval checklist and WAIT for explicit owner approval. No code yet.
