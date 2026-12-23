import { useCallback, useEffect, useState } from "react";

import {
  ApiError,
  chooseProduct,
  describeError,
  excludeProduct,
  productIngredients,
  replaceSearch,
  scratchSearch,
  startPlan,
  type Category,
  type Search,
} from "../api/client";
import { IngredientList } from "../components/ingredient-list";
import { CATEGORY_LABEL, TIME_LABEL } from "../components/labels";
import { ProductCard } from "../components/product-card";

export type SearchRequest =
  { mode: "REPLACE"; category: Category; replacesItemId: string | null } | { mode: "SCRATCH" };

type Props = {
  request: SearchRequest;
  /** The gate is closed: send the user to the safety check. */
  onSafetyCheck: () => void;
  onStarted: () => void;
};

/** Search results (feature C). The order and every filter come from fixed code. */
export function Results({ request, onSafetyCheck, onStarted }: Props) {
  const [search, setSearch] = useState<Search | null>(null);
  const [error, setError] = useState<ApiError | string | null>(null);
  const [hidden, setHidden] = useState<string[]>([]);
  const [ingredientsOf, setIngredientsOf] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const run =
      request.mode === "SCRATCH"
        ? scratchSearch()
        : replaceSearch(request.category, request.replacesItemId);
    run.then(setSearch, (e: unknown) => setError(e instanceof ApiError ? e : describeError(e)));
  }, [request]);

  const loadIngredients = useCallback(
    () => productIngredients(ingredientsOf ?? ""),
    [ingredientsOf],
  );

  async function act(action: () => Promise<unknown>): Promise<void> {
    if (busy) return;
    setBusy(true);
    try {
      await action();
      onStarted();
    } catch (e) {
      setError(e instanceof ApiError ? e : describeError(e));
    } finally {
      setBusy(false);
    }
  }

  const title =
    request.mode === "SCRATCH"
      ? "A routine from scratch"
      : `${CATEGORY_LABEL[request.category]}: suggestions`;

  if (error && !search) {
    const gate =
      error instanceof ApiError && error.status === 403 && error.body.code.includes("safety");
    return (
      <section aria-label={title}>
        <h2>{title}</h2>
        <p role="alert">{typeof error === "string" ? error : describeError(error)}</p>
        {gate && (
          <button type="button" onClick={onSafetyCheck}>
            Answer the safety questions
          </button>
        )}
      </section>
    );
  }
  if (!search) return <p>Searching…</p>;

  const recs = search.recommendations.filter((rec) => !hidden.includes(rec.product.id));

  return (
    <section aria-label={title}>
      <h2>{title}</h2>
      {search.banners.map((banner) => (
        <p key={banner} className="banner">
          {banner}
        </p>
      ))}
      {recs.some((rec) => rec.product.sample) && (
        <p className="banner">These products are sample data for testing, not real shop records.</p>
      )}
      {error && <p role="alert">{typeof error === "string" ? error : describeError(error)}</p>}
      {search.failure_reason && <p>{search.failure_reason}</p>}
      {search.compose_reason && (
        <p>
          {search.compose_reason} <span className="small">(explained by AI)</span>
        </p>
      )}

      {recs.map((rec) => (
        <ProductCard key={rec.id} rec={rec}>
          {search.mode === "SCRATCH" && rec.time_of_day && (
            <p className="small">
              {CATEGORY_LABEL[rec.category]} · {TIME_LABEL[rec.time_of_day]}
            </p>
          )}
          <div className="actions">
            <button type="button" onClick={() => setIngredientsOf(rec.product.id)}>
              Ingredients
            </button>
            {search.mode === "REPLACE" && (
              <>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void act(() => chooseProduct(rec.id))}
                >
                  Choose and start the patch test
                </button>
                <button
                  type="button"
                  onClick={() =>
                    void excludeProduct(rec.product.id).then(
                      () => setHidden((now) => [...now, rec.product.id]),
                      (e: unknown) => setError(describeError(e)),
                    )
                  }
                >
                  Don't suggest this again
                </button>
              </>
            )}
          </div>
        </ProductCard>
      ))}

      {Object.entries(search.empty_slots).map(([category, reason]) => (
        <p key={category}>
          {CATEGORY_LABEL[category as Category] ?? category}: {reason}
        </p>
      ))}

      {search.mode === "SCRATCH" && recs.length > 0 && (
        <>
          <p>
            We start one product at a time. Each gets a 7 to 10 day patch test, and the next one
            unlocks after the first check-in of the one before.
          </p>
          <button
            type="button"
            disabled={busy}
            onClick={() => void act(() => startPlan(search.id))}
          >
            Start this routine
          </button>
        </>
      )}

      {ingredientsOf && (
        <IngredientList load={loadIngredients} onClose={() => setIngredientsOf(null)} />
      )}
    </section>
  );
}
