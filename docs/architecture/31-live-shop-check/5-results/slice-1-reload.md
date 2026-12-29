# Slice 1, automatic reload: results

Built on 2026-12-29, after the [plan](../2-design/01-plan.md).

## What it does

A small container, `reload`, starts with the app. It looks once an hour. When more than half of the shop products are older than 24 hours, it reads the shop again. It only works while Docker and the app run; after a break it catches up at the next start.

| Case | Result |
|---|---|
| No shop products yet | Loaded at the first start, about 5 minutes |
| The shop gives nothing, or something fails | The saved products stay; next try in an hour. The log has only the kind of error |
| A reload stopped halfway | Tried again in an hour |
| Sample products (`PRODUCT_SOURCE=fake`), tests | The container only waits |

See what it did: `docker compose logs reload`. By hand is still possible: `docker compose exec api python -m app.seed`.

## The first real reload

236 products in 5 minutes 7 seconds. 4 pages were left out (not a listed Korean brand) and 7 have no full ingredient list, so they are never suggested. The database now has 239 shop products: 3 from 24 December were not in this reading and expire by themselves. Three products were compared with the shop: name, price and stock were the same. A restart did not read the shop again.

## Tests (in Docker)

| Check | Result |
|---|---|
| Lint, format, types | Passed |
| Backend unit tests | 990 passed |
| Backend integration tests | 273 passed |
| Web lint, build, tests (139) and API types | Passed |
| Browser journeys | 31 passed |

Not tested: a reload while the shop is really down. It is covered with a scripted shop.

## Files

New: `backend/app/reload.py`, `tests/unit/test_reload_due.py`, `tests/integration/test_reload.py`. Changed: `compose.yaml`, `compose.e2e.yaml`, `backend/app/seed.py` (two functions the reload shares), `product_repository.py`. No database change.
