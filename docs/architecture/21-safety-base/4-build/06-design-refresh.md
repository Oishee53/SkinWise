# Design refresh (green)

**Status: steps 1 and 2 built and tested on 2026-12-23. Not yet reviewed by a person.**

The owner found the first look too basic. The owner chose green and approved this plan on 2026-12-23. It replaces the look of [slice 2d](05-slice-2d-styling.md); that slice's rules still hold (375 px works, body text at least 16 px, visible focus, contrast at least 4.5:1, meaning never by colour alone).

## Steps

| Step | Contents | State |
|---|---|---|
| 1 | Green theme, top bar with account menu, bottom bar on phones, login/sign-up/age cards, safety check cards with progress, technical footer text removed | Built |
| 2 | My routine and results cards, own page for the profile, reaction, check-in and history screens | Built |

## What did not change

Safety rules, safety wording, the backend and the database. The stop screens got a warning icon and spacing only.

## Choices

| Choice | Why |
|---|---|
| Own CSS, plus one icon package (`lucide-react`, exact version) | A UI framework would mean rewriting every screen |
| Red only for warnings and for the delete button | Green is the brand; red must keep its meaning |
| "Having a reaction?" stays in the top bar on every screen, also while scrolling | D-14 |
| The page goes to the top when a screen or safety result changes | With long forms, a stop screen could otherwise open out of view |
| "n of 12 answered" counts warning signs only; 13 when the reaction question is asked | Health answers have their own section and can be skipped |
| Pages move from the bottom bar to the top bar at 864 px | Below that the top bar has no room for them |

| The profile opens from the account menu, not from a fourth page tab | The approved plan has three pages |
| After a pass, a user without a profile is asked to fill it in; a refused search has a button to it and leads back to the same search | Searches need a profile, and it is no longer on the safety page. Never shown on a stop screen |
| The patch-test bar is full at day 7 | 7 days is the shortest patch test (R-PATCH-01); the text still says "7 to 10" |
| Ingredients and "Stop using?" open right below their own product | They used to open at the bottom of the page, out of view |
| Warning signs in a reaction are one per row, outlined in red | A wall of filled red buttons was hard to read |

New wording (not medical, please check): "Before we can suggest products, we need your skin profile.", "Open my skin profile", "My skin profile", "Go to my routine".

## Results, step 1 (2026-12-23)

- Seen failing first: 11 screen tests, 6 browser tests, and later the test for five screen widths.
- After: 382 backend tests, 98 screen tests, 25 browser tests passed, with lint and type checks.
- Found while looking at the screens and fixed: page names broke into two lines at 1024 px; the page could scroll sideways on very small phones; two stacked buttons touched each other.

## Results, step 2 (2026-12-23)

- Seen failing first: 7 screen tests and 4 browser tests. Two more screen tests are guards that also passed before (a stop screen never points to the profile; a user with a profile is not asked for it).
- After: 382 backend tests, 107 screen tests, 27 browser tests passed, with lint and type checks.
- Fixed, older than this redesign: the emergency screen could show "Patch test: day 1" above "We stopped (the same product)". The reaction page no longer shows that banner.
- A mistake on the way: the first version of that banner test passed without the fix, because the page crashed in the test. It was repaired and then seen failing.

## Not checked (both steps)

- The check-in screen was tested but not looked at. A real phone, Safari and Firefox (browser tests use Chromium only), a screen reader, dark mode (not built).
