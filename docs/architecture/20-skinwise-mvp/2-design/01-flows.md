# Flows

Every flow shows who calls whom, what is stored and what can fail.

## 1. Register and age gate

```mermaid
flowchart TD
  S[Open app] -->|choose age band| G{18 or over?}
  G -->|no| X["Turned away. Hospital emergency text shown. Nothing stored"]
  G -->|"yes: email, password"| R[POST /api/auth/register]
  R -->|"store user, start session"| P[A1 profile]
  R -->|"email already used or weak password"| E["Message on the form"]
```

## 2. Safety check (every visit: A1*, A2, A3, A4)

```mermaid
flowchart TD
  V[Visit] -->|GET latest answers| F["A2 pre-filled, warning signs empty"]
  F -->|"older than 30 days"| F30[Ask every question again]
  F30 -->|submit| C
  F -->|submit| C[POST /api/safety/assessments]
  C -->|"run rules, store assessment"| O{Strongest outcome}
  O -->|EMERGENCY| EM["Go to hospital emergency now. End"]
  O -->|SEE_DERMATOLOGIST| D["A4: reason, what to bring. End"]
  O -->|PROCEED_WITH_CAUTION| PC["Show what is excluded and why"]
  O -->|PROCEED| N["Two buttons: I have a routine / Start from scratch"]
  PC -->|continue| N
  C -->|"API or database error"| FC["Cannot check safety: no products, hospital emergency text"]
```

## 3. "I have a routine" (routine entry and check)

```mermaid
flowchart TD
  A[Add each current product] -->|"found by name"| K[Product from our catalogue]
  A -->|"not found: paste ingredient list"| P[Matched against safety lists]
  A -->|"name only"| U[Marked unknown]
  K --> CHK["GET /api/routine/check"]
  P --> CHK
  U --> CHK
  CHK -->|"warnings with reasons, and what could not be checked"| R[Routine screen]
  R -->|"choose a product to replace, or a category to add"| S[Search, flow 4]
  R -->|"a block rule is broken"| SC["Offer: Start from scratch"]
```

## 4. Search (B1, then C1 or C2)

The products are already in the database, loaded by `make seed` (D-28). The search is one normal request.

```mermaid
sequenceDiagram
  participant B as Browser
  participant A as API
  participant D as Database
  participant L as Claude
  B->>A: POST /api/searches (mode, category)
  A->>D: check the safety gate, load profile, routine and stored products
  Note over A: code filters, ingredient check, history, fit filter
  par one call per category
    A->>L: shortlist (candidates)
    L-->>A: ordered ids, reasons for top 3
  end
  A->>L: compose_routine (from scratch only)
  L-->>A: one id per category
  Note over A: validate ids, routine check (retry compose once, else code picks)
  A->>D: store the run and recommendations
  A-->>B: status and results
```

| What can fail | Result |
|---|---|
| No valid assessment | 403, go to the safety questions |
| Catalogue empty or out of date for the category | `FAILED`: "product information is unavailable" |
| Nothing passes filters | `NO_MATCH`; suggest changing budget or category only |
| One category finds nothing (from scratch) | Routine with that place empty, and why |
| A shortlist call fails | That category by price, labelled |
| Compose fails or breaks a rule twice | Code picks the cheapest compatible set, labelled |
| Unexpected error | Nothing is saved; "try again" |

## 5. Choose, ingredients, patch test (C1, C2, C5, C2*)

