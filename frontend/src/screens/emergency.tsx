import type { AssessmentResult } from "../api/client";

type Props = {
  result: AssessmentResult;
  onAnswerAgain: () => void;
};

/** DRAFT wording (D-31): no phone number, because no number is right for every user. */
export function Emergency({ result, onAnswerAgain }: Props) {
  return (
    <section className="stop-box">
      <h2>This could be an emergency</h2>
      <p>Go to the nearest hospital emergency department now. Do not wait.</p>
      <ul>
        {result.findings.map((finding) => (
          <li key={finding.rule_id}>{finding.message}</li>
        ))}
      </ul>
      {!result.saved && <p>We could not save this result, but the advice above still stands.</p>}
      <p>
        <button type="button" onClick={onAnswerAgain}>
          Answer the questions again
        </button>
      </p>
    </section>
  );
}
