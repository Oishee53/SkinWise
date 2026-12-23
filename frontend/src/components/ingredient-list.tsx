import { useEffect, useState } from "react";

import { describeError, type Ingredients } from "../api/client";

type Props = {
  load: () => Promise<Ingredients>;
  onClose: () => void;
};

/** What each ingredient does (slice 4e). Unknown names are never guessed. */
export function IngredientList({ load, onClose }: Props) {
  const [data, setData] = useState<Ingredients | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    load().then(setData, (e: unknown) => setError(describeError(e)));
  }, [load]);

  return (
    <section aria-label="Ingredients" className="panel">
      <h3>Ingredients{data ? `: ${data.label}` : ""}</h3>
      {error && <p role="alert">{error}</p>}
      {!data && !error && <p>Loading…</p>}
      {data && !data.readable && (
        <p>We have no full, readable ingredient list for this product, so it counts as unknown.</p>
      )}
      {data && data.ingredients.length > 0 && (
        <ol>
          {data.ingredients.map((ingredient, index) => (
            <li key={`${ingredient.label_name}-${index}`}>
              <strong>{ingredient.label_name}</strong>
              {ingredient.on_avoid_list && <span className="tag"> On your avoid list</span>}
              {ingredient.tags.map((tag) => (
                <span key={tag} className="tag">
                  {" "}
                  {tag.toLowerCase().replaceAll("_", " ")}
                </span>
              ))}
              <br />
              {ingredient.does}
              {ingredient.risk_note && <> {ingredient.risk_note}</>}
            </li>
          ))}
        </ol>
      )}
      {data && (
        <>
          <p className="small">{data.note}</p>
          <p className="small">
            Look it up yourself:{" "}
            {data.lookup_links.map((link, index) => (
              <span key={link.url}>
                {index > 0 && ", "}
                <a href={link.url} target="_blank" rel="noopener noreferrer">
                  {link.name}
                </a>
              </span>
            ))}
          </p>
        </>
      )}
      <p>
        <button type="button" onClick={onClose}>
          Close ingredients
        </button>
      </p>
    </section>
  );
}