```mermaid
flowchart TD
  C1["Result: C1 replacement or C2 routine"] -->|"Ingredients: GET /api/products/id/ingredients"| C5["C5: what each does, risk notes, allergens marked"]
  C5 -->|back| C1
  C5 -->|"ingredient not in table"| NV["No verified information"]
  C1 -->|"Choose: POST /api/routine-items"| CHK{"Gate, filters and routine check still pass?"}
  CHK -->|no| EXP["Refused: say why, check safety or search again"]
  CHK -->|yes| PT["C2*: first product PATCH_TESTING; later steps PLANNED"]
  C1 -->|"Exclude: POST /api/exclusions"| EX[Store exclusion, new search]
  PT -->|"at least 7 days, no reaction, safety re-check passes"| U[IN_USE, set check-in date]
  PT -->|"re-check fails"| NO["Refused: name what excludes it or clashes"]
  PT -->|reaction| D1[Flow 6]
  PT -->|"another test already running"| W["Refused: finish that one first"]
  U -->|"check-in done, or the step is stopped"| NEXT["Next planned product can be patch tested"]
```

## 6. Reaction (D1)

```mermaid
flowchart TD
  H[Having a reaction?] --> C["Chat opens: type here. Warning signs listed above, each tappable"]
  C -->|"tap: swelling or tight throat, breathing, eye injury, faint or confused, spreading blisters or peeling, rash that does not fade, infected skin with fever"| EM["Emergency. Chat ends"]
  C -->|"tap: blisters where applied, severe pain, widespread redness, intense itching, spreading rash, pus, fever"| DR["See a doctor. Chat ends"]
  EM -->|"record stop: POST /api/safety/assessments"| ST[(Blocks search and choose)]
  DR -->|"record stop"| ST
  ST -->|"then, below the help text: which product?"| RX["Report saved, product excluded"]
  C -->|"type"| M["User types what happened. Says: saved, deletable, read by an AI"]
  M -->|"POST /api/reactions"| K["Message saved; code keyword check first, then the AI reads product and symptoms"]
  K -->|"warning sign found by either"| AGAIN{"Explicit safety question"}
  AGAIN -->|yes| WS["Emergency or doctor screen, as the rule says"]
  AGAIN -->|no| P
  K -->|"no warning sign"| P{"Product and symptoms clear?"}
  K -->|"AI fails or call limit"| L["Pick product and symptoms from lists"]
  P -->|no| L
  P -->|yes| O["Report recorded; product STOPPED; fixed advice; Change or Delete"]
  L --> O
  O -->|"find another"| SR["Safety check, then search"]
  O -->|"getting worse"| DR
```

A stop reached this way is recorded like any other. If the keyword check finds a warning sign, the question is shown at once and the AI is not called until the answer is "no". Until it is answered, search, choose and start are blocked.

"Change" corrects the product or symptoms. For a report without a warning sign, Change and Delete return the item it stopped to its earlier status. After a red flag they never lift the exclusion.

The reaction button is available on every screen. SkinWise does not guess the cause in version 1. A product with a report is never suggested again (R-HIST-01); deleting the report lifts this, except after a red flag. After a red flag, the product is excluded; if the user does not say which, the one being patch tested is.

## 7. Check-in (E)

```mermaid
flowchart TD
  L[Log in] -->|"GET /api/checkins/due"| Q{Due?}
  Q -->|no| H[Home]
  Q -->|yes| RF{"Red-flag question"}
  RF -->|yes| STOP["Record stop; emergency or doctor screen"]
  RF -->|no| E["How is it going?"]
  E -->|working well| N["Next planned product, or done"]
  E -->|"no change: acne under 8 weeks, or any other goal"| W[Keep going, set a later date]
  E -->|"no change: acne, 8 weeks or more"| DERM["R-DERM-05: see a dermatologist, record stop"]
  E -->|irritation| D1[Flow 6]
  E -->|"stopped or not suitable"| S["STOPPED, exclude, search for an alternative"]
  E -->|"save fails"| R["Say it was not saved, keep the answers on screen"]
```

Check-in dates (question 11), counted from the day the user starts using the product: cleanser, moisturiser and sunscreen day 10. A `TARGETED` product follows the user's top goal: acne week 6 and 12, dark marks week 8, anything else week 6. The next planned product unlocks after the **first** check-in, or when the step before it is stopped.
