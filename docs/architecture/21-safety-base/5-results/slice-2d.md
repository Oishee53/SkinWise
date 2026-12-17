# Slice 2d results: styling

Date: 2026-12-17. Built and run in Docker (Docker Desktop, run from `C:\Users\Masum\Desktop\SkinWise`). Option A (one plain CSS file). **Not reviewed by anyone. A person has not judged the look.** Plan: [05-slice-2d-styling.md](../4-build/05-slice-2d-styling.md).

## What changed

- New `frontend/src/styles.css`, imported in `main.tsx`. Mobile first, centred column about 40 rem wide, system fonts, 16 px body text, large tap areas (at least 2.75 rem), visible 3 px focus ring on buttons, inputs and summaries, clear disabled buttons, errors with a red bar.
- The stop screens (emergency, see a doctor, "we cannot check safety", under 18) share one class, `stop-box`: thick red border, light red background, 20 px bold text. Meaning is also in the words, not only the colour.
- Class names only in the TSX: `emergency.tsx`, `see-dermatologist.tsx`, `turned-away.tsx` and the unavailable branch of `safety-flow.tsx`. No wording, heading or button name changed. No phone number added.
- No new package, no backend file touched.

## Tests failing first

| Tests | Output |
|---|---|
| Screens (new file) | `Tests 2 failed \| 1 passed (3)`: both stop-box tests failed; the "normal screens have no stop box" test passed already (it could not fail before) |
| Browser | `4 failed, 9 passed`: all four new layout tests failed. Reasons: no `.stop-box` (2 tests), button font size `13.3333` against at least 16, no focus outline |

So the "no sideways scroll" and "visible in the viewport" checks were not what failed first; unstyled HTML already fit a phone. The checks that went red are the style ones (stop box, font size, focus ring).

## Passing now

```
make test   All checks passed! / mypy: no issues in 43 source files
            223 passed in 18.79s
            prettier ok, Test Files 9 passed (9), Tests 59 passed (59)
            generated-types check ok                                   exit 0
make e2e    13 passed (15.4s)                                          exit 0
```

Counts: screens 56 to 59, browser 9 to 13. The old tests passed without edits.

Things that went wrong on the way:

- Docker Desktop was stopped, so the first red run did nothing. After starting it, the red run above is the real one.
- Prettier flagged `styles.css` and the new test file; formatted.
- The focus-ring test failed once after the styling: a script `focus()` does not trigger `:focus-visible`. The test now sends a keyboard key first. That is a test fix, not a styling change.

## Checks built into the browser test (at 375 px wide)

- Emergency screen: heading and hospital instruction inside the screen without scrolling, no sideways scroll, instruction at least 20 px, box border at least 3 px, box background not transparent, text contrast at least 4.5 to 1.
- Fail-closed screen with the API aborted: the text and "Try again" are in view, one stop box, no sideways scroll.
- Safety form: no sideways scroll, all 12 warning signs answerable, button text at least 16 px, contrast at least 4.5 to 1 for the title, the questions and the submit button.
- Focus ring on the main button: outline at least 2 px.

Colours chosen (contrast computed by hand, and the test checks the real rendered values): ink `#1a1a1a` on white about 17:1; white on blue `#0b5cad` about 6.6:1; ink on the stop box `#fff1f1` about 16:1.

## Looked at by eye

I looked at the safety form at 375 px and desktop, and the emergency screen at both widths, in the browser pane on the dev stack. They read clearly; no overlap or sideways scroll. **I did not save the screenshots as files and did not look at every screen** (register, login, caution, dermatologist, routine choice were not viewed). Please look at them yourself at http://127.0.0.1:5173.

## Not done / trade-offs

- No dark mode, logo or brand colours, animations. These were out of scope.
- Contrast was tested for the stop box, title, legends and the main button only, not for every element (for example the disabled button, the footer text, the outline buttons).
- Only Chromium was tested.
- The test account I used for the visual check was deleted from the dev database.

## Open items

- A person to judge the look (supervisor or designer).
- The medical reviewer: sign-off for the rules and the draft wording.
- A person's review of slices 1, 2a, 2b and 2d.
- The deadline plan (31.5 working days against about 19), and the supervisor's answers.
