# 02 System architecture

Choices: a React frontend and a FastAPI backend (decision D-01), with a **fixed pipeline** where code runs the steps and the AI does only narrow jobs (D-02). Several of those jobs run in parallel (D-20). Flows with diagrams: [01-flows.md](20-skinwise-mvp/2-design/01-flows.md). Containers: [02-containers.md](20-skinwise-mvp/2-design/02-containers.md).

## Parts

```mermaid
flowchart LR
  U[Browser] -->|pages| W[web: React]
  W -->|"/api JSON, session cookie"| A[api: FastAPI]
  A -->|read and write| DB[(PostgreSQL)]
  M["reload container, once a day"] -->|"fetch product pages"| S[Skinnora]
  M -->|"save products"| DB
  A -->|"narrow AI jobs and the agent"| L["Groq (now) or Claude"]
```

## Backend layers

Dependencies point inward: `api -> services -> domain`. `adapters` are plugged into services.

| Layer | Holds | May import |
|---|---|---|
| `domain/` | Safety rules, product filters, routine compatibility rules, ingredient matching. Pure functions. | Standard library only |
| `services/` | The pipeline and use cases (assess, search, patch test, reaction, check-in) | `domain`, adapter interfaces |
| `adapters/` | `groq_llm.py` (Groq), `llm.py` (Claude), `skinnora.py` (fetch and parse), database repositories | Outside libraries |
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
| AI | Groq with `openai/gpt-oss-120b` through LangChain `ChatGroq` (D-33, D-38); the agents are LangGraph graphs (D-38); the Anthropic Python SDK when `LLM_PROVIDER=claude` |
| Page parsing | BeautifulSoup |
| Passwords | argon2 |
| Tests | pytest, Vitest + React Testing Library, Playwright |
| Lint and types | ruff, mypy strict, eslint, tsc strict |

## API (first version)

| Method and path | Screen | Purpose |
|---|---|---|
| `POST /api/auth/register`, `/login`, `/logout` | | Account. Register takes the age band first; under 18 stores nothing. |
| `GET /api/me`, `DELETE /api/me` | | Current user; delete account and all data. Only the number of AI calls stays, without an owner |
| `GET`, `PUT /api/profile` | A1 | Skin details, goals, climate, allergies, budget |
| `GET /api/safety/answers/latest` | A1*, A2 | Pre-fill |
| `POST /api/safety/assessments` | A2, A3 | Answers in, outcome and reasons out |
| `GET /api/products?name=` | Routine entry | Find a product the user already owns |
| `GET /api/routine`, `POST /api/routine/own-products`, `DELETE /api/routine/own-products/{id}` | Routine entry | The user's current products |
| `GET /api/routine/check` | Routine entry | Clashes, balance, sunscreen, warnings about the user's own limits (R-CUR-01), and what could not be checked |
| `POST /api/searches`, `GET /api/searches/{id}` | B1, C1, C2 | Run a "replace" or "from scratch" search and return the result; read it again |
| `GET /api/products/{id}/ingredients` | C5 | Ingredient explanations and risk notes |
| `POST /api/routine-items`, `PATCH /api/routine-items/{id}` | C2* | Choose (by recommendation id), patch test, start, stop |
| `POST /api/exclusions` | C1, D | Never show this product to this user again |
| `POST /api/reactions` | D1, any time | Save the typed message, check it, read it with the AI, stop the product, return fixed advice or a fixed question |
| `PATCH /api/reactions/{id}` | D1 | Pick or correct the product and symptoms; answer the safety question |
| `POST /api/agent/ask` | Ask SkinWise | One question to the agent; the answer, its steps and product cards (D-34) |
| `GET /api/reactions`, `DELETE /api/reactions/{id}` | History | See and delete past reports |
| `GET /api/checkins/due`, `POST /api/checkins` | E | Follow-up |
| `DELETE /api/checkins/{id}/details` | History | Delete the details of one check-in |
| `POST /api/test-tools/age-data` | Test only | Moves this account's stored dates back by N days (D-13). Exists only when `ENABLE_TEST_TOOLS=true` |

Every error has the same shape: `{ "code", "message", "next_action" }`.

The server enforces safety, not the screen ([the safety gate](05-guardrails-and-security.md)):

- Red-flag answers from any screen go to `POST /api/safety/assessments`.
- Choosing a product needs the gate, a recommendation that belongs to this user, and a fresh run of the hard filters against the newest assessment, avoid list, exclusions and product data.
- Each search records its assessment and profile version. If either has changed, its results are shown as expired.
- "Start using" is refused before 7 days of patch test, or if the safety re-check fails. "Stop" is always allowed.

## B1 search pipeline

The same engine serves both buttons. "Replace" works on one category and keeps the rest of the routine fixed. "From scratch" works on four categories.

| Step | Done by | What happens | If it fails |
|---|---|---|---|
| 1 Read profile, safety result and routine | code | Load constraints | No valid assessment: refuse |
| 2 Find candidates | code | Read every stored product of the category; no request goes to the shop (D-28) | None has current data: "product information is unavailable" |
| 3 Hard filters | code | Korean brand, stock, budget, allergens, safety exclusions | Nothing left: "no safe match within your limits" |
| 4 Check ingredients | code | Drop products without a readable list | Same as above |
| 5 History | code | Drop excluded products and products the user reported a reaction to (R-HIST-01) | |
| 6 Fit filter | code | "Replace" only: drop candidates that add a rule break with the products being kept | Same as above |
| 6b Score | code | Order by the ingredient knowledge base: what helps the top goal, how good the evidence is, how much is in it (D-35) | |
| 7 Shortlist | **AI**, one specialist per category, in parallel; with one product, next to the compatibility agent (D-36) | Order the best 8 (whole routine: 4 each); top 3 with reason and caution | That category keeps the order of step 6b, labelled |
| 8 Compose | **AI**, "from scratch" only | Pick one per category so the routine is balanced; say why they fit together | Code picks, see step 9 |
| 9 Routine check | code | Clash, balance and sunscreen rules on the final routine | "From scratch": retry step 8 once, naming the problem; then code picks the best-scoring set that is compatible, labelled. A category with nothing compatible is left empty and the screen says why |
| 10 Compatibility | **AI**, then code | Compares the set (or the candidates with the products in use). Code keeps only notes that are true. "May irritate" sends the routine back once, and the changed routine is compared again (D-37, D-38) | Skipped; step 9 has already checked the rules |

