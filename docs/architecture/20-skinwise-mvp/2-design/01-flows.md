# Flows

Every flow shows who calls whom, what is stored and what can fail.

## 1. Register and age gate

```mermaid
flowchart TD
  S[Open app] -->|choose age band| G{18 or over?}
  G -->|no| X["Turned away. Emergency line shown. Nothing stored"]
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
  O -->|EMERGENCY| EM["Call 999 now. End"]
  O -->|SEE_DERMATOLOGIST| D["A4: reason, what to bring. End"]
  O -->|PROCEED_WITH_CAUTION| PC["Show what is excluded and why"]
  O -->|PROCEED| N[Continue]
  PC -->|continue| N
  C -->|"API or database error"| FC["Cannot check safety: no products, 999 text"]
```

## 3. Request and search (A1, B1, C1)

```mermaid
sequenceDiagram
  participant B as Browser
  participant A as API
  participant D as Database
  participant S as Skinnora
  participant L as Claude
  B->>A: POST /api/intent (free text)
  A->>L: read_request (text only)
  L-->>A: path, warning-sign flag
  A-->>B: path, or buttons, or the safety question
  B->>A: POST /api/searches (path, category)
  A->>D: check the safety gate (newest assessment), create run
  A-->>B: 202 search id
  A->>D: load cached products
  A->>S: fetch missing or old pages
  S-->>A: pages
  A->>D: store products
  Note over A: code filters, ingredient check, history
  A->>L: rank_and_explain (candidates)
  L-->>A: ordered ids and reasons
  Note over A: validate ids, routine-fit check (max 3 tries)
  A->>D: store recommendations
  B->>A: GET /api/searches/{id} (poll)
  A-->>B: step, status, results
```

| What can fail | Result |
|---|---|
| No valid assessment | 403, go to the safety questions |
| Free text mentions a warning sign (keyword list or AI) | Explicit yes/no question; yes is recorded as a stop and ends as in flow 2 |
| AI cannot read the text | Keyword check still runs; then path buttons |
| Skinnora down and cache too old, or pages cannot be parsed | `FAILED`: "product information is unavailable" |
| Unexpected error, restart or 180-second deadline | `FAILED`: "try again" |
| Nothing passes filters | `NO_MATCH` with what to change |
| AI ranking fails | Labelled non-AI order |
| Three routine-fit failures | Stop and explain |

## 4. Choose, ingredients, patch test (C1, C5, C2*)

```mermaid
flowchart TD
  C1[C1 result] -->|"Ingredients: GET /api/products/id/ingredients"| C5["C5: reviewed table text, allergens marked"]
  C5 -->|back| C1
  C1 -->|"Choose: POST /api/routine-items"| CHK{"Gate and filters still pass?"}
  CHK -->|no| EXP["Refused: say why, check safety or search again"]
  CHK -->|yes| PT["C2*: patch test, status PATCH_TESTING"]
  C1 -->|"Exclude: POST /api/exclusions"| EX[Store exclusion, new search]
  PT -->|"at least 7 days, no reaction: PATCH"| U[IN_USE, set check-in date]
  PT -->|"reaction: PATCH"| D1[Flow 5]
  PT -->|"another test already running"| W["Refused: finish that one first"]
  C5 -->|"ingredient not in table"| NV["No verified information"]
```

## 5. Reaction (D1, D2)

```mermaid
flowchart TD
  H[Having a reaction?] -->|first question| RF{Red flag?}
  RF -->|"swelling, breathing, eye injury, faint or confused"| EM["Emergency. Chat ends"]
  RF -->|"blisters, severe pain, widespread redness, intense itching, spreading, pus, fever"| DR["See a doctor. Chat ends"]
  EM -->|"record stop: POST /api/safety/assessments"| ST[(Blocks search and choose)]
  DR -->|"record stop"| ST
  RF -->|no| Q["Which products, symptoms, when, how strong"]
  Q -->|"POST /api/reactions (stores nothing)"| O["Code orders suspects: newest first; the tested item becomes STOPPED"]
  O -->|explain_reaction| X["D2: best guess, not a diagnosis, what to do now"]
  O -->|"AI fails"| T["Template text, labelled"]
  X -->|"tick save: POST /api/reaction-history"| SV[(Store report)]
  X -->|"Exclude product"| EX[Store exclusion]
  X -->|"gentler alternatives"| SR["Safety check, then search"]
  X -->|"getting worse"| DR
  Q -->|"free text keyword, asked once"| AGAIN{"Safety question again"}
  AGAIN -->|yes| DR
  AGAIN -->|no| O
```

## 6. Check-in (E)

```mermaid
flowchart TD
  L[Log in] -->|"GET /api/checkins/due"| Q{Due?}
  Q -->|no| H[Home]
  Q -->|yes| RF{"Red-flag question"}
  RF -->|yes| STOP["Record stop; emergency or doctor screen"]
  RF -->|no| E["How is it going?"]
  E -->|working well| N[Next step or done]
  E -->|"no change, under 8 weeks"| W[Keep going, set a later date]
  E -->|"no change, 8 weeks or more"| DERM["R-DERM-05: see a dermatologist, record stop"]
  E -->|irritation| D1[Flow 5]
  E -->|stopped| S["STOPPED, exclude, offer a new search"]
  E -->|"save fails"| R["Say it was not saved, keep the answers on screen"]
```

Check-in dates (question 11): cleanser, moisturiser and sunscreen day 10 after the patch test. A `TARGETED` product follows the user's top goal: acne week 6 and 12, dark marks week 8, anything else week 6.
