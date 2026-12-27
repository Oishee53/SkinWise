# 06 Reliability and scalability

## Failures and what the user sees

| Failure | Behaviour | User sees |
|---|---|---|
| Safety check cannot run (API or database down) | Fail closed: no products | "We cannot check safety right now. If you have swelling of the face or lips, trouble breathing or an eye injury, go to the nearest hospital emergency department now." (text is built into the frontend) |
| Skinnora unreachable, slow or refuses during `make seed` | Failed pages are skipped and stored data is kept; 10-second limit per page; the command ends with an error if more than half fail | Stored results with an "as of" date, until they are too old |
| Skinnora page layout changed | Parser returns "no ingredients", product excluded; error logged with the link | Fewer results; never a guessed list |
| No product of the category has a current price and a current readable list (not seeded, seeded too long ago, or the shop's layout changed) | Run is `FAILED`, never `NO_MATCH` | "Product information is unavailable, try later" |
| Any unexpected error inside a search | Nothing is saved; the error is logged | "Search failed, try again" |
| AI time-out, error, refusal or invalid output on a `shortlist`, or the AI call limit is reached | That category is ordered by price, lowest first; the other categories carry on | Banner: "AI explanation is unavailable" |
| Same on `compose_routine`, or its routine fails the check twice | Code picks the cheapest compatible product per category | Banner: "Routine chosen without AI" |
| AI time-out, error, refusal, invalid output or call limit on a reaction message | The message is already saved; the user picks product and symptoms from lists | "We could not read your message. Please pick below" |
| The agent gets no usable AI answer, or a limit is reached | It stops after 6 calls, 60 seconds or 2 failures | What it found so far, or "I cannot answer right now" and the normal search |
| No compatible product for one category | The routine is returned with that place empty | Which category, and why |
| Nothing passes the filters | Status `NO_MATCH` | "No safe match within your limits"; suggest changing budget or category only, never an allergy or safety limit |
| Double click or two tabs | The database allows one `PATCH_TESTING` item per user; a check-in is answered once; buttons disable while sending | "Already in progress" |
| A current product's ingredients are unknown | Check what can be checked; add no strong active (R-UNK-01) | "Routine check is incomplete" and which product |

Every fallback is visible to the user and logged. None is silent.

## Logging

One log line per request with a request id; per search the duration and counts; per AI call the job, model, duration, stop reason and token counts. **Never** log answers, symptoms, free text, emails or prompts.

## Limits and scale

Version 1 is a prototype on one machine, tested by the owner on a few test accounts (D-13).

| Item | Limit |
|---|---|
| Searches per user per hour | 10 |
| Product pages read per category in one `make seed` | 60, plus stored products |
| Outbound request rate to Skinnora | 1 per second |
| AI calls in one search | 1 for replace; up to 6 from scratch |
| AI calls for one reaction message | 1 |
| AI calls | 30 per user per hour; `AI_DAILY_CALL_LIMIT` per day for the app (90 with Groq, whose free plan allows about 100). Calls of deleted accounts still count |
| AI calls for one question to the agent | 6 |

If it grows later: add a scheduled catalogue refresh, move searches to a worker with a queue, run several API instances. None of that is built now.
