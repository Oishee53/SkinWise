# Decisions

Status: D-01 to D-12 are accepted by the owner (D-03 to D-10 confirmed 2026-12-07); D-13 to D-16 come from the design review and wait for the owner. Medical rules still need a reviewer. Supervisor questions are in [04-open-questions.md](../1-discovery/04-open-questions.md).

| Id | Decision | Reason | Other option | Status |
|---|---|---|---|---|
| D-01 | React frontend + FastAPI backend | Owner's choice: richer interface, easier to add a mobile app | One Python app with HTMX (was recommended; less work) | Accepted |
| D-02 | Fixed pipeline, AI does narrow jobs | Testable and safe: filters run before the AI | Free tool-using agent | Accepted |
| D-03 | No cache server, queue or worker; searches run in the API, cache in PostgreSQL | About 10 test users; fewer parts | Redis and a worker | Accepted |
| D-04 | Model `claude-opus-5-5`, changeable by variable, refusal fallback on | Current default model; $4 in / $20 out per million tokens | Cheaper `claude-sonnet-5-5` or `claude-haiku-5-5`, at the owner's choice | Accepted |
| D-05 | Safety answers are never sent to the AI | Code already applies them; less health data leaves the app | Send the full profile | Accepted |
| D-06 | C5 ingredient text comes from a reviewed table, not the AI | Same answer every time, always sourced. **Differs from the flowchart's "AI explains".** | AI writes explanations | Accepted |
| D-07 | D1 is guided questions with one free-text box, not open chat | Red flags are checked reliably | Free chat with the AI | Accepted |
| D-08 | Safety answers pre-fill, except current warning signs | Symptoms change; an old "no" must not carry over | Pre-fill everything | Accepted |
| D-09 | A skipped safety question gives the careful result | Unknown is not safe | Treat skip as "no" | Accepted |
| D-10 | Skinnora only, fetched on request with a cache and age limits | Owner holds permission; SkincareBD blocks automated access | Hand-entered catalogue | Accepted |
| D-11 | Email and password, server-side session cookie | Simple and enough for test users | Third-party login | Accepted |
| D-12 | All safety rules in one Python file with id, source, sign-off | Auditable and testable | Rules in the database | Accepted |
| D-13 | Replace the real-user goal with scripted walkthroughs on test accounts and a movable date | Patch test plus check-in takes 17 to 20 days | Keep the goal and miss it | **Proposed**; also question 23 |
| D-14 | A reported reaction always excludes that product; no symptoms are kept without a tick; the screen says so | Otherwise it can be recommended again | Exclude only when the user taps | **Proposed** |
| D-15 | Run routine checks with the filters, before the AI; no 3-try loop. **Differs from the flowchart.** | Simpler, cheaper, same safety | Keep swap and re-check | **Proposed** |
| D-16 | Build check-in before C5 and D2 | Check-in closes the main loop | Keep the accepted order | **Proposed** |

Findings from the design review: [02-design-review.md](02-design-review.md).

## Open items

1. Supervisor: answers to the open questions, and a named reviewer for the medical rules.
2. Sources still needed: rules R-PROC-01, R-COND-01, R-COND-02, R-SUN-01; an adult source for fever with rash; official DGDA cosmetics rules.
3. Owner: answer D-13 to D-16.
4. Owner: Claude Console spend limit and API key before slice 3.
