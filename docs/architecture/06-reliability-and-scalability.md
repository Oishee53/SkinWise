# 06 Reliability and scalability

## Failures and what the user sees

| Failure | Behaviour | User sees |
|---|---|---|
| Safety check cannot run (API or database down) | Fail closed: no products | "We cannot check safety right now. If you have swelling of the face or lips, trouble breathing or an eye injury, call 999." (text is built into the frontend) |
| Skinnora unreachable, slow or refuses | Use cache within the age limits; 10-second time limit per page | Results with "as of" date, or "product information is unavailable, try later" |
| Skinnora page layout changed | Parser returns "no ingredients", product excluded; error logged with the link | Fewer results; never a guessed list |
| Search takes too long | Stop fetching at 90 seconds and rank what is ready | "We checked N products" |
| API restarts during a search | At startup every `RUNNING` search is marked `FAILED` | "Search stopped, try again" |
| Any unexpected error inside a search | Caught at the top of the task; run marked `FAILED`; logged | "Search failed, try again" |
| Search passes its 300-second deadline | Marked `FAILED` when next read; the browser stops polling | "Search took too long, try again" |
| Fetch or parse failures explain an empty result, or are more than half the pages tried | Run is `FAILED`, never `NO_MATCH` | "Product information is unavailable, try later" |
| AI time-out, error, refusal or invalid output on a `shortlist`, or the AI call limit is reached | That category is ordered by price, lowest first; the other categories carry on | Banner: "AI explanation is unavailable" |
| Same on `compose_routine`, or its routine fails the check twice | Code picks the cheapest compatible product per category | Banner: "Routine chosen without AI" |
| AI time-out, error, refusal, invalid output or call limit on a reaction message | The message is already saved; the user picks product and symptoms from lists | "We could not read your message. Please pick below" |
| No compatible product for one category | The routine is returned with that place empty | Which category, and why |
| Nothing passes the filters | Status `NO_MATCH` | "No safe match within your limits"; suggest changing budget or category only, never an allergy or safety limit |
| Double click or two tabs | The database allows one `RUNNING` search and one `PATCH_TESTING` item per user; a check-in is answered once; buttons disable while sending | "Already in progress" |
| A current product's ingredients are unknown | Check what can be checked; add no strong active (R-UNK-01) | "Routine check is incomplete" and which product |

Every fallback is visible to the user and logged. None is silent.

## Logging

One log line per request with a request id; per search the step, duration and counts; per AI call the job, model, duration, stop reason and token counts. **Never** log answers, symptoms, free text, emails or prompts.

## Limits and scale

Version 1 is a prototype on one machine, tested by the owner on a few test accounts (D-13).

| Item | Limit |
|---|---|
| Searches running per user | 1 |
| Searches per user per hour | 10 |
| Product pages fetched per category in one search | 30; all fetching stops at 90 seconds |
| Outbound request rate to Skinnora | 1 per second, shared |
| Overall search deadline | 300 seconds |
| AI calls in one search | 1 for replace; up to 6 from scratch |
| AI calls for one reaction message | 1 |
| AI calls | 30 per user per hour; 200 per day for the app |

If it grows later: move searches to a worker with a queue, add a scheduled catalogue refresh, run several API instances. None of that is built now.
