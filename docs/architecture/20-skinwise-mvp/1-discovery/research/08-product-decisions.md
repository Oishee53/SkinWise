# Research 08: Product decisions (no research possible, owner chooses)

These unknowns are choices, not facts. Each has a proposal to speed up the owner's answer. They move to `3-decisions/` in Phase 3.

| # | Topic | Options | Proposal | Flowchart |
|---|---|---|---|---|
| 1 | **LLM and web search** | Claude, other providers; built-in web search tool vs own search | Decide in Phase 2 after the privacy answer (research 07). Requirement: every product claim must cite a source. | B1, C5 |
| 2 | **Label photo reading** | Version 1 or later | Later. Version 1: user types or picks the product name. A vision model can read labels, but wrong readings of allergens are a safety risk. | A1 |
| 3 | **Platform** | Web app, mobile app, chat (e.g. Messenger, WhatsApp) | Web app (works on phones in a browser), easiest to test in Docker and with browser E2E tests. | All |
| 4 | **Language** | English, Bangla, both | English first, Bangla in a later slice; all text in one place so it can be translated. | All |
| 5 | **Disclaimer** | Wording and where it shows | Short line on every result: "A best guess, not a diagnosis"; full text on A4 and first launch. Lawyer to review. | A4, D2 |
| 6 | **Reminders and check-ins** | In-app only, push, email | In-app only for version 1 (matches C2* "in the app"). | C2*, E |
| 7 | **Accounts** | Login required, or anonymous | Login required, because returning-user flow (A1*), history and check-ins need it. | A1*, E |
| 8 | **Retries** | Max 3 tries in B1 | Keep 3 (from flowchart). | B1 |
