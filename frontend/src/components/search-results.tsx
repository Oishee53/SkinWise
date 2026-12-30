import { Fragment, useCallback, useState } from "react";

import {
  ApiError,
  chooseProduct,
  describeError,
  excludeProduct,
  productIngredients,
  startPlan,
  type Category,
  type Search,
} from "../api/client";
import { IngredientList } from "./ingredient-list";
import { CATEGORY_LABEL, TIME_LABEL } from "./labels";
import { Problem, type Exits, type Failure } from "./problem";
import { ProductCard } from "./product-card";

type Props = Exits & {
  search: Search;
  onStarted: () => void;
};

/** The products of one search, with their buttons. Used by the search and by "Ask SkinWise". */
export function SearchResults({ search, onStarted, ...exits }: Props) {
  const [error, setError] = useState<Failure | null>(null);
  const [hidden, setHidden] = useState<string[]>([]);
  const [ingredientsOf, setIngredientsOf] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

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

  const recs = search.recommendations.filter((rec) => !hidden.includes(rec.product.id));

  return (
    <>
      {search.banners.map((banner) => (
        <p key={banner} className="banner">
          {banner}
        </p>
      ))}
      {recs.some((rec) => rec.product.sample) && (
        <p className="banner">These products are sample data for testing, not real shop records.</p>
      )}
      <Problem error={error} {...exits} />
      {search.failure_reason && <p>{search.failure_reason}</p>}
      {search.compose_reason && (
        <p>
          {search.compose_reason} <span className="small">(explained by AI)</span>
        </p>
      )}

      {recs.map((rec) => (
        <Fragment key={rec.id}>
          <ProductCard rec={rec}>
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
                  {!search.expired && (
                    <button
                      type="button"
                      className="primary"
                      disabled={busy}
                      onClick={() => void act(() => chooseProduct(rec.id))}
                    >
                      Choose and start the patch test
                    </button>
                  )}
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
          {ingredientsOf === rec.product.id && (
            <IngredientList load={loadIngredients} onClose={() => setIngredientsOf(null)} />
          )}
        </Fragment>
      ))}

      {Object.entries(search.empty_slots).map(([category, reason]) => (
        <p key={category}>
          {CATEGORY_LABEL[category as Category] ?? category}: {reason}
        </p>
      ))}

      {search.agent_steps.length > 0 && (
        <details className="did small">
          <summary>How the agents chose</summary>
          <ol>
            {search.agent_steps.map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ol>
        </details>
      )}

      {search.mode === "SCRATCH" && recs.length > 0 && !search.expired && (
        <>
          <p>
            Stop your current products as you start the new ones. If a doctor prescribed one of
            them, ask your doctor first.
          </p>
          <p>
            We start one product at a time. Each gets a 7 to 10 day patch test, and the next one
            unlocks after the first check-in of the one before.
          </p>
          <button
            type="button"
            className="primary"
            disabled={busy}
            onClick={() => void act(() => startPlan(search.id))}
          >
            Start this routine
          </button>
        </>
      )}
    </>
  );
}
