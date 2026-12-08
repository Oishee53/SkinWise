# Decisions

Status: D-01 to D-12 accepted (D-03 to D-10 confirmed 2026-12-07). D-15 and D-17 to D-21 accepted 2026-12-08 with the scope change. D-13, D-14 and D-22 answered 2026-12-08. D-16 is replaced by D-18; D-07 is replaced by D-22. Medical rules still need a reviewer. Supervisor questions are in [04-open-questions.md](../1-discovery/04-open-questions.md).

| Id | Decision | Reason | Other option | Status |
|---|---|---|---|---|
| D-01 | React frontend + FastAPI backend | Owner's choice: richer interface, easier to add a mobile app | One Python app with HTMX (was recommended; less work) | Accepted |
| D-02 | Fixed pipeline, AI does narrow jobs | Testable and safe: filters run before the AI | Free tool-using agent | Accepted |
| D-03 | No cache server, queue or worker; searches run in the API, cache in PostgreSQL | About 10 test users; fewer parts | Redis and a worker | Accepted |
| D-04 | Model `claude-opus-5-5`, changeable by variable, refusal fallback on | Current default model; $4 in / $20 out per million tokens | Cheaper `claude-sonnet-5-5` or `claude-haiku-5-5`, at the owner's choice | Accepted |
| D-05 | Safety answers are never sent to the AI | Code already applies them; less health data leaves the app | Send the full profile | Accepted |
| D-06 | C5 ingredient text comes from a reviewed table, not the AI | Same answer every time, always sourced. **Differs from the flowchart's "AI explains".** | AI writes explanations | Accepted |
| D-07 | D1 is guided questions with one free-text box, not open chat | Red flags are checked reliably | Free chat with the AI | Replaced by D-22 |
| D-08 | Safety answers pre-fill, except current warning signs | Symptoms change; an old "no" must not carry over | Pre-fill everything | Accepted |
| D-09 | A skipped safety question gives the careful result | Unknown is not safe | Treat skip as "no" | Accepted |
| D-10 | Skinnora only, fetched on request with a cache and age limits | Owner holds permission; SkincareBD blocks automated access | Hand-entered catalogue | Accepted |
| D-11 | Email and password, server-side session cookie | Simple and enough for test users | Third-party login | Accepted |
| D-12 | All safety rules in one Python file with id, source, sign-off | Auditable and testable | Rules in the database | Accepted |
| D-13 | No real users in version 1: the owner tests with test accounts and a movable date | Patch test plus check-in takes 17 to 20 days | Keep the real-user goal | Accepted; supervisor to agree (question 23) |
| D-14 | Every reaction report is saved without a "save" button, and the screen says so. The product may be shown again, **with a warning that repeats what the user reported**. A product tied to a red-flag reaction is never shown again (careful default added to the owner's answer) | Owner's answer | Always hide the product; save only on a tick | Accepted; red-flag part to be confirmed |
| D-15 | Code filters first; one final code check on the routine; compose is retried once, then code picks. No 3-try loop. **Differs from the flowchart.** (Rewritten 2026-12-08) | Bounded time and cost, same safety | Swap and re-check up to 3 times | Accepted |
| D-16 | Build check-in before C5 and D2 | | | Replaced by D-18 |
| D-17 | Two buttons: "I have a routine" (replace or add one product) and "Start from scratch" (whole routine, started one product at a time) | Owner's design | One free-text request | Accepted |
| D-18 | Build order in [01-vision-and-goals.md](../../01-vision-and-goals.md). Later: free-text requests, AI guess at a reaction's cause. **Amends D-07:** the reaction chat gives fixed advice | Full routine is now essential; time is short | Keep the old order | Accepted |
| D-19 | Korean products only in version 1, from Skinnora (amends D-10); Japanese later | Owner's focus; no Japanese source yet | Add a second shop now | Accepted |
| D-20 | One AI shortlist call per category in parallel, then one compose call; no free-roaming agents | Faster; each output can be checked; later choices still see each other | One large call; independent agents | Accepted |
| D-21 | Ingredient meanings and risk notes from our own reviewed table; link out to EWG, CosDNA or INCIDecoder, never scrape them | Two blocked automated reading and one redirected elsewhere (2026-12-08) | Ask those sites for permission | Accepted |
| D-22 | Reactions are reported by **typing in a chat**, available any time. The AI only reads the message into product and symptoms; fixed rules and fixed text do the rest. Details below | Owner's choice | Guided questions with tap answers (was recommended; less work, nothing typed leaves the app) | Accepted; safety limits below added with it |

### D-22 limits

- The user types straight away, with no question first (owner's choice, 2026-12-08). **Differs from the flowchart**, where the rules ask first. The warning signs stay listed above the box and can be tapped (R-D1-01). The medical reviewer should agree to this.
- Known limit: if the user ignores the list and both checks miss a warning sign, no stop screen appears.
- The screen says before sending that the message is saved, can be deleted, and is read by an AI service.
- A code keyword check and the AI both look for warning signs. Either one makes the app ask the explicit yes/no safety question; neither can clear a flag.
- The AI writes nothing the user sees. It cannot change the profile, allergies or safety answers.
- If the AI fails, the user picks the product and symptoms from lists.
- It records reactions only. It is not a general skincare chatbot.
- English only. Check-in stays as tap answers.
- Suggested cut if time runs out: ship the pick lists without the typed chat.

Findings from the design review: [02-design-review.md](02-design-review.md).

## Open items

1. Supervisor: answers to the open questions, and a named reviewer for the medical rules.
2. Sources still needed: rules R-PROC-01, R-COND-01, R-COND-02; routine rules R-CLASH-01, R-CLASH-03, R-LOAD-01, R-BAL-01, R-SUN-01; an adult source for fever with rash; official DGDA cosmetics rules.
3. Owner: confirm that red-flag products are never shown again (stands unless the owner says otherwise).
4. Owner: Claude Console spend limit and API key before slice 4.
5. The 2026-12-08 scope change, including the typed chat (D-22), has not had a design review.
