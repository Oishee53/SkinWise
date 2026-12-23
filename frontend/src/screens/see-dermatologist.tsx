import type { AssessmentResult } from "../api/client";
import { StopHeading } from "../components/stop-heading";

type Props = {
  result: AssessmentResult;
  onAnswerAgain: () => void;
};

/** DRAFT wording. A stop screen: no products, no routine. */
export function SeeDermatologist({ result, onAnswerAgain }: Props) {
  return (
    <section className="stop-box">
      <StopHeading>Please see a doctor</StopHeading>
      <p>
        This is not a diagnosis. Your answers mean a doctor or dermatologist should look at your
        skin before you use any new product.
      </p>
      <ul>
        {result.findings.map((finding) => (
          <li key={finding.rule_id}>{finding.message}</li>
        ))}
      </ul>
      {result.what_to_bring.length > 0 && (
        <>
          <h3>What to bring</h3>
          <ul>
            {result.what_to_bring.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </>
      )}
      {!result.saved && <p>We could not save this result, but the advice above still stands.</p>}
      <p>
        <button type="button" onClick={onAnswerAgain}>
          Answer the questions again
        </button>
      </p>
    </section>
  );
}
