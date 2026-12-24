import { ApiError, describeError } from "../api/client";

export type Failure = ApiError | string;

export type Exits = {
  /** The gate is closed: send the user to the safety check. */
  onSafetyCheck: () => void;
  /** A safety question about a reaction is waiting: open it. */
  onQuestion: () => void;
  /** Searches need a skin profile: open it. */
  onProfile: () => void;
};

/** What went wrong, and the button that solves it when there is one. */
export function Problem({
  error,
  onSafetyCheck,
  onQuestion,
  onProfile,
}: Exits & { error: Failure | null }) {
  if (error === null) return null;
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

  return (
    <>
      <p role="alert">{typeof error === "string" ? error : describeError(error)}</p>
      {wayOut}
    </>
  );
}
