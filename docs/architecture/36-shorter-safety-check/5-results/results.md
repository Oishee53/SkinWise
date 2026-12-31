# Shorter safety check: results

Built on 2026-12-31 after the owner approved it in the chat. Decision D-45.

## Why

A returning user had to press "No" twelve times at every check (every 12 hours or new login). People who are bored press without reading, and then the check protects less.

## What works now

| Part | Before | Now |
|---|---|---|
| Warning signs | Twelve yes/no questions | One list to tick, with "None of these" at the end |
| Health answers of a returning user | Folded away, with "Is there anything new?" | The last answers in one line, with "No, nothing new" (sends the check) and "Yes, change them" |
| Clicks for a returning user without problems | 13 | 2 |
| A warning sign, first visit | All health questions came first | The sign alone is enough; the health questions go away |

A first visit still asks the six health questions. After 30 days they are all opened again.

## Safety

- The rules, the stop screens, the server and the database did not change. The page still sends twelve answers.
- Nothing is ticked in advance (D-08). An untouched list is not a "no": the check cannot be sent without a tick.
- "None of these" cannot be pressed while a sign is ticked, and ticking a sign takes it away.
- After a stop from a reaction, the product question (R-DERM-07) is one more line in the list.

## Tests (in Docker)

| Check | Result |
|---|---|
| Web lint, build, types | Passed |
| Web unit tests | 150 passed |
| Backend unit and integration tests | 1,109 and 381 passed (no backend file changed) |
| Browser journeys | 32 passed. Three failed in the first full run because the test helper looked for a button in the wrong place |

The tests of the old "x of 12 answered" counter were removed with the counter.

Tried in the real app at phone size with a throwaway account (deleted): first visit, returning visit, and swelling of the face, which opened the emergency screen.

## Known limits

- One list is easier to skim than twelve questions. This is the price of the shorter form.
- A sign that is not ticked is saved as "no".
