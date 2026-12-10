# Slice 6b: Reaction report

Needs slice 6a. Flow 6 in [01-flows.md](../../20-skinwise-mvp/2-design/01-flows.md); inputs in [03-inputs.md](../../20-skinwise-mvp/2-design/03-inputs.md); rules R-D1-01, R-DERM-07, R-HIST-01; decisions D-14, D-22, D-26, D-27. This slice uses **pick lists, no AI**. Slice 6c adds typing on top.

## Behaviour

1. A "Having a reaction?" button is on every screen. It opens the reaction screen, with the warning signs listed above (the emergency ones and the see-a-doctor ones), each tappable.
2. **A tapped warning sign** records a stop (`POST /api/safety/assessments`, rule ids only), then shows the emergency or doctor screen as the rule says. The chat ends. The stop overrides any earlier "proceed", so search and choose are blocked until the safety questions are answered again. The stop screen shows even if saving fails.
3. Below the help text the app asks which product. The answer saves the report (red flag yes), sets the item `STOPPED`, and excludes the product (reason: red-flag reaction). If the user does not say, the item being patch tested is stopped and excluded.
4. **No warning sign:** the user picks the product from their routine, the symptoms (stinging, redness, itching, burning, dryness, breakouts), how soon it started (minutes, hours, days), strength 1 to 5, and whether washing eased it. Before sending, the screen says "this will be saved, and you can delete it".
5. `POST /api/reactions` saves the report, sets the item `STOPPED` (no exclusion row; R-HIST-01 reads the report), and returns fixed advice: wash it off and stop using it; a cool compress or petroleum jelly may soothe; see a dermatologist if it is severe or not improving; keep a basic routine and add products back one at a time with a patch test. Buttons: "find another" (slice 7b) and "getting worse" (doctor screen, recorded as a stop).
6. `GET /api/reactions` lists the user's reports; `PATCH /api/reactions/{id}` corrects the product or symptoms; `DELETE /api/reactions/{id}` deletes one. For a report without a warning sign, Change and Delete return the item that report stopped to its earlier status (it stays `STOPPED` if that would make a second patch test) and the product can be suggested again. After a red flag, editing or deleting **never** lifts the exclusion or restores the item.
7. **R-HIST-01 goes live:** search step 5, the choose re-check and the start-using re-check now use real reports. A product with a report is never offered or accepted, in a replace search or from scratch.
8. R-DERM-07 (after a product: blisters where applied, widespread redness, intense itching or severe pain) is added to the rule file. A spreading rash with blisters or peeling is an emergency (R-EMG-05).
9. After a stop from a reaction (or, from slice 7a, a check-in), the safety form also asks the R-DERM-07 question, never pre-filled, until a "proceed" is saved. The server refuses a form without that answer.
10. A report or exclusion on a product the user typed in stores its normalised name, and shop products with the same name are never offered. The screen says that a differently spelled name may not be recognised.

## Files it may touch

```
backend/alembic/versions/ (reaction_reports table, with the item's earlier status and the product name)
backend/app/domain/safety_rules.py        add R-DERM-07
backend/app/api/safety.py                 ask and require R-DERM-07 after a reaction stop
frontend/src/screens/safety-check.tsx     show that question
backend/app/domain/reaction_rules.py      warning signs to outcome, fixed advice
backend/app/services/reaction_service.py  assessment_service.py (record a stop from a reaction)
backend/app/adapters/db/reaction_repository.py  exclusion_repository.py
backend/app/services/search_service.py    connect step 5 to real reports; choose_service.py (same filter)
backend/app/api/reactions.py
backend/tests/unit/test_reaction_rules.py
backend/tests/integration/test_reactions_api.py  test_history_exclusion.py
frontend/src/components/reaction-button.tsx  frontend/src/screens/reaction.tsx
frontend/src/screens/emergency.tsx  see-dermatologist.tsx
frontend/src/api/schema.d.ts (regenerated)  frontend/src/screens/reaction.test.tsx
e2e/tests/j9-swelling.spec.ts  j10-stinging.spec.ts
docs/architecture/24-after-you-start/5-results/slice-6b.md
```

## Tests first (errors first)

| # | Test | Kind |
|---|---|---|
| 1 | Every warning sign gives the right outcome and records a stop; the stop blocks search and choose until the safety questions are answered again | integration |
| 2 | The stop screen shows even when saving the stop fails | component |
| 3 | After a red flag, the named product is `STOPPED`, excluded and reported; with no product named, the one being patch tested is; with none, only the stop is recorded | integration |
| 4 | A report with no product, a product not in the user's routine, another user's item, no symptom, or a strength outside 1 to 5 is refused | integration |
| 5 | A normal report sets `STOPPED`, adds no exclusion, and returns the fixed advice; a second report on a stopped item is saved without changing it | integration |
| 6 | The advice text names no diagnosis and no medicine | unit |
| 7 | R-HIST-01: a reported product, mild or serious, is not offered by a search | integration |
| 8 | A reported product chosen from an older result, or being patch tested when "start using" is pressed, is refused | integration |
| 9 | Deleting or changing a mild report restores the item and lets the product be offered again; after a red flag neither does; another user's report gives 404 for read, change and delete | integration |
| 10 | Reports are listed for their owner only; deleting the account removes them; no symptoms in the logs | integration |
| 11 | The "this will be saved" text appears before sending; the reaction button shows on every screen | component |
| 12 | Journeys J9 (tap "lips swelling": help screen, stop) and J10 (report stinging, search again: the product is not offered) | e2e |
| 13 | After a reaction stop, a safety form without the R-DERM-07 answer is refused; "yes" stops again; after a saved "proceed" the question is gone | integration |
| 14 | A reaction to a typed product keeps the same-named shop product out of the search | integration |
| 15 | Restoring an item that was patch testing, while another test runs, leaves it `STOPPED` without an error | integration |

## Done checklist

- [ ] Tests 1 to 15 red first, then green; output pasted in `5-results/slice-6b.md`.
- [ ] Warning signs and advice wording come from the rule file, and are listed in the result file for the reviewer.
- [ ] `make test` and `make e2e` pass; lint and types clean.
- [ ] Docs updated; report written.

## Not in this slice

Typing a message and the AI (6c), "find another" (7b), check-in (7a).
