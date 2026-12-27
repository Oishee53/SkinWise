# Improvement step 2: better answers

Date: 2026-12-27. Plan: [02-improvement-plan.md](../4-build/02-improvement-plan.md).

## What changed

| Part | Before | Now |
|---|---|---|
| Finding a product by name (`product_search.py`, new) | Only the exact words in the exact order | Exact words first. If nothing has them: all words in any order, small typos, and other words for the kind ("sunscreen" finds "Sun Cream"). One word that fits nowhere means "not found": a wrong product is worse. The routine page uses the same search |
| "How to use" (`how_to_use.py`, new tool) | "We have no information" | Fixed text from our own rules, written by code. The AI only picks the tool and never sees the text |
| AI writes instructions itself ("twice a week") | Not checked | Refused by code |
| Cards | Only the numbers the AI gave | Also every product the answer names, and every product the user asked about, up to 3 |
| "No buyer reviews" | Said twice | Said once, with the names |
| Waiting | Not explained | After a whole routine, and when the AI is busy: wait about a minute. Not said when our own daily limit is used up, because waiting would not help. **Corrected later on 2026-12-27:** the owner got "wait about a minute" while Groq's 100 calls of the day were used up. The app now reads how long Groq says to wait; over 2 minutes it says "The free AI is used up for now. Please try again later" |

## What "how to use" can say

From our rules: morning or evening, patch test, one new product at a time, morning sunscreen with a retinoid or acid, and clashes between products. **Our rules say nothing about how often to use a product or which goes on first**, so the answer says that and points to the label.

- A product the safety answers warn about (for example retinol in pregnancy) gets only "ask your doctor or pharmacist whether this suits you", no instructions.
- That text follows from a safety answer, so it is also left out when the chat is sent back to the AI (D-05).
- Nobody medical has checked these rules (D-32).

## Tried on the real catalogue

52 everyday names. The first 30 showed one **wrong product** ("i'm from rice sunscreen" gave another brand) and one miss ("tiam vitamin b3"). Both were fixed; the 22 names after that gave no wrong product. Brands we do not sell (CeraVe, Garnier, Cetaphil) are "not found". Still missed: "numbuzin number 1 sunscreen" (the shop writes "No.1").

## Tried with the real AI (10 questions)

| Question | Result |
|---|---|
| How often my retinol serum, and in which order? | Rules shown, says openly what we have no rule for |
| How do I use my retinol serum? (pregnant user) | Only "ask your doctor or pharmacist" |
| The same in Bangla with English letters | Right |
| Cleanser under 800 taka, and how to use it | Card and rules together |
| Is the Round Lab Birch Juice sunscreen good for me? | Found. No card at first; right after a fix |
| Round Lab or 3W Clinic? | Both found. First no cards, then one. The last fix shows both: tested with a scripted AI, **not repeated with the real one** (Groq's daily limit was nearly used up) |
| Sunscreen under 1000; moisturiser with ceramide; what is missing? | Right, with all cards |
| Big pores and dull face | Groq could not read the AI's answer twice: "I could not finish", with 3 cards |

## Tests (final code, in Docker)

| Part | Result |
|---|---|
| Backend | 950 passed (744 unit, 206 API) |
| Web | Lint, types, build and all tests passed |
| Browser | 31 passed |

One API test failed once in an earlier run and passed in the last one (`test_a_warning_sign_at_a_check_in_stops_like_a_report`). It expects a check-in that is due at an exact moment, so the clock of Docker jumping back is the likely cause. In the app that would only show the check-in some minutes later.

Not looked at by eye: the line breaks of the "how to use" text on the page.

## Still open

- The AI sometimes says a bit more than the reviews do ("proven non-irritating feedback" from one buyer). Good material for the exam in step 3.
