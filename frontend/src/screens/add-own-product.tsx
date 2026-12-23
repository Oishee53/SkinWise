import { useState, type FormEvent } from "react";

import {
  addOwnProduct,
  describeError,
  findProducts,
  type Category,
  type Product,
  type TimeOfDay,
} from "../api/client";
import { CATEGORY_LABEL, TIME_LABEL } from "../components/labels";

type Props = {
  onAdded: (message: string) => void;
  onCancel: () => void;
};

const CATEGORIES = Object.keys(CATEGORY_LABEL) as Category[];
const TIMES = Object.keys(TIME_LABEL) as TimeOfDay[];

/** Add a product the user already uses: from the catalogue, or typed with its label list. */
export function AddOwnProduct({ onAdded, onCancel }: Props) {
  const [category, setCategory] = useState<Category>("CLEANSER");
  const [time, setTime] = useState<TimeOfDay>("BOTH");
  const [query, setQuery] = useState("");
  const [found, setFound] = useState<Product[] | null>(null);
  const [picked, setPicked] = useState<Product | null>(null);
  const [name, setName] = useState("");
  const [list, setList] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function search(): Promise<void> {
    if (query.trim().length < 2) {
      setError("Type at least 2 letters.");
      return;
    }
    try {
      setFound(await findProducts(query.trim()));
      setError(null);
    } catch (e) {
      setError(describeError(e));
    }
  }

  async function submit(event: FormEvent): Promise<void> {
    event.preventDefault();
    if (busy) return;
    if (!picked && !name.trim()) {
      setError("Pick a product from the search, or type its name.");
      return;
    }
    setBusy(true);
    try {
      const result = await addOwnProduct({
        category,
        time_of_day: time,
        product_id: picked?.id ?? null,
        name: picked ? null : name.trim(),
        ingredient_text: picked ? null : list.trim() || null,
      });
      onAdded(result.list_notice ? `Added. ${result.list_notice}` : "Added.");
    } catch (e) {
      setError(describeError(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="panel" onSubmit={(event) => void submit(event)} noValidate>
      <label>
        Kind of product
        <select value={category} onChange={(e) => setCategory(e.target.value as Category)}>
          {CATEGORIES.map((value) => (
            <option key={value} value={value}>
              {CATEGORY_LABEL[value]}
            </option>
          ))}
        </select>
      </label>
      <label>
        When do you use it?
        <select value={time} onChange={(e) => setTime(e.target.value as TimeOfDay)}>
          {TIMES.map((value) => (
            <option key={value} value={value}>
              {TIME_LABEL[value]}
            </option>
          ))}
        </select>
      </label>

      <fieldset>
        <legend>Find it in our catalogue</legend>
        <label>
          Product name
          <input value={query} onChange={(e) => setQuery(e.target.value)} maxLength={100} />
        </label>
        <button type="button" onClick={() => void search()}>
          Search
        </button>
        {found && found.length === 0 && <p>Not found. Type its name and ingredients below.</p>}
        {found &&
          found.map((product) => (
            <label key={product.id}>
              <input
                type="radio"
                name="picked"
                checked={picked?.id === product.id}
                onChange={() => setPicked(product)}
              />{" "}
              {product.name}
              {product.sample && " (sample data)"}{" "}
            </label>
          ))}
        {picked && (
          <p>
            <button type="button" onClick={() => setPicked(null)}>
              Clear the choice
            </button>
          </p>
        )}
      </fieldset>

      {!picked && (
        <fieldset>
          <legend>Or type it</legend>
          <label>
            Name
            <input value={name} onChange={(e) => setName(e.target.value)} maxLength={100} />
          </label>
          <label>
            Ingredients, copied from the label (optional)
            <textarea
              value={list}
              onChange={(e) => setList(e.target.value)}
              maxLength={3000}
              rows={4}
            />
          </label>
          <p className="small">
            Without a full list we treat the product as unknown and suggest nothing strong with it.
          </p>
        </fieldset>
      )}

      {error && <p role="alert">{error}</p>}
      <div className="actions">
        <button type="submit" disabled={busy}>
          {busy ? "Adding…" : "Add to my routine"}
        </button>
        <button type="button" onClick={onCancel}>
          Cancel
        </button>
      </div>
    </form>
  );
}
