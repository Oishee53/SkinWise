# LangGraph and LangChain: design

Asked by the owner on 2026-12-28: use a more complex flow where it improves the agent, and build it with LangGraph and LangChain.

## What the graphs add

| Today | With the graphs |
|---|---|
| When the main model's daily limit is used up, only simple requests work, by code | The main agent goes on with a second model (**stand-in**); code is the last way out |
| When the compatibility agent objects, the routine is changed once and the new one is not compared again | The changed routine goes back to the compatibility agent |
| Loops and retries are hidden in `for` loops | Each step is a node, each decision an edge; the drawing below is made from the code |

## Graph 1: the main agent (`services/agent_graph.py`)

```
start -> think -> act -> think ...            (a tool was asked for)
              \-> check -> finish             (an answer that passes every check)
                       \-> think              (one bad answer: told why, once)
         think -> think                       (one failed call; stand-in when the limit is the day's)
         think -> finish by code              (no AI left, 6 calls or 60 seconds)
```

## Graph 2: a whole routine (`services/routine_graph.py`)

```
start -> Cleanser agent    \
      -> Moisturiser agent  \
      -> Sunscreen agent    /-> collect -> routine agent -> rules -> compatibility agent -> finish
      -> Treatment agent   /                    ^            |               |
                                                +--- broken -+--- objection -+
                             no usable answer -> code picks the set -> compatibility agent
```

Limits: the routine agent works at most 3 times, the compatibility agent at most 2 times.

## Graph 3: one product (`services/agent_team.py`)

`start -> concern agent and compatibility agent (same time) -> finish`

## LangChain

`ChatGroq` makes the calls to Groq in place of our own HTTPS code. Our checks stay: LangChain does not retry, does not check tool input and does not choose anything.

## What does not change

- Warning signs, reactions, allergies and health words are handled by code before any graph starts.
- Every filter, the clash rules and the checks on the answer stay code (D-15, D-34, D-37).
- D-05: no safety answer or avoid list goes to any agent.

## New risks and what is done

| Risk | What is done |
|---|---|
| LangSmith (part of LangChain) can send prompts to a website when a setting is on | Switched off in code at the start, also when the environment says on. Tested |
| A graph can save its state | No checkpointer: nothing of the chat is stored |
| A loop without end | Counters in the state, and LangGraph's own step limit as a second stop |
| Agents at the same time share one database connection | Parallel nodes only call the AI. Limits are read before and counted after |
| More packages | Pinned: langgraph, langchain-core, langchain-groq. The full `langchain` package is not needed: it adds ready-made agents, and ours needs its own checks |

## Done means

All earlier tests still pass (the behaviour stays), new tests for the stand-in, the second comparison, the loop limits and LangSmith off, and a run with the real AI.
