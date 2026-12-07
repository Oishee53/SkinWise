# 02 System architecture

Choices: a React frontend and a FastAPI backend (decision D-01), with a **fixed pipeline** where code runs the steps and the AI does only narrow jobs (D-02). Flows with diagrams: [01-flows.md](20-skinwise-mvp/2-design/01-flows.md). Containers: [02-containers.md](20-skinwise-mvp/2-design/02-containers.md).

## Parts

```mermaid
flowchart LR
  U[Browser] -->|pages| W[web: React]
  W -->|"/api JSON, session cookie"| A[api: FastAPI]
  A -->|read and write| DB[(PostgreSQL)]
  A -->|"fetch product pages (cached)"| S[Skinnora]
  A -->|"narrow AI jobs"| L[Claude API]
```

## Backend layers

Dependencies point inward: `api -> services -> domain`. `adapters` are plugged into services.

| Layer | Holds | May import |
|---|---|---|
| `domain/` | Safety rules, product filters, routine checks, ingredient matching, reaction suspect ordering. Pure functions. | Standard library only |
| `services/` | The pipeline and use cases (assess, search, patch test, reaction, check-in) | `domain`, adapter interfaces |
| `adapters/` | `llm.py` (Claude), `skinnora.py` (fetch and parse), database repositories | Outside libraries |
| `api/` | Routes, request and response models, auth | `services` |

## Repo layout

```
backend/
  app/{domain,services,adapters,api}/
  tests/{unit,integration}/
  Dockerfile
frontend/
  src/{screens,components,api}/
  Dockerfile
e2e/                 browser journeys (Playwright)
compose.yaml  Makefile  .env.example  .dockerignore
docs/
```

## Stack

| Part | Choice |
|---|---|
| Backend | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic |
| Database | PostgreSQL 16 |
| Frontend | React, TypeScript, Vite, React Router |
| AI | Anthropic Python SDK |
| Page parsing | BeautifulSoup |
| Passwords | argon2 |
| Tests | pytest, Vitest + React Testing Library, Playwright |
| Lint and types | ruff, mypy strict, eslint, tsc strict |

## API (first version)

| Method and path | Screen | Purpose |
|---|---|---|
| `POST /api/auth/register`, `/login`, `/logout` | | Account. Register takes the age band first; under 18 stores nothing. |
| `GET /api/me`, `DELETE /api/me` | | Current user; delete account and all data |
| `GET`, `PUT /api/profile` | A1 | Skin type, goals, allergies, budget |
| `GET /api/safety/answers/latest` | A1*, A2 | Pre-fill |
| `POST /api/safety/assessments` | A2, A3 | Answers in, outcome and reasons out |
| `POST /api/intent` | A1 | Free text to a path (find, replace, build, unclear) |
| `POST /api/searches`, `GET /api/searches/{id}` | B1, C1 | Start a search; poll steps and results |
| `GET /api/products/{id}/ingredients` | C5 | Ingredient explanations |
| `POST /api/routine-items`, `PATCH /api/routine-items/{id}` | C2* | Choose (by recommendation id), patch test, start, stop |
| `POST /api/exclusions` | C1, D2 | Never show this product to this user again |
| `POST /api/reactions` | D1, D2 | Findings; stores nothing |
| `POST /api/reaction-history` | D2 | Save a report, only when the user ticks save |
| `GET /api/checkins/due`, `POST /api/checkins` | E | Follow-up |

Every error has the same shape: `{ "code", "message", "next_action" }`.

The server enforces safety, not the screen ([the safety gate](05-guardrails-and-security.md)):

- Red-flag answers from any screen go to `POST /api/safety/assessments`.
- Choosing a product needs the gate, a recommendation that belongs to this user, and a fresh run of the hard filters against the newest assessment, avoid list, exclusions and product data.
- Each search records its assessment and profile version. If either has changed, its results are shown as expired.
- "Start using" is refused before 7 days of patch test. "Stop" is always allowed.

## B1 search pipeline

| Step | Done by | What happens | If it fails |
|---|---|---|---|
| 1 Read profile and safety result | code | Load constraints from the assessment | No valid assessment: refuse |
| 2 Find candidates | code | Category pages give product links; load cached details, fetch missing or old ones (at most 30) | See [06 reliability](06-reliability-and-scalability.md) |
| 3 Hard filters | code | Stock, budget, allergens, safety exclusions | Nothing left: "no safe match within your limits" |
| 4 Check ingredients | code | Drop products without a readable list | Same as above |
| 5 History | code | Drop products the user has excluded | |
| 6 Rank and explain | **AI** | Order at most 15 remaining candidates; reason and caution for the top 3 only | Labelled non-AI order, lowest price first |
| 7 Routine fit | code | Clash, timing and sunscreen rules | Remove that product, repeat step 6, at most 3 tries, then say so |

The search runs as a background task inside the API; the browser polls for progress. There is no separate queue or worker in version 1 (D-03).

## AI jobs

All calls go through `adapters/llm.py`. Nothing else imports the SDK.

| Job | Input sent | Output (validated) |
|---|---|---|
| `read_request` | The user's free text | Path, "mentions warning signs" yes or no |
| `rank_and_explain` | Skin type, goals, candidate products (id, name, price, ingredient names) | All ids in order; reason and caution for the top 3 |
| `explain_reaction` | Symptoms, timing, suspect products already ordered by code | Short plain-language explanation |

**Safety answers (pregnancy, medicines, conditions, procedures) are never sent to the AI.** Code has already applied them in step 3.

### Call settings

| Setting | Value |
|---|---|
| Model | `claude-opus-5-5`, set by the `LLM_MODEL` variable (D-04) |
| Thinking and effort | Thinking is always on for this model; set `effort` to `low` and raise only if tests show a need |
| Output | Structured output into a Pydantic model (`messages.parse`) |
| Time limit | 30 seconds per attempt, 1 retry (SDK built in), so about 60 seconds at worst |
| Refusals | Server-side fallback on (`server-side-fallback-2026-07-01`, `fallbacks="default"`) |
| Output limit (`max_tokens`) | `read_request` 2000, ranking 6000, reaction 3000; adjust after measuring in slice 3 |
| Checks before use | `stop_reason` is not `refusal` or `max_tokens`; parsed object present; ids were in the input, with no duplicates and not empty |

The exact SDK call combining structured output and fallback is verified against the SDK in slice 3, before it is relied on.

## Product data (Skinnora)

| Item | Rule |
|---|---|
| Permission | Held by the project owner |
| Discovery | Category and product pages only; no search or filter query strings (robots.txt) |
| Politeness | Honest user agent `SkinWisePrototype/0.1`, at most 1 request per second, robots.txt obeyed |
| Stored | Name, brand, category, price, stock, ingredient text, link, times fetched. No images or marketing text. |
| Price and stock age | Refresh after 24 hours; if refresh fails, show with "as of" date for up to 7 days |
| Ingredient list age | Refresh after 7 days; if refresh fails, use for up to 30 days with "checked on" date; older is excluded |
| Changed or vanished list | Re-checked as new; a vanished list excludes the product. A page that is not recognisably a product page (block, maintenance) never overwrites a stored record |
| Category pages | Product links stored; refresh after 24 hours, usable for 7 days. These fetches count toward the 30 per search |
| Warm cache | `make seed` fetches the common categories before a demo; check a few cached ingredient lists by hand against the live pages |
