import type { Recommendation } from "../api/client";
import { EVIDENCE_LABEL, NEED_LABEL } from "./labels";

/** Which ingredient helps with which concern, and how the product fits next to the others.
 *  Everything here comes from fixed code and our ingredient knowledge base, not from the AI. */
export function WhyItFits({ rec }: { rec: Recommendation }) {
  if (rec.matches.length === 0 && !rec.compatibility) return null;
  return (
    <div className="why small">
      {rec.matches.length > 0 && (
        <ul aria-label="Why it fits you">
          {rec.matches.map((match) => (
            <li key={match.need + match.ingredient}>
              <strong>{NEED_LABEL[match.need] ?? match.need}</strong>: {match.ingredient} (
              <a href={match.source} target="_blank" rel="noopener noreferrer">
                {EVIDENCE_LABEL[match.evidence]}
              </a>
              {match.low_amount && ", low in the list, so probably little of it"})
            </li>
          ))}
        </ul>
      )}
      {rec.compatibility && <p>{rec.compatibility}</p>}
    </div>
  );
}
