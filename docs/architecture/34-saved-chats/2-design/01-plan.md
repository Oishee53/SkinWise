# Saved chats: plan

Status: approved by the owner on 2026-12-30 and built ([results](../5-results/results.md)).

## What the owner asked (2026-12-30)

"i want to store all the conversation session wise in the ask section.. and this session context should also be stored"

## Today

- The chat lives only in the open page. Leaving the page or reloading it forgets everything.
- The page sends the last 8 lines back with each question; the server saves none of them.
- The product searches behind the answers are already saved in PostgreSQL (`search_runs`, `recommendations`).

## What the user will see

- The Ask page has a list "Your chats", the newest first, with "New chat". The title is the first question.
- Opening a chat shows its questions, answers, "What I did" and product cards again. The user can go on asking in it, and "this one" or "show me more" still works days later.
- After a reload the page opens the chat the user was in.
- A chat can be deleted, after a second click to confirm.
- "The chat is not saved" on the page is replaced: chats are saved in the account and can be deleted.

## Design

Two new tables in the same PostgreSQL 16 database (Alembic migration `0009`):

| Table | Columns |
|---|---|
| `chats` | id, user, title, created, last used |
| `chat_turns` | id, chat, number, question, answer kind, answer text, steps, ids of the saved searches, how many more passed, report id, time |

- **The context is these saved turns.** The page sends only the chat id and the new question; the server reads the earlier turns itself. This is also safer: the page can no longer send invented earlier lines.
- The AI still reads only the last four questions and answers (the free Groq limit is per minute). Code reads the products shown in the **whole** chat, so "show me more" does not bring one back.
- The cards are read from the saved searches, not copied.
- A turn is saved together with its answer. A question that ended in an error is not saved; the page keeps it in the box to send again.

New API: list chats, open one, delete one. `POST /api/agent/ask` takes `chat_id` (empty: a new chat) in place of `earlier`, and returns it.

## Safety and privacy

| Point | How |
|---|---|
| An old chat shows an old product | The server already marks a search as expired when the safety check or profile has changed since, and refuses to choose from it. **New:** the page does not show this mark yet; it will show such cards without "choose" and offer to search again. Choosing any other card still checks the product against today's safety answers, as now |
| Health words in a saved question | Saved, because the owner wants the whole chat, and treated as **health data**. They are still never sent to the AI (D-05): the same filter runs on the saved lines |
| Warning signs in an old chat | Only text. They never answer today's safety questions (D-08) |
| Someone else's chat id | "Not found", the same as an id that does not exist |
| Deleting the account | Deletes all chats |
| Deleting a chat | Deletes its turns. Reaction reports, routine and avoid list stay, or a safety stop could be deleted by accident |
| Logs | No chat text in logs, as now |

## Slices

Tests first, error cases first. Everything in Docker.

1. **Save and remember (backend):** migration, saving turns, context from the database, list, open and delete.
2. **The page:** the chat list, new chat, reopen, delete, the new privacy text, and a browser test: ask, reload, go on asking.

The API changes in slice 1, so the two are delivered together.

Error cases tested first: another user's chat; a deleted chat; a health line never reaches the AI from a saved chat; an expired card cannot be chosen; an AI failure leaves no half-saved turn; two questions at once in one chat; account deletion removes the chats.

## Files

- Backend: `tables.py`, a new `chat_repository.py`, migration `0009`, `ports.py`, `agent_service.py`, `chat_memory.py`, `api/agent.py`, and their tests.
- Frontend: `ask.tsx`, `client.ts`, the generated `schema.d.ts`, styles, tests, and one test in `e2e/`.
- Docs: D-43, the domain model, the privacy part of doc 05, and results.

## Not included

- Search inside chats, renaming, sharing.
- Automatic deletion after some time. Chats stay until the user deletes them.
- Chats from before this feature: they were never saved.
