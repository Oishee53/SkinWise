# Slice 4a: Product data

Needs feature A and slice 3a (D-25: slice 3b comes later). Product data rules are in [02-system-architecture.md](../../02-system-architecture.md) (Product data); failures in [06-reliability-and-scalability.md](../../06-reliability-and-scalability.md); decisions D-10, D-19, D-28.

## Step 0: look at the real site first (before any parser code)

By hand, politely, a handful of pages: `robots.txt`, the category pages, one product page per category. Write `5-results/skinnora-notes.md` with: which category pages map to cleanser, moisturiser, sunscreen and targeted; how the labelled full-ingredient section looks; where price and stock are; the brands that are Korean. **You approve the category map and the Korean brand list** before the parser is written. Also save small hand-made sample pages in the same shape for the tests.

## Behaviour

1. `make seed` is **the only way products are fetched** (D-28). It reads the category pages, then up to 60 product pages per category, then every stored product not among them, and stores the results. Run it at least once a week and the day before a demo.
2. Fetching is polite: honest user agent `SkinWisePrototype/0.1`, at most 1 request per second, `robots.txt` obeyed, no search or filter query strings.
3. Only `https` to exactly `skinnora.com` or `www.skinnora.com`, no credentials, no other port; every redirect hop is checked; 2 MB and 10 seconds at most per page; no user-supplied addresses.
4. Only products from the reviewed list of Korean brands are stored. Other brands are dropped.
5. Stored: name, brand, category, price, stock, readable ingredient text and parsed names, link, times fetched. No images or marketing text. Name capped at 150 characters, HTML and control characters removed.
6. A product's ingredient list is **readable** only if it comes from the labelled full-ingredient section, there is exactly one such section, it has at least 5 names and no "..." or "etc.". Otherwise the product is stored without a parsed list.
7. Age limits: price and stock may be used for 7 days after fetching, with an "as of" date; the ingredient list for 30 days, with a "checked on" date. Older is excluded.
8. A changed list is treated as new; a vanished list excludes the product; a page that does not look like a product page (block, maintenance) never overwrites a stored record.
9. With `PRODUCT_SOURCE=fake`, `make seed` loads fixture products dated now and uses no network.
10. This slice creates the products table. The visible result is the `make seed` report (products per category). Searching by name comes in slice 3b.

## Files it may touch

```
backend/alembic/versions/ (products table from the domain model)
backend/app/domain/korean_brands.py       the reviewed brand list
backend/app/domain/url_guard.py           address checks (pure)
backend/app/domain/product_freshness.py   age rules with the clock as an input
backend/app/adapters/skinnora_fetcher.py  polite fetching
backend/app/adapters/skinnora_parser.py   page to product
backend/app/adapters/fake_product_source.py  backend/tests/fixtures/skinnora/ (hand-made pages)
backend/app/adapters/db/product_repository.py
backend/app/services/catalogue_service.py   fill, refresh and read products
backend/app/seed.py  Makefile (seed target)
backend/tests/unit/test_url_guard.py  test_product_freshness.py  test_korean_brands.py  test_skinnora_parser.py
backend/tests/integration/test_catalogue_service.py
docs/architecture/23-find-products/5-results/skinnora-notes.md  slice-4a.md
```

## Tests first (errors first)

| # | Test | Kind |
|---|---|---|
| 1 | Another host, `http`, a port, credentials, a lookalike such as `skinnora.com.evil.test`, and a redirect to another host are all refused | unit and integration |
| 2 | A page over 2 MB, or slower than 10 seconds, is refused | integration |
| 3 | A block or maintenance page never overwrites a stored product | integration |
| 4 | A layout change (no ingredient section) gives "no ingredients"; the product is excluded and never gets a guessed list | unit |
| 5 | A second ingredient section, fewer than 5 names, "..." or "etc." is not readable | unit |
| 6 | Missing price or stock is stored as unknown, not zero | unit |
| 7 | A non-Korean brand is never stored | unit |
| 8 | A product name containing a script tag or "ignore your instructions" is stored as plain, capped text | unit |
| 9 | Each age limit on both sides: 6 days 23 h and 7 days; 29 days and 30 days | unit |
| 10 | A vanished list excludes the product; a changed list is treated as new | integration |
| 11 | No more than 1 request per second (the clock is an input); `robots.txt` disallow is respected; the user agent is sent | integration |
| 12 | At most 60 product pages per category from the category pages; a failed page does not stop the run; more than half failing ends the command with an error | integration |
| 13 | With the fake source no network call is made | integration |
| 14 | A seeded product can be read back by id and by its link | integration |
| 15 | Running the seed again refreshes a stored product that is no longer on the category pages | integration |

## Done checklist

- [ ] Step 0 notes written and the category map and brand list approved by you.
- [ ] Tests 1 to 15 red first, then green; output pasted in `5-results/slice-4a.md`.
- [ ] `make seed` run once against the real site (this is the only real fetch): counts of products per category, and **five** ingredient lists checked by hand against the live pages.
- [ ] No test uses the real site; the account-deletion test needs no change (products are shared data).
- [ ] `make test` passes; lint and types clean.
- [ ] Docs updated; report written.

## Not in this slice

Search, filters, the AI, ingredient explanations, anything the user sees.
