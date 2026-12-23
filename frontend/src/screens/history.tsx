import { useCallback, useEffect, useState } from "react";

import {
  deleteCheckinDetails,
  deleteReaction,
  describeError,
  getHistory,
  type History,
  type Symptom,
} from "../api/client";
import { SYMPTOM_LABEL, formatDate } from "../components/labels";
import { CategoryIcon, StatusLabel } from "../components/product-parts";

const REASON: Record<History["exclusions"][number]["reason"], string> = {
  USER_CHOSE: "You asked us not to suggest it",
  STOPPED: "It did not suit you",
  RED_FLAG: "A warning sign after using it",
};

/** Products, reaction reports, products we no longer suggest, and check-ins. */
export function HistoryScreen() {
  const [history, setHistory] = useState<History | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    getHistory().then(setHistory, (e: unknown) => setError(describeError(e)));
  }, []);

  useEffect(load, [load]);

  async function remove(action: () => Promise<void>): Promise<void> {
    try {
      await action();
      setError(null);
      load();
    } catch (e) {
      setError(describeError(e));
    }
  }

  if (!history) return error ? <p role="alert">{error}</p> : <p>Loading…</p>;

  return (
    <section aria-label="History">
      <h2>History</h2>
      {error && <p role="alert">{error}</p>}

      <h3>Reaction reports</h3>
      {history.reports.length === 0 && <p>None.</p>}
      {history.reports.map((report) => (
        <article key={report.id} className="card">
          <p>
            <strong>{formatDate(report.created_at)}</strong>
            {report.product_label && ` · ${report.product_label}`}
            {report.red_flag && " · Warning sign"}
            {report.question_waiting && " · Safety question waiting"}
          </p>
          {report.message && <p>“{report.message}”</p>}
          {report.symptoms.length > 0 && (
            <p className="small">
              {report.symptoms.map((s) => SYMPTOM_LABEL[s as Symptom] ?? s).join(", ")}
            </p>
          )}
          <button
            type="button"
            className="danger"
            onClick={() => void remove(() => deleteReaction(report.id))}
          >
            Delete this report
          </button>
          {report.red_flag && (
            <p className="small">
              After a warning sign, the product stays off our suggestions even if you delete it.
            </p>
          )}
        </article>
      ))}

      <h3>Products we no longer suggest</h3>
      {history.exclusions.length === 0 && <p>None.</p>}
      <ul className="rows">
        {history.exclusions.map((exclusion) => (
          <li key={exclusion.id}>
            <strong>{exclusion.label}</strong>
            <span className="small">
              {REASON[exclusion.reason]} · {formatDate(exclusion.created_at)}
            </span>
          </li>
        ))}
      </ul>

      <h3>Check-ins</h3>
      {history.checkins.length === 0 && <p>None.</p>}
      <ul className="rows">
        {history.checkins.map((checkin) => (
          <li key={checkin.id}>
            <strong>{checkin.label}</strong>
            <span className="small">
              {checkin.answer?.replaceAll("_", " ")} · {formatDate(checkin.answered_at)}
            </span>
            {checkin.has_details && (
              <button
                type="button"
                className="danger"
                onClick={() => void remove(() => deleteCheckinDetails(checkin.id))}
              >
                Delete my note
              </button>
            )}
          </li>
        ))}
      </ul>

      <h3>All products</h3>
      {history.items.length === 0 && <p>None.</p>}
      <ul className="rows">
        {history.items.map((item) => (
          <li key={item.id}>
            <CategoryIcon category={item.category} />
            <strong>{item.label}</strong>
            <StatusLabel item={item} />
          </li>
        ))}
      </ul>
    </section>
  );
}
