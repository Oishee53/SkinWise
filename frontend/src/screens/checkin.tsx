import { useEffect, useState } from "react";

import {
  answerCheckin,
  describeError,
  getReactionForm,
  type CheckinAnswer,
  type CheckinResult,
  type DueCheckin,
  type ReactionForm,
} from "../api/client";
import { StopNotice } from "../components/stop-notice";

type Props = {
  checkin: DueCheckin;
  onOpenReaction: (itemId: string) => void;
  onDone: () => void;
};

const ANSWERS: { value: CheckinAnswer; label: string }[] = [
  { value: "working_well", label: "It is working well" },
  { value: "no_change", label: "No change yet" },
  { value: "irritation", label: "It irritates my skin" },
  { value: "stopped", label: "I stopped using it" },
];

/** A check-in (slice 7a): the warning-sign question first, then how it is going. */
export function CheckinScreen({ checkin, onOpenReaction, onDone }: Props) {
  const [form, setForm] = useState<ReactionForm | null>(null);
  const [signsCleared, setSignsCleared] = useState(false);
  const [note, setNote] = useState("");
  const [result, setResult] = useState<CheckinResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    getReactionForm().then(setForm, (e: unknown) => setError(describeError(e)));
  }, []);

  async function send(input: { warning_sign?: string; answer?: CheckinAnswer }): Promise<void> {
    if (busy) return;
    setBusy(true);
    try {
      const trimmed = note.trim();
      setResult(await answerCheckin(checkin.id, trimmed ? { ...input, note: trimmed } : input));
    } catch (e) {
      setError(describeError(e));
    } finally {
      setBusy(false);
    }
  }

  if (result?.stop) {
    return (
      <StopNotice stop={result.stop}>
        <button type="button" onClick={onDone}>
          Close
        </button>
      </StopNotice>
    );
  }

  if (result) {
    return (
      <section aria-label="Check-in saved">
        <h2>Thank you</h2>
        <p>{result.message}</p>
        <div className="actions">
          {result.step === "open_reaction" && (
            <button type="button" onClick={() => onOpenReaction(checkin.item.id)}>
              Tell us what happened
            </button>
          )}
          <button type="button" onClick={onDone}>
            Close
          </button>
        </div>
      </section>
    );
  }

  return (
    <section aria-label="Check-in">
      <h2>How is {checkin.item.label} going?</h2>
      {error && <p role="alert">{error}</p>}
      {!signsCleared ? (
        <>
          <h3>First: do you have any of these right now?</h3>
          {!form && <p>Loading…</p>}
          <div className="actions">
            {form?.signs.map((sign) => (
              <button
                key={sign.id}
                type="button"
                className="reaction-button"
                disabled={busy}
                onClick={() => void send({ warning_sign: sign.id })}
              >
                {sign.label}
              </button>
            ))}
          </div>
          <p>
            <button type="button" onClick={() => setSignsCleared(true)}>
              None of these
            </button>
          </p>
        </>
      ) : (
        <>
          <div className="actions">
            {ANSWERS.map((answer) => (
              <button
                key={answer.value}
                type="button"
                disabled={busy}
                onClick={() => void send({ answer: answer.value })}
              >
                {answer.label}
              </button>
            ))}
          </div>
          <label>
            A note for yourself (optional, you can delete it later)
            <textarea
              value={note}
              onChange={(e) => setNote(e.target.value)}
              maxLength={300}
              rows={2}
            />
          </label>
        </>
      )}
      <p>
        <button type="button" onClick={onDone}>
          Later
        </button>
      </p>
    </section>
  );
}
