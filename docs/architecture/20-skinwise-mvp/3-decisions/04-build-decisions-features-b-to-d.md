# Build decisions for features B to D (2026-12-20)

Made while building slices 3a to 7b in one pass, at the owner's request ("build it properly, do not ask"). Each one is a choice the slice docs left open or a small change to them. None changes a safety rule's outcome. All rule wording stays DRAFT until the reviewer signs it.

| # | Decision | Why | Revisit when |
|---|---|---|---|
| B-01 | The ingredient explanation table lives in code (`app/reference/ingredient_table.py`), not in the database | It is reviewed text, versioned with the code; no admin screen exists to edit it | An admin screen is planned |
| B-02 | The 12-sign `WarningSign` enum is unchanged. R-DERM-07 ("severe reaction to a product") is a separate `product_reaction` answer, asked only in the reaction report, at a check-in, and in the safety form after a reaction or check-in stop until the next proceed | Keeps the slice 2 form and its tests as they are; the extra question only appears when it matters | The reviewer wants it on every safety form |
| B-03 | Every stop outside the form (reaction, check-in) is stored as a safety assessment with `answers = {"source": ...}` and the rule ids only | One gate, one table: a stop always overrides an earlier proceed, and account deletion covers it | Never |
| B-04 | A waiting reaction safety question closes the gate and blocks deleting that report | A possible warning sign must be answered before anything else (6c) | Never |
| B-05 | Non-assessment rules (clashes, load, balance, sunscreen, unknown, R-CUR-01, R-ALG-01, R-ING-01, R-HQ-01, R-HIST-01, R-ONE-01, R-PATCH-01, R-D1-01) are registered in `domain/rule_registry.py` with message, source and "blocking" flag | One place for the reviewer to read and sign | Never |
| B-06 | Citric acid is not on the exfoliating-acid list | It is mostly a pH adjuster in small amounts; listing it would flag most products. For the reviewer | The reviewer disagrees |
| B-07 | The search filter applies the same routine rules as "choose", also for an empty routine | Found by the integration tests: a drying cleanser was offered to an empty routine and then refused at "choose" (R-BAL-01). Never offer what cannot be chosen | Never |
| B-08 | Two migrations (0005, 0006) for slices 3 to 7 instead of one per slice | The slices were built together; the schema is the same | Never |
| B-09 | The local and test catalogue is a labelled sample (`app/reference/sample_catalogue.py`, `source_url` = `sample://...`). Every sample product says "Sample data" and has no shop link; the routine and result screens show a banner | The real shop could not be inspected while building; tests must never call it | The owner checks the Skinnora page layout (`app/adapters/skinnora.py`, marked DRAFT) and runs `make seed` with `PRODUCT_SOURCE=skinnora` |
| B-10 | Claude calls use `claude-opus-5-5` (`LLM_MODEL`), effort `low`, JSON-schema output, server-side refusal fallback (`fallbacks: "default"`), no SDK retries, 30 s / 30 s / 20 s time-outs. Any failure falls back to code | The jobs are small and checked by code; one call each keeps cost and latency down | Cost or quality measurements say otherwise |
| B-11 | The fake AI can be switched off through a test tool (`POST /api/test-tools/ai-mode`), only on the e2e stack | Journey J8 needs the "AI down" path in the browser | Never |
| B-12 | The profile stays under the safety check on the start screen; routine and history are separate views | Existing e2e journeys expect it there, and every search needs a profile | A UX review |
| B-13 | `scripts/skinwise.ps1` runs the Makefile targets on Windows | `make` is not installed on this machine | Never |
| B-14 | A warning-sign report may still be given its product afterwards. The product guessed before stays stopped and excluded | Stopping one product too many is safe, one too few is not (audit 2026-12-23) | The reviewer disagrees |
| B-15 | If a warning sign cannot be saved, the browser shows the stop screen itself | The advice must never depend on the network | Never |
