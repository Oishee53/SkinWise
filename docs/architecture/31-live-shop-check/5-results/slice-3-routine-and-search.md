# Slice 3, live check for the routine and the normal search: results

Built on 2026-12-29, after the [plan](../2-design/01-plan.md). With this slice the plan is complete.

## What it does

| Where | How |
|---|---|
| Normal search | The same check as on the Ask page: the best 3 are confirmed, and one that no longer passes makes room for the next |
| Whole routine (own button, or "build me a routine" on the Ask page) | The team of agents chooses first. Then code opens the page of each chosen product |

When a product of a routine no longer passes:

1. The others stay, and code picks the next product that goes with them.
2. If nothing goes with them, code chooses a whole new set from everything that passes.
3. The fixed rules check the new set, and its new products are opened too.
4. The AI's text about the first set is removed, because it is no longer true.

The team of agents is not asked again: that would take too long.

At most 5 pages are opened, also for a routine. If more products fail, the last places are filled with saved products, and "What I did" says that not every price was checked and how old the prices are.

If the ingredient list of a shown product changed, the AI's reason for it is removed too.

## A bug found on the way

When the AI limit left no call for any helper, the normal search and `find_products` crashed with an error 500. This was in the code since commit `f2f811f`, not from this feature. Now the knowledge base decides, as it was meant to. Fixed in `agent_team.py`, with a test that failed before.

## Tried with the real shop

| Case | Result |
|---|---|
| Whole routine | 4 pages, 4 products, 5.7 seconds |
| Normal search, moisturiser | 3 pages, 3 products, 4.0 seconds |
| Whole routine, the first product made "sold out" in the script | 5 pages, a new cleanser, the other three stayed, 6.7 seconds |

For the trial the "less than 1 hour" rule was shortened. The AI limit was reached, so the knowledge base chose here. **Not seen yet:** the real AI team together with the live check. The tests cover it with a scripted AI.

## Tests (in Docker)

| Check | Result |
|---|---|
| Lint, format, types | Passed |
| Backend unit tests | 1,010 passed |
| Backend integration tests | 302 passed |
| Web lint, build, tests (139) and API types | Passed |
| Browser journeys | 31 passed |

The exam was not run again.

## Files

New: `services/routine_live_check.py`, `tests/integration/test_search_live_check.py`. Changed: `live_check.py`, `search_service.py`, `routine_graph.py` (one name), `agent_tools.py`, `agent_service.py`, `agent_team.py` (the bug), `api/searches.py`, `tests/unit/test_agent_graphs.py`. No database or page change.
