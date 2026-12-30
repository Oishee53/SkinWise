# Knowledge base and agent team: design

Asked by the owner on 2026-12-27: choose products by what their ingredients do for the user's concern, check them against the rest of the routine, and let several agents work at the same time.

## What was wrong before

| Question | Honest answer before this change |
|---|---|
| Does it read the Skinnora ingredient list? | Yes, for safety, the avoid list and clashes |
| Does it choose by concern? | Hardly. A short word list, for serums only and for the top goal only. It matched 51 to 55 of 60 real serums for most goals, so it separated almost nothing. Cleansers, moisturisers and sunscreens came in price order |
| Is the routine checked for clashes? | Yes, by fixed rules |
| Several agents? | No. One agent, plus parallel ranking calls for a whole routine |
| Could a whole routine hold an acid or retinoid serum? | No, by mistake: each product was checked as if it stood alone, so "needs a sunscreen" removed it although the plan has a sunscreen |

## Knowledge base

`reference/concern_knowledge.py`. Each entry: ingredient, how to find it on a label, the concerns it helps, how good the evidence is, and a link.

| Level | Meaning |
|---|---|
| good | Several controlled trials, or a systematic review that supports it |
| some | At least one controlled test on people |
| early | Small, uncontrolled, combined with other ingredients, or laboratory only |

An ingredient without a source we found stays out (for example allantoin, zinc PCA, beta-glucan, squalane). DRAFT, like every rule (D-32): it says what an ingredient is used for, never that it cures.

A second list says what suits some skin less: fragrance, acids and retinoids for sensitive skin; drying agents for dry skin; rich oils for skin that breaks out.

## Score (`domain/concern_fit.py`, no AI)

1. Needs: top goal (weight 10), other concerns (2), and what the skin details say (sensitive 2, dry, oily, acne-prone 1). Every concern named in the chat gets weight 10, and stays until the user names others (D-44).
2. For each need the best ingredient counts: evidence level x amount.
3. Amount: 3 when the product is named after the ingredient, else 2, or 1 when it stands low in the list (after a preservative or thickener that is normally at most about 1%, or after place 15). This is a guess from the label order. Ingredients that work at tiny amounts (retinoids, peptides, adenosine) are never counted as low.
4. Rinsed off (cleansers): only 1 point, except acids and benzoyl peroxide, which were tested in washes.
5. Something that suits the skin less costs points and is shown as a note.
6. Between equals, a product without a strong active that the top goal does not need comes first.
7. Price decides only between equal scores. The budget stays a hard limit.

A whole routine also avoids the same strong ingredient (azelaic acid, vitamin C, a retinoid, an acid) in two products that stay on the skin.

The score only orders products. It never brings back one that a safety rule removed.

## The team

```
              Main agent (understands the request, plans, answers)
                               |
                  fixed filters + knowledge score
                               |
   one product: at the same time        whole routine: at the same time
   - Concern agent (ranks)              - Cleanser agent
   - Compatibility agent (compares      - Moisturiser agent
     with the products in use)          - Sunscreen agent
                                        - Treatment agent
                                                |
                                        Routine agent (one of each)
                                                |
                                        Compatibility agent (looks at the set;
                                        a real objection goes back once)
                               |
                  fixed rules check again and have the last word
```

- The compatibility agent can only be stricter. It answers with a fixed kind (`repeats`, `may_irritate`), two products and one ingredient. Code checks that the ingredient is really in the list and writes the sentence, so it cannot invent a clash.
- `may_irritate` moves a product down, or sends the routine back once. `repeats` is only a note.
- Products offered as alternatives are not compared with each other: the user picks one.
- Two free models, each with its own daily limit: the main and routine agents use `GROQ_MODEL`, the others `GROQ_HELPER_MODEL`.
- Any agent that fails is skipped: the knowledge score and the fixed rules still give a full result.
- If the main agent cannot be reached, code reads simple requests ("suggest a routine", "sunscreen for dark spots") and says that it did.
- D-05 is unchanged: no safety answer and no avoid list goes to any agent. Names the user typed for own products are not sent to the helpers.

## Done means

Tests for each point above, all checks green in Docker, and the real catalogue gives different, explained orders for different concerns.
