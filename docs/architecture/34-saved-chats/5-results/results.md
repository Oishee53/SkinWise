# Saved chats: results

Built on 2026-12-30 after the owner approved the [plan](../2-design/01-plan.md). Decision D-43. Both slices are done.

## What works now

- Every question on the Ask page is saved with its answer, steps and products, in PostgreSQL (`chats` and `chat_turns`, migration `0009`).
- "Your chats" lists them, the last used on top. A chat can be opened, continued and deleted (second click to confirm). "New chat" starts another.
- After a reload, "Ask" opens the chat that was open in this tab. The browser keeps only its id.
- The server reads the context from the saved chat. The AI gets the last four questions and answers, code knows the products of the whole chat.

## Safety

- A question with health words is saved but never sent to the AI, also not later from the saved chat (tested).
- After a new safety check or a changed profile, the products in older answers have no "choose" button, only "Search again". The server refuses them too. A new safety check is needed after 12 hours or a new login, so this is normal for a chat from yesterday.
- A warning sign typed in a chat that no longer exists still opens the safety question.
- Deleting a chat leaves reaction reports in place.

## Different from the plan

- If a chat is deleted in another tab while the AI works, the answer is still shown, but not saved.
- The exam (`app/exam/run.py`) sent earlier lines itself. A follow-up question now goes on in the same saved chat, as a user would.
- In one answer with several kinds of products, a saved search now gives them back in the order they were shown.

## Tried with the real AI

A test account asked for a sunscreen under 1,500 taka. The app was started anew, then "does the first one have retinol in it?" was answered about the first card. The opened chat was the same as the two answers. The account was deleted.

## Tests (in Docker)

| Check | Result |
|---|---|
| Lint, format, types | Passed |
| Backend unit tests | 1,082 passed |
| Backend integration tests | 351 passed. Two failed in the first full run, because they still sent the chat the old way; they were changed and their groups run again |
| Web lint, build, tests and API types | Passed |
| Browser journeys | 32 passed, one of them new |

The exam was not run again.

## Known limits

- The title of a chat is its first question, so health words can be seen in the list.
- Chats have no end date and cannot be searched or renamed.
