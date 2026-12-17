# Slice 2d: Styling

**Status: draft plan. No code and no tests until you approve it and say "start coding".** Needs slice 2b. Built before 2c, so the profile screens are styled from the start.

## Why

The screens from 2a and 2b are plain HTML with no styling. The stop screens carry safety text, so they must be easy to see and read, on a phone first.

## Choice to make (my recommendation first)

| Option | For | Against |
|---|---|---|
| **A. One plain CSS file** (recommended) | No new packages, no build change, nothing to learn, easy to read in a diff | Class names are written by hand |
| B. Tailwind CSS | Fast to style many screens; popular | New packages and build step; long class lists in every screen; all 6 screens and their tests touched |
| C. A component library (MUI and similar) | Ready-made look | Large dependency, hard to control the stop screens' wording and structure |

The plan below is for option A. If you pick B, the file list grows and the size doubles.

## Behaviour

1. One stylesheet `frontend/src/styles.css`, imported once. Mobile first (375 px wide works), a centred column on wide screens (about 40 rem).
2. Plain system fonts, readable size (at least 16 px for body text, so phones do not zoom on inputs), enough spacing between the 12 warning-sign questions.
3. Form controls: visible focus ring on every control and button, radio and checkbox labels with a large tap area, disabled button looks disabled, error text (`role="alert"`) clearly visible.
4. **Stop screens** (emergency, see a doctor, "we cannot check safety"): a strong box that stands out from normal screens, large heading and large instruction text. Meaning is never given by colour alone: the heading text and the instruction already say it. Emergency and fail-closed boxes use the same style so they are recognised.
5. Caution screen and "coming soon": the normal style, with the "left out" list easy to scan.
6. Colours checked for contrast (text against background at least 4.5 to 1). Dark mode is not in this slice.
7. No text, wording, button name or heading changes. The tests find screens by their text, so those must stay exactly as they are. No phone number is added anywhere.

## Files it may touch

```
frontend/src/styles.css            (new)
frontend/src/main.tsx              (import the stylesheet)
frontend/src/screens/*.tsx         (class names only; no wording changes)
frontend/src/components/yes-no-question.tsx  (class names only)
frontend/src/app.tsx               (class names only)
frontend/src/screens/stop-style.test.tsx   (new; test 4)
e2e/tests/layout.spec.ts           (new; tests 1 to 3, plus font size, contrast and focus-ring checks)
docs/architecture/21-safety-base/5-results/slice-2d.md
```

No backend file is touched. No new package is added.

## Tests first (errors first)

| # | Test | Kind |
|---|---|---|
| 1 | At 375 px wide, the emergency screen shows its heading and the hospital instruction without scrolling sideways | e2e |
| 2 | At 375 px wide, the fail-closed text and the "Try again" button are visible when the API is down | e2e |
| 3 | At 375 px wide, the safety form has no sideways scroll, and every warning-sign question can be answered | e2e |
| 4 | The stop screens have the stop-box class and the normal screens do not (so a later edit cannot drop it unnoticed) | component |
| 5 | All 56 existing screen tests and 9 browser tests still pass unchanged | regression |

Looks are checked by eye in the browser pane (screenshots at phone width and desktop width are saved in the results file). A person has to judge the design; the tests only protect the layout rules above.

## Done checklist

- [x] Tests 1 to 4 red first, then green; output in `5-results/slice-2d.md`. (Tests 1 to 3 already fit a phone unstyled; the style checks added were what went red.)
- [x] `make test` and `make e2e` pass; lint and types clean.
- [x] No wording or heading changed (the old tests pass without edits).
- [ ] Screenshots of the stop screens, the form and the caution screen at phone and desktop width. **Partly:** looked at the form and the emergency screen in the browser pane; no files saved; caution screen not viewed.
- [x] Contrast of the colours used is listed in the result file.
- [x] Docs updated; report written.

## Not in this slice

Dark mode, logo and brand, animations, translations, a design system, any new screen or text.

## Open items

- Your choice of option A, B or C.
- Whether you want a person (supervisor or designer) to judge the look before slice 2c.
- The usual list: medical reviewer and sign-off, deadline plan (31.5 working days against about 19), review of slices 1, 2a and 2b by a person, Skinnora category map and Korean brand list (slice 4a), Claude Console spend limit and API key before 4d, slice 1 finding 9.
