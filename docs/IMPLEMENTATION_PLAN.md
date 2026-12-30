# Staged Claude Code implementation plan (target two days)

## Strategy
GPT has produced reviewed conceptual plan; Claude Opus now reviews architecture/UX/requirements before any code. Sonnet implements/debugs/tests in focused stages. Keep each stage committed/reviewable; do not approve changes blindly. All prompts in prompts/ are drafts, not used until manually sent. Maintain PROMPT.md.

## Timeboxed order (16 focused hours estimate, not guarantee)
| Day / stage | Model | Time | Deliverables and gate |
|---|---|---:|---|
| Day 1 / 00 review | Opus | 1h | Read-only critique; approve architecture, UX, data, constraints, attack/error cases, setup/SMTP/PDF; resolve scope conflict or flag. Don't code until reviewed. |
| Day 1 / 01 foundation | Sonnet | 1.5h | Repo/Django apps, PostgreSQL, custom user before migrations, env, Tailwind build, i18n, base layout, seed; migrations and smoke check pass. |
| Day 1 / 02 browse+UI | Sonnet | 3h | Home, Rooms, Details, Select Your Stay, Offers, accessible shell, images, search and quote services; inspect mobile/desktop EN/AR, availability/offer tests. |
| Day 1 / 03 account+help | Sonnet | 2h | Login/register/reset/profile, help/policies, session preservation; tests, no external auth/API; check real reset config. |
| Day 1 buffer | — | 0.5h | Run initial regression and checkpoint. |
| Day 2 / 04 booking/payment | Sonnet | 2.5h | Checkout/payment/confirmation, atomic allocate, idempotency, fail recovery, two payment cards, PDF share fallback; critical PostgreSQL tests. |
| Day 2 / 05 bookings/admin | Sonnet | 1.5h | My Bookings/details, admin branding/roles/actions/maintenance/cancel/refund; ownership and concurrency tested. |
| Day 2 / 06 full QA | Sonnet | 2h | E2E, EN/AR/mobile/desktop, security, accessibility, performance, fix/regression. |
| Day 2 / 07 release/demo | Sonnet | 1.5h | Verified README, migration/seed, tests/results, actual PROMPT.md, deployed/local demo evidence and source. |
| Day 2 buffer | — | 0.5h | Final issue fixes; if original requirement strict, allocate extra time for stage reviews. |
| Optional extra day | Sonnet | as needed | Repair blockers, real devices/share verification, SMTP/deployment, final review only — not new features. |

The schedule is aggressive considering 12 bilingual pages, authentication, PDF, concurrency and admin. If time tight prioritize working vertical flow/security then polish; do not silently cut approved requirements or report done prematurely. Deployment platform not selected, may require additional setup, HTTPS, DB extension/persistent media/SMTP. Choose in Opus review according to actual accessible accounts. No invented live URL.

## How to run each stage
1. Open extracted project root in Claude Code. Review docs and choose correct model. At Opus stage require plan/read-only; review and approve before sending Sonnet prompts.
2. Paste exact stage prompt. Record model and exact text in PROMPT.md before execution or immediately after, preserving details without secrets. If Claude asks a question, answer and log material prompts. For debugging use repeatable template, copy full actual text with errors (redacted).
3. Claude should inspect current git state, implement only current stage, run migrations/tests as needed, summarize files/results/residual issues and request approval if change impacts approved scope.
4. Test manually on desktop/mobile and Arabic when relevant. Fix defects in same stage; check actual commands. Commit after reviewed gate, not blind.
5. For next stage, use recorded revision/current repo as context, not starting over. Use docs as authoritative; update docs only with approved decisions and change log.
6. At release, demonstrate all three booking entry routes, both payment methods, admin, invalid/duplicate/overlap protections, auth and PDF. Record blocked/not-run tests honestly.
