# Decisions

Status: D-01 to D-12 accepted (D-03 to D-10 confirmed 2026-12-07). D-15 and D-17 to D-21 accepted 2026-12-08 with the scope change. D-13, D-14 and D-22 answered 2026-12-08; D-23 (four features) D-24 (warn about current products) and D-25 (loop-first build order) 2026-12-09; D-26 (rule changes from the safety sources) and D-27 (fixes from design review 2) and D-28 (preloaded catalogue) 2026-12-10; D-29 (pregnancy rules) and D-30 (supervisor's "go") and D-31 (no emergency number) 2026-12-13. D-16 is replaced by D-18; D-07 is replaced by D-22. Medical rules still need a reviewer. Supervisor questions are in [04-open-questions.md](../1-discovery/04-open-questions.md).

| Id | Decision | Reason | Other option | Status |
|---|---|---|---|---|
| D-01 | React frontend + FastAPI backend | Owner's choice: richer interface, easier to add a mobile app | One Python app with HTMX (was recommended; less work) | Accepted |
| D-02 | Fixed pipeline, AI does narrow jobs | Testable and safe: filters run before the AI | Free tool-using agent | Accepted |
| D-03 | No cache server, queue or worker; searches run in the API, cache in PostgreSQL | About 10 test users; fewer parts | Redis and a worker | Accepted; since D-28 the search is a normal request |
| D-04 | Model `claude-opus-5-5`, changeable by variable, refusal fallback on | Current default model; $4 in / $20 out per million tokens | Cheaper `claude-sonnet-5-5` or `claude-haiku-5-5`, at the owner's choice | Accepted |
| D-05 | Safety answers are never sent to the AI | Code already applies them; less health data leaves the app | Send the full profile | Accepted |
| D-06 | C5 ingredient text comes from a reviewed table, not the AI | Same answer every time, always sourced. **Differs from the flowchart's "AI explains".** | AI writes explanations | Accepted |
| D-07 | D1 is guided questions with one free-text box, not open chat | Red flags are checked reliably | Free chat with the AI | Replaced by D-22 |
| D-08 | Safety answers pre-fill, except current warning signs | Symptoms change; an old "no" must not carry over | Pre-fill everything | Accepted |
| D-09 | A skipped safety question gives the careful result | Unknown is not safe | Treat skip as "no" | Accepted |
| D-10 | Skinnora only, fetched on request with a cache and age limits | Owner holds permission; SkincareBD blocks automated access | Hand-entered catalogue | Accepted; **fetching changed by D-28** |
| D-11 | Email and password, server-side session cookie | Simple and enough for test users | Third-party login | Accepted |
| D-12 | All safety rules in one Python file with id, source, sign-off | Auditable and testable | Rules in the database | Accepted |
| D-13 | No real users in version 1: the owner tests with test accounts and a movable date | Patch test plus check-in takes 17 to 20 days | Keep the real-user goal | Accepted; supervisor to agree (question 23) |
| D-14 | Every reaction report is saved without a "save" button, and the screen says so. The product may be shown again, **with a warning that repeats what the user reported**. A product tied to a red-flag reaction is never shown again (careful default added to the owner's answer) | Owner's answer | Always hide the product; save only on a tick | Accepted; amended by D-26 |
| D-15 | Code filters first; one final code check on the routine; compose is retried once, then code picks. No 3-try loop. **Differs from the flowchart.** (Rewritten 2026-12-08) | Bounded time and cost, same safety | Swap and re-check up to 3 times | Accepted |
| D-16 | Build check-in before C5 and D2 | | | Replaced by D-18 |
| D-17 | Two buttons: "I have a routine" (replace or add one product) and "Start from scratch" (whole routine, started one product at a time) | Owner's design | One free-text request | Accepted |
| D-18 | Build order in [01-vision-and-goals.md](../../01-vision-and-goals.md). Later: free-text requests, AI guess at a reaction's cause. **Amends D-07:** the reaction chat gives fixed advice. **The order was amended by D-25** | Full routine is now essential; time is short | Keep the old order | Accepted |
| D-19 | Korean products only in version 1, from Skinnora (amends D-10); Japanese later | Owner's focus; no Japanese source yet | Add a second shop now | Accepted |
| D-20 | One AI shortlist call per category in parallel, then one compose call; no free-roaming agents | Faster; each output can be checked; later choices still see each other | One large call; independent agents | Accepted |
| D-21 | Ingredient meanings and risk notes from our own reviewed table; link out to EWG, CosDNA or INCIDecoder, never scrape them | Two blocked automated reading and one redirected elsewhere (2026-12-08) | Ask those sites for permission | Accepted |
| D-22 | Reactions are reported by **typing in a chat**, available any time. The AI only reads the message into product and symptoms; fixed rules and fixed text do the rest. Details below | Owner's choice | Guided questions with tap answers (was recommended; less work, nothing typed leaves the app) | Accepted; safety limits below added with it |
| D-23 | The project is split into four features, each with its own folder and planning: A [21-safety-base](../../21-safety-base/README.md), B [22-my-routine](../../22-my-routine/README.md), C [23-find-products](../../23-find-products/README.md), D [24-after-you-start](../../24-after-you-start/README.md). The shared design stays in `20-skinwise-mvp`. Ask the supervisor for **one** written "go" covering all four; keep each feature's planning short | The playbook plans once per feature; the owner chose this on 2026-12-09 | One feature for everything; seven features, one per build step | Accepted |
| D-24 | The routine check also warns when a product the user **already uses** contains something their safety answers or avoid list exclude (rule R-CUR-01). The warning says "ask your doctor or pharmacist"; it never says stop and never diagnoses | Owner chose yes on 2026-12-09; the design only covered products SkinWise suggests | No warning for products already in use | Accepted |
| D-25 | Build the whole loop first (slices in the order of the [roadmap](../../08-implementation-roadmap.md), section 2), with price order and no AI, then add ingredient explanations, the AI shortlist, the typed chat and the from-scratch routine. **Amends the build order in D-18** | The loop works at day 20.5 instead of day 30.5; the extras can be dropped without breaking it. Slice 3b was moved after the loop on 2026-12-09 (until then only R-CLASH-01 and R-UNK-01 apply) | Keep the D-18 order | Accepted 2026-12-09; amended by D-27 (routine rules in 3a) and D-28 (the loop is now at day 21) |
| D-26 | Five rule changes from [09-safety-sources.md](../../09-safety-sources.md): (1) new emergency signs R-EMG-05 to 07, wider R-EMG-01 and 02; (2) hydroquinone is never suggested (R-HQ-01); (3) a product with any reaction is never suggested again (**amends D-14**); (4) the 8-week stop is for acne only; (5) perioral dermatitis stops with no products (R-DERM-08), and golden crusted sores join R-DERM-01. Source links added to the rules | Public sources showed gaps; owner chose "apply all five" | Keep the rules as drafted | Accepted 2026-12-10; not clinically reviewed |
| D-27 | Apply the safety, stuck-state and stale-text fixes of [design review 2](03-design-review-2.md). The ones that change behaviour: a waiting safety question blocks the gate; "start using" re-checks safety; one new product at a time applies to every choice; **all routine rules move into slice 3a (amends D-25)** | Review findings; owner chose "apply fixes" | Fix later; leave the gaps | Accepted 2026-12-10; the loop moves from day 20.5 to 22.5 |
| D-28 | The catalogue is filled only by `make seed`; a search reads the database and answers in the same request, with no background task or polling. AI calls in a search are not retried. **Amends D-10 and D-03** | Saves about 1.5 days inside the loop | Fetch while the user waits | Accepted 2026-12-10. `make seed` must be run at least weekly |
| D-29 | Pregnancy rules widened from five articles the owner supplied: AHA acids excluded too (R-PREG-02); a pregnancy avoid list (R-PREG-03); products with azelaic acid, niacinamide, vitamin C or hyaluronic acid listed first (R-PREG-04). Parabens, phthalates and fragrance not added. Shop and blog pages may only make a rule stricter or change the order | Owner's request | Follow the articles exactly, allowing low-strength acids | Accepted 2026-12-13 (owner confirmed the AHA block); the reviewer still has to sign |
| D-30 | The supervisor gave the written "go" for all four features (D-23). Coding still waits for the owner's "start coding" | Playbook gate (Phase 3) | Start without it | Reported by the owner on 2026-12-13; the message itself is not stored here |
| D-31 | Emergency signs (R-EMG-01 to 07) show "Go to the nearest hospital emergency department now. Do not wait." No phone number | 999 was not confirmed from an official page; the owner does not want a call instruction | "Consult a dermatologist" (the owner's first idea; rejected because it could delay urgent care); show 999 | Accepted 2026-12-13; the reviewer still has to sign |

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

Findings from the design reviews: [02-design-review.md](02-design-review.md) (2026-12-07) and [03-design-review-2.md](03-design-review-2.md) (2026-12-10).

## Open items

1. Supervisor: answers to the open questions, and a named reviewer for the medical rules.
2. Weak sources: many rules are only partly supported or careful defaults (see [09](../../09-safety-sources.md), gaps). Official DGDA cosmetics rules and the NICE acne guideline could not be read.
3. Owner: Claude Console spend limit and API key before slice 4d.
4. Design review 2: the time and money findings (C) and cuts D2 to D6 are not decided. The plan is 31.5 days with 19 left.
