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
| Search passes its 180-second deadline | Marked `FAILED` when next read; the browser stops polling | "Search took too long, try again" |
| Fetch or parse failures explain an empty result, or are more than half the pages tried | Run is `FAILED`, never `NO_MATCH` | "Product information is unavailable, try later" |
| AI time-out, error, refusal or invalid output on ranking, or the AI call limit is reached | Order by price, lowest first | Banner: "AI explanation is unavailable" |
| Same on `read_request` | Skip | The path buttons |
| Same on `explain_reaction` | Template text with the code-ordered suspects | Banner as above |
| Nothing passes the filters | Status `NO_MATCH` | "No safe match within your limits"; suggest changing budget or category only, never an allergy or safety limit |
| Double click or two tabs | The database allows one `RUNNING` search and one `PATCH_TESTING` item per user; a check-in is answered once; buttons disable while sending | "Already in progress" |
| Three routine-fit failures | Stop | Says so, offers to relax a limit or see a doctor |

Every fallback is visible to the user and logged. None is silent.

## Logging

One log line per request with a request id; per search the step, duration and counts; per AI call the job, model, duration, stop reason and token counts. **Never** log answers, symptoms, free text, emails or prompts.

## Limits and scale

Version 1 is a prototype on one machine for about 10 test users.

| Item | Limit |
|---|---|
| Searches running per user | 1 |
| Searches per user per hour | 10 |
| Product pages fetched per search | 30 |
| Outbound request rate to Skinnora | 1 per second, shared |
| Overall search deadline | 180 seconds |
| AI calls | 30 per user per hour; 200 per day for the app |

If it grows later: move searches to a worker with a queue, add a scheduled catalogue refresh, run several API instances. None of that is built now.
