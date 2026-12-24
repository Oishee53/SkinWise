import { useEffect, useRef, useState } from "react";

import {
  ApiError,
  describeError,
  replaceSearch,
  scratchSearch,
  type Category,
  type Search,
} from "../api/client";
import { CATEGORY_LABEL } from "../components/labels";
import { Problem, type Exits, type Failure } from "../components/problem";
import { SearchResults } from "../components/search-results";

export type SearchRequest =
  { mode: "REPLACE"; category: Category; replacesItemId: string | null } | { mode: "SCRATCH" };

type Props = Exits & {
  request: SearchRequest;
  onStarted: () => void;
};

/** Search results (feature C). The order and every filter come from fixed code. */
export function Results({ request, onStarted, ...exits }: Props) {
  const [search, setSearch] = useState<Search | null>(null);
  const [error, setError] = useState<Failure | null>(null);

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

  const title =
    request.mode === "SCRATCH"
      ? "A routine from scratch"
      : `${CATEGORY_LABEL[request.category]}: suggestions`;

  if (!search && !error) return <p>Searching…</p>;

  return (
    <section aria-label={title}>
      <h2>{title}</h2>
      <Problem error={error} {...exits} />
      {search && <SearchResults search={search} onStarted={onStarted} {...exits} />}
    </section>
  );
}
