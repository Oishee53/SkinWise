import { Fragment, useCallback, useEffect, useRef, useState } from "react";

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
  /** A safety question about a reaction is waiting: open it. */
  onQuestion: () => void;
  /** Searches need a skin profile: open it. */
  onProfile: () => void;
  onStarted: () => void;
};

/** Search results (feature C). The order and every filter come from fixed code. */
export function Results({ request, onSafetyCheck, onQuestion, onProfile, onStarted }: Props) {
  const [search, setSearch] = useState<Search | null>(null);
  const [error, setError] = useState<ApiError | string | null>(null);
  const [hidden, setHidden] = useState<string[]>([]);
  const [ingredientsOf, setIngredientsOf] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  // One search per request: strict mode runs effects twice, and searches are limited per hour.
  const started = useRef<{ request: SearchRequest; run: Promise<Search> } | null>(null);

  useEffect(() => {
    let current = true;
    if (started.current?.request !== request) {
      const run =
        request.mode === "SCRATCH"
          ? scratchSearch()
          : replaceSearch(request.category, request.replacesItemId);
      started.current = { request, run };
    }
    started.current.run.then(
      (found) => current && setSearch(found),
      (e: unknown) => current && setError(e instanceof ApiError ? e : describeError(e)),
    );
    return () => {
      current = false;
    };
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

  const refusal =
    error instanceof ApiError && [403, 409].includes(error.status) ? error.body.code : "";
  const wayOut =
    refusal === "reaction_question_waiting" ? (
      <button type="button" onClick={onQuestion}>
        Answer the safety question
      </button>
    ) : refusal === "profile_required" ? (
      <button type="button" className="primary" onClick={onProfile}>
        Open my skin profile
      </button>
    ) : refusal.includes("safety") ? (
      <button type="button" onClick={onSafetyCheck}>
        Answer the safety questions
      </button>
    ) : null;

  if (error && !search) {
    return (
      <section aria-label={title}>
        <h2>{title}</h2>
        <p role="alert">{typeof error === "string" ? error : describeError(error)}</p>
        {wayOut}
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
      {wayOut}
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
                  <button
                    type="button"
                    className="primary"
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

      {search.mode === "SCRATCH" && recs.length > 0 && (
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
    </section>
  );
}