The search runs inside the request; there is no background task, queue or worker in version 1 (D-03, D-28). The screen shows a loading state. Step 9 replaces the flowchart's "swap, max 3 tries" (D-15).

## AI jobs

All calls go through one adapter, chosen by `LLM_PROVIDER`: `groq_llm.py` (used now, D-33), `llm.py` (Claude, the only file that imports the SDK) or `fake_llm.py` (tests).

| Job | Input sent | Output (validated) |
|---|---|---|
| `shortlist` | Skin details, goals, climate, candidates (id, name, price, ingredient names, what the knowledge base says they help with) | All ids in order; reason and caution for the top 3 |
| `compare` | Skin details, products (name, known ingredients). A product the user typed goes without its name | Pairs with a fixed kind and one ingredient; no free text |
| `compose_routine` | Skin details, goals, climate, the top 3 of each category | One id per category and a short "why these work together" |
| `read_reaction` | The typed message; id and name of each product in the user's routine | A routine item id or "unclear"; symptoms, onset, strength, eased after washing, all from fixed sets. No free text |

**Safety answers (pregnancy, medicines, conditions, procedures) are never sent to the AI.** Code has already applied them in step 3. The one exception to "no typed text" is the reaction message (D-22), with the routine product names needed to match it, including names the user typed. A message may mention health matters, so the screen says it is read by an AI before the user sends it. The search jobs get no typed text. The agent (D-34) is the second exception: it gets the typed question and the names of routine products. Messages with health words are stopped by code first.

The jobs above are one call each, with a fixed input and a checked output. The main agent (D-34) picks its own steps, but only from fixed tools: see [26-agent-chat](26-agent-chat/4-build/01-plan.md) and [the team](28-knowledge-and-agent-team/2-design/01-design.md). Its steps are a LangGraph graph: [design](29-langgraph/2-design/01-design.md). When the main model is used up for the day, the helper model stands in (`agent_stand_in`). LangSmith is switched off in code, and no graph state is stored.

### Call settings (Claude)

These are for `LLM_PROVIDER=claude`. With Groq: `GROQ_MODEL` for the main and routine agents, `GROQ_HELPER_MODEL` for `shortlist`, `compare` and `agent_stand_in`; low effort; at most 1,500 output tokens (700 for an agent step, 900 for a helper). No retry inside the adapter, except one more try for a helper: when the model wrote broken JSON, or when the minute limit ends within 12 seconds.

| Setting | Value |
|---|---|
| Model | `claude-opus-5-5`, set by the `LLM_MODEL` variable (D-04) |
| Thinking and effort | Thinking is always on for this model; set `effort` to `low` and raise only if tests show a need |
| Output | Structured output into a Pydantic model (`messages.parse`) |
| Time limit | No retry, because the user is waiting and code has a fallback: `shortlist` and `compose_routine` 30 seconds, `read_reaction` 20 seconds. So a search waits at most about 30 seconds (replace) or 90 (from scratch) for the AI |
| Refusals | Server-side fallback on (`server-side-fallback-2026-07-01`, `fallbacks="default"`) |
| Output limit (`max_tokens`) | `shortlist` 6000, `compose_routine` 4000, `read_reaction` 2000; adjust after measuring in slices 4 and 6 |
| Checks before use | `stop_reason` is not `refusal` or `max_tokens`; parsed object present; ids were in the input, with no duplicates and not empty |

The exact SDK call combining structured output and fallback is verified against the SDK in slice 4, before it is relied on.

## Product data (Skinnora)

| Item | Rule |
|---|---|
| Permission | Held by the project owner |
| Korean only | A reviewed list of Korean brands in the code; a product from any other brand is not used. Japanese products wait for a shop that sells them |
| Ingredient meaning and risk | From our own reviewed table, never scraped from EWG, CosDNA or INCIDecoder (D-21); the screen may link to them |
| Discovery | Category and product pages only; no search or filter query strings (robots.txt) |
| Politeness | Honest user agent `SkinWisePrototype/0.1`, at most 1 request per second, robots.txt obeyed |
| When it is fetched | By the `reload` container, once a day while the app runs (D-40), or by hand with `make seed`. The best products of every search and routine are read again while the user waits: at most 5 pages for one search |
| What `make seed` reads | Every page of the four categories (feature 33; a safety stop at 400 products per category), and every stored product not among them. It ends with an error if more than half the pages fail |
| Stored | Name, brand, category, price, stock, ingredient text, link, times fetched. No images or marketing text. |
| Price and stock age | Usable for 7 days after fetching, shown with an "as of" date; then the product is not offered |
| Ingredient list age | Usable for 30 days, shown with a "checked on" date; older is excluded |
| Changed or vanished list | Re-checked as new; a vanished list excludes the product. A page that is not recognisably a product page (block, maintenance) never overwrites a stored record |
| Spot check | Compare a few stored ingredient lists with the live pages by hand |
