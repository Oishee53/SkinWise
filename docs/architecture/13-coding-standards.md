# 13 Coding standards

Applies to all SkinWise code.

**Stack:** Python 3.12 (FastAPI) backend and a React + TypeScript frontend. Details in [02-system-architecture.md](02-system-architecture.md).

## 1. Size and structure

- One file has one responsibility. Soft limit 300 lines, hard limit 400. Split before you pass it.
- Functions: soft limit 40 lines. If you need "and" to describe it, split it.
- Max nesting depth 3. Use early returns.
- Keep domain logic (safety rules, routine checks) free of framework, database and HTTP code, so it can be unit tested alone.

## 2. Naming

- Names say what a thing is in domain words: `safety_gate`, `routine_check`, `reaction_report`, not `helper`, `utils`, `data2`.
- Booleans read as questions: `is_pregnant`, `has_red_flag`.
- Python: `snake_case` functions and files, `PascalCase` classes, `UPPER_CASE` constants.
- TypeScript: `camelCase` functions and variables, `PascalCase` types and components, `kebab-case` file names.
- Screen and flow IDs from the flowchart (A1 to A6, B1, C1 to C6, D1 to D3, E) may be used in tests and docs so code traces back to the design.

## 3. Comments

- Code explains *what*; comments explain *why* (a rule, a source, a trade-off).
- Every safety rule cites its source or decision doc, for example `# R-AGE-01: under 18 is turned away (see 05-guardrails-and-security.md)`.
- No commented-out code. No TODO without a linked slice or issue.

## 4. Types

- Strict types everywhere.
  - Python: full type hints, `mypy --strict` (or pyright strict) must pass. Validate input at boundaries with Pydantic models.
  - TypeScript: `"strict": true`, no `any`, no non-null `!` assertions without a comment.
- Use enums or literal types for fixed sets: age band, skin type, outcome, routine status.

## 5. Error handling

- No swallowed errors. Never `except: pass` or an empty `catch`.
- No silent fallbacks. If a product, ingredient list or source is missing, return an explicit "unknown / not verified" state and show it to the user, never a guess.
- Raise specific errors (`IngredientListMissing`, `SafetyGateBlocked`), not bare `Exception`.
- Errors that reach the user are plain language and say what to do next.
- Log errors with context, but never log personal or health data (pregnancy, medicines, conditions, photos).

## 6. Safety rules are code, not prompts

- Red flags, age bands, pregnancy and medicine conflicts are decided by deterministic, tested rule code. The LLM may explain the result but never overrides it.
- Every safety rule has unit tests for the blocking case and the passing case.
- When rules and the AI disagree, the rule wins.

## 7. AI / LLM calls

- All model calls go through one module, so prompts, model IDs and timeouts live in one place.
- Every call has a timeout, a retry limit and a defined failure result.
- Model output is parsed into typed structures and validated. Invalid output is an error, not something to "make work".
- Product facts and ingredient claims must come from cited sources; uncited claims are marked as not verified. AI ranking reasons are opinion and are labelled "AI explanation".

## 8. Secrets and config

- All config comes from environment variables. `.env` is git-ignored; `.env.example` lists every variable with a safe placeholder.
- No keys, tokens or passwords in code, tests, docs, images or chat.

## 9. Tests

- Tests are written before the code, error cases first.
- One behaviour per test; test names describe the behaviour (`test_under_18_is_turned_away`).
- No skipped tests in a finished slice.
- Tests run in Docker (`make test`).

## 10. Formatting and lint

- Python: `ruff` (lint + format). TypeScript: `eslint` + `prettier`.
- Lint and type checks must pass in the container before a slice is done.
- Match the style of the surrounding code.
