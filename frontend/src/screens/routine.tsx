import { Fragment, useCallback, useEffect, useState } from "react";

import {
  describeError,
  itemIngredients,
  getRoutine,
  removeOwnProduct,
  startNext,
  startUsing,
  stopItem,
  type Category,
  type Item,
  type Routine,
} from "../api/client";
import { IngredientList } from "../components/ingredient-list";
import { CATEGORY_LABEL, SEARCHABLE, TIME_LABEL } from "../components/labels";
import { CategoryIcon, StatusLabel } from "../components/product-parts";
import { AddOwnProduct } from "./add-own-product";

/** The bar is full when the shortest patch test (7 to 10 days) is done. */
const PATCH_MIN_DAYS = 7;

type Props = {
  /** Opens a search for a replacement (or a new product of this category). */
  onSearch: (category: Category, replacesItemId: string | null) => void;
  onScratch: () => void;
  onReaction: (itemId: string) => void;
};

/** My routine (feature B) and the products SkinWise started (slices 5a, 6a). */
export function RoutineScreen({ onSearch, onScratch, onReaction }: Props) {
  const [routine, setRoutine] = useState<Routine | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [adding, setAdding] = useState(false);
  const [ingredientsOf, setIngredientsOf] = useState<string | null>(null);
  const [stopping, setStopping] = useState<string | null>(null);

  const load = useCallback(() => {
    getRoutine().then(
      (data) => {
        setRoutine(data);
        setError(null);
      },
      (e: unknown) => setError(describeError(e)),
    );
  }, []);

  useEffect(load, [load]);

  async function act(action: () => Promise<unknown>, done: string): Promise<void> {
    try {
      await action();
      setNotice(done);
      setError(null);
      load();
    } catch (e) {
      setError(describeError(e));
    }
  }

  const loadIngredients = useCallback(() => itemIngredients(ingredientsOf ?? ""), [ingredientsOf]);

  if (!routine) return error ? <p role="alert">{error}</p> : <p>Loading…</p>;

  const active = routine.items.filter((item) => item.status !== "STOPPED");
  const labels = new Map(routine.items.map((item) => [item.id, item.label]));
  const name = (id: string) => labels.get(id) ?? "a product";
  const replacedIds = new Set(routine.items.map((item) => item.replaces_item_id));
  const replaceable = routine.items.filter(
    (item) =>
      item.status === "STOPPED" && SEARCHABLE.includes(item.category) && !replacedIds.has(item.id),
  );
  const waitingPlan = active.find((item) => item.status === "PLANNED")?.plan_id ?? null;

  return (
    <section aria-label="My routine">
      <h2>My routine</h2>
      {routine.sample_catalogue && (
        <p className="banner">
          The product catalogue here is sample data for testing, not real shop records.
        </p>
      )}
      {error && <p role="alert">{error}</p>}
      {notice && <p role="status">{notice}</p>}

      {active.length === 0 && <p>Your routine is empty. Add the products you use now.</p>}
      {active.map((item) => (
        <Fragment key={item.id}>
          <ItemCard
            item={item}
            onIngredients={() => setIngredientsOf(item.id)}
            onRemove={() => void act(() => removeOwnProduct(item.id), "Removed.")}
            onStartUsing={() =>
              void act(() => startUsing(item.id), `You started using ${item.label}.`)
            }
            onStop={() => setStopping(item.id)}
            onReplace={() => onSearch(item.category, item.id)}
            onReaction={() => onReaction(item.id)}
          />
          {stopping === item.id && (
            <section className="panel" aria-label="Stop using">
              <h3>Stop using {item.label}?</h3>
              <div className="actions">
                <button
                  type="button"
                  onClick={() => {
                    void act(
                      () => stopItem(item.id, true),
                      "Stopped. We will not suggest it again.",
                    );
                    setStopping(null);
                  }}
                >
                  Stop: it did not suit me
                </button>
                <button
                  type="button"
                  onClick={() => {
                    void act(() => stopItem(item.id, false), "Stopped.");
                    setStopping(null);
                  }}
                >
                  Stop for another reason
                </button>
                <button type="button" onClick={() => setStopping(null)}>
                  Keep using it
                </button>
              </div>
              <p className="small">If you have a reaction, use “Having a reaction?” instead.</p>
            </section>
          )}
          {ingredientsOf === item.id && (
            <IngredientList load={loadIngredients} onClose={() => setIngredientsOf(null)} />
          )}
        </Fragment>
      ))}

      {waitingPlan && (
        <p>
          <button
            type="button"
            className="primary"
            onClick={() => void act(() => startNext(waitingPlan), "Next product started.")}
          >
            Start the next product of my plan
          </button>
        </p>
      )}

      {replaceable.length > 0 && (
        <>
          <h3>Stopped products</h3>
          <div className="actions">
            {replaceable.map((item) => (
              <button key={item.id} type="button" onClick={() => onSearch(item.category, item.id)}>
                Find another for {item.label}
              </button>
            ))}
          </div>
        </>
      )}

      <h3>Routine check</h3>
      {routine.findings.length === 0 && !routine.is_empty && (
        <p>No problems found between your products.</p>
      )}
      {routine.findings.map((finding) => (
        <div
          key={finding.rule_ids.join() + finding.item_ids.join()}
          className={finding.blocking ? "panel blocking" : "panel"}
        >
          <p>
            <strong>{finding.blocking ? "Do not use these together" : "Check this"}:</strong>{" "}
            {finding.item_ids.map(name).join(", ")}
          </p>
          <ul>
            {finding.messages.map((message) => (
              <li key={message}>{message}</li>
            ))}
          </ul>
          {finding.blocking && (
            <StoppedButtons
              items={active.filter(
                (item) => item.status === "IN_USE" && finding.item_ids.includes(item.id),
              )}
              onStopped={(id) => void act(() => stopItem(id, false), "Stopped.")}
            />
          )}
        </div>
      ))}
      {routine.unknown_item_ids.length > 0 && (
        <p>
          We do not know the full ingredients of {routine.unknown_item_ids.map(name).join(", ")}.
          While you use it, we suggest no product with a strong active ingredient.
        </p>
      )}

      {routine.warnings.length > 0 && (
        <>
          <h3>Ask your doctor or pharmacist</h3>
          {routine.warnings.map((warning) => (
            <div key={warning.item_id} className="panel">
              <p>
                <strong>{warning.label}</strong>
              </p>
              <ul>
                {warning.reasons.map((reason) => (
                  <li key={reason}>{reason}</li>
                ))}
              </ul>
            </div>
          ))}
        </>
      )}
      {routine.warnings_note && <p className="small">{routine.warnings_note}</p>}

      <h3>Find a product</h3>
      <div className="actions">
        {SEARCHABLE.map((category) => (
          <button key={category} type="button" onClick={() => onSearch(category, null)}>
            Find a {CATEGORY_LABEL[category].split(" (")[0].toLowerCase()}
          </button>
        ))}
      </div>
      {routine.offer_scratch && (
        <p>
          <button type="button" onClick={onScratch}>
            Build a whole routine from scratch
          </button>
        </p>
      )}

      <h3>Add a product you use</h3>
      {adding ? (
        <AddOwnProduct
          onAdded={(message) => {
            setAdding(false);
            setNotice(message);
            load();
          }}
          onCancel={() => setAdding(false)}
        />
      ) : (
        <p>
          <button type="button" onClick={() => setAdding(true)}>
            Add a product
          </button>
        </p>
      )}
    </section>
  );
}

