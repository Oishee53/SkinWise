# LangGraph and LangChain: results

Built on 2026-12-28, after the [design](../2-design/01-design.md).

## What is new for the user

1. **The agent goes on when the main AI is used up for the day.** A smaller AI with its own daily limit takes over, and the steps on the page say so. Very simple requests are still done by code, to save calls.
2. **A changed routine is checked again.** When the compatibility agent objects, the routine agent picks again and the new set is compared too. The set with the fewest objections is shown.

## The graphs (drawn from the code)

A dotted line is a decision. LangGraph runs agents that start together at the same time.

The main agent, `services/agent_graph.py`:

```mermaid
graph TD;
	__start__([<p>__start__</p>]):::first
	start(start)
	think(think)
	act(act)
	check(check)
	give_up(give_up)
	__end__([<p>__end__</p>]):::last
	__start__ --> start;
	act -.-> __end__;
	act -.-> give_up;
	act -.-> think;
	check -.-> __end__;
	check -.-> give_up;
	check -.-> think;
	start --> think;
	think -.-> act;
	think -.-> check;
	think -.-> give_up;
	give_up --> __end__;
	think -.-> think;
```

A whole routine, `services/routine_graph.py`:

```mermaid
graph TD;
	__start__([<p>__start__</p>]):::first
	cleanser_agent(cleanser_agent)
	moisturiser_agent(moisturiser_agent)
	sunscreen_agent(sunscreen_agent)
	treatment_agent(treatment_agent)
	collect(collect)
	routine_agent(routine_agent)
	rules(rules)
	code_picks(code_picks)
	compatibility_agent(compatibility_agent)
	finish(finish)
	__end__([<p>__end__</p>]):::last
	__start__ -.-> cleanser_agent;
	__start__ -.-> collect;
	__start__ -.-> moisturiser_agent;
	__start__ -.-> sunscreen_agent;
	__start__ -.-> treatment_agent;
	cleanser_agent --> collect;
	code_picks --> compatibility_agent;
	collect --> routine_agent;
	compatibility_agent -.-> code_picks;
	compatibility_agent -.-> finish;
	compatibility_agent -.-> routine_agent;
	moisturiser_agent --> collect;
	routine_agent --> rules;
	rules -.-> code_picks;
	rules -.-> compatibility_agent;
	rules -.-> finish;
	rules -.-> routine_agent;
	sunscreen_agent --> collect;
	treatment_agent --> collect;
	finish --> __end__;
```

One product, `services/agent_team.py`:

```mermaid
graph TD;
	__start__([<p>__start__</p>]):::first
	concern_agent(concern_agent)
	compatibility_agent(compatibility_agent)
	__end__([<p>__end__</p>]):::last
	__start__ -.-> __end__;
	__start__ -.-> compatibility_agent;
	__start__ -.-> concern_agent;
	compatibility_agent --> __end__;
	concern_agent --> __end__;
```

## Tests (in Docker)

| Check | Result |
|---|---|
| Lint, format, types (140 files) | Passed |
| Backend unit tests | 893 passed |
| Backend integration tests | 232 passed |
| Web lint, build, tests and API types | Passed |
| Browser journeys | 31 passed |

The new tests cover: the stand-in (used, not used, failing too), the second comparison, loops that end, the call limits, agents that really work at the same time, and LangSmith off.

## With the real AI

| Question | Main AI | Result |
|---|---|---|
| Wrinkles: which serum and why? | Working | 3 fitting serums with reasons, 2.6 s |
| Build me a routine for dark spots | Working | 4 products in 2.8 s, but the moisturiser agent gave no usable answer, so the knowledge base ordered the moisturisers |
| The same, asked again | Working | 4 products in 3.2 s, all four agents worked |
| Wrinkles: which serum and why? | "Used up" (pretended in the test script) | The smaller AI answered in 2.1 s, 3 fitting serums |
| Which creams do buyers complain about least? | "Used up" (pretended) | The smaller AI said that there is no complaint information, 3.5 s |

## Not seen, or not solved

- **The second comparison was not seen with the real AI:** in these runs the compatibility agent never objected. It is tested with a scripted AI only.
- **Why the moisturiser agent's answer was unusable that one time is not known.** It did not happen again.
- Many questions within one minute still reach Groq's limit per minute (8,000 tokens). Then the knowledge base decides, and the page says so.
- The smaller AI was asked only two questions. The exam was not run with it.
- 17 of the 25 exam questions are still not asked with the real AI.

## Files

- New: `agent_graph.py`, `routine_graph.py`, `tests/unit/test_agent_graphs.py`.
- Removed: `scratch_builder.py` (now `routine_graph.py`).
- Changed: `groq_llm.py`, `agent_service.py`, `agent_team.py`, `ai_service.py`, `shortlist_steps.py`, `search_service.py`, `ports.py`, `api/agent.py`, `main.py`, `pyproject.toml` and their tests.