/** On a clash: say which of the products is no longer used. It is not excluded. */
function StoppedButtons(props: { items: Item[]; onStopped: (itemId: string) => void }) {
  if (props.items.length === 0) return null;
  return (
    <>
      <div className="actions">
        {props.items.map((item) => (
          <button key={item.id} type="button" onClick={() => props.onStopped(item.id)}>
            I have stopped using {item.label}
          </button>
        ))}
      </div>
      <p className="small">If it was prescribed, ask your doctor first.</p>
    </>
  );
}

type CardProps = {
  item: Item;
  onIngredients: () => void;
  onRemove: () => void;
  onStartUsing: () => void;
  onStop: () => void;
  onReplace: () => void;
  onReaction: () => void;
};

function ItemCard(props: CardProps) {
  const { item } = props;
  const own = item.source === "OWN";
  return (
    <article className="card" aria-label={item.label}>
      <div className="product-head">
        <CategoryIcon category={item.category} />
        <div>
          <h4>{item.label}</h4>
          <p className="small">
            {CATEGORY_LABEL[item.category]} · {TIME_LABEL[item.time_of_day]}
            {!item.ingredients_readable && " · Ingredients unknown"}
          </p>
        </div>
      </div>
      <p>
        <StatusLabel item={item} />
      </p>
      {item.status === "PATCH_TESTING" && (
        <progress
          value={item.patch_done ? PATCH_MIN_DAYS : Math.min(item.patch_day ?? 0, PATCH_MIN_DAYS)}
          max={PATCH_MIN_DAYS}
          aria-label="Patch test progress"
        />
      )}
      {item.status === "PATCH_TESTING" && !item.patch_done && (
        <p className="small">
          Put a coin-sized amount on the inner arm or elbow twice a day. If you see any reaction,
          wash it off and press “Having a reaction?”.
        </p>
      )}
      <div className="actions">
        <button type="button" onClick={props.onIngredients}>
          Ingredients
        </button>
        {item.status === "PATCH_TESTING" && item.patch_done && (
          <button type="button" className="primary" onClick={props.onStartUsing}>
            Start using
          </button>
        )}
        {SEARCHABLE.includes(item.category) && item.status === "IN_USE" && (
          <button type="button" onClick={props.onReplace}>
            Replace
          </button>
        )}
        {own ? (
          <button type="button" onClick={props.onRemove}>
            Remove
          </button>
        ) : (
          <button type="button" onClick={props.onStop}>
            Stop using
          </button>
        )}
        {item.status !== "PLANNED" && (
          <button type="button" className="danger" onClick={props.onReaction}>
            Report a reaction
          </button>
        )}
      </div>
    </article>
  );
}
