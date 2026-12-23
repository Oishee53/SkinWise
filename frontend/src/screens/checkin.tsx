import { useEffect, useState } from "react";

import {
  answerCheckin,
  describeError,
  getReactionForm,
  type Category,
  type CheckinAnswer,
  type CheckinResult,
  type DueCheckin,
  type ReactionForm,
  type Sign,
} from "../api/client";
import { SEARCHABLE } from "../components/labels";
import { SignButtons } from "../components/sign-buttons";
import { StopNotice, localStop } from "../components/stop-notice";

type Props = {
  checkin: DueCheckin;
  onOpenReaction: (itemId: string) => void;
  onFindAnother: (category: Category, itemId: string) => void;
  onDone: () => void;
};

const ANSWERS: { value: CheckinAnswer; label: string }[] = [
  { value: "working_well", label: "It is working well" },
  { value: "no_change", label: "No change yet" },
  { value: "irritation", label: "It irritates my skin" },
  { value: "stopped", label: "I stopped using it" },
];

/** A check-in (slice 7a): the warning-sign question first, then how it is going. */
export function CheckinScreen({ checkin, onOpenReaction, onFindAnother, onDone }: Props) {
  const [form, setForm] = useState<ReactionForm | null>(null);
  const [signsCleared, setSignsCleared] = useState(false);
  const [note, setNote] = useState("");
  const [result, setResult] = useState<CheckinResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [unsavedSign, setUnsavedSign] = useState<Sign | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    getReactionForm().then(setForm, (e: unknown) => setError(describeError(e)));
  }, []);

  async function send(input: { answer: CheckinAnswer } | { sign: Sign }): Promise<void> {
    if (busy) return;
    setBusy(true);
    try {
      const trimmed = note.trim();
      const body = "sign" in input ? { warning_sign: input.sign.id } : input;
      setResult(await answerCheckin(checkin.id, trimmed ? { ...body, note: trimmed } : body));
    } catch (e) {
      if ("sign" in input) setUnsavedSign(input.sign);
      setError(describeError(e));
    } finally {
      setBusy(false);
    }
  }

  const stop = result?.stop ?? (unsavedSign && localStop([unsavedSign]));
  if (stop) {
    return (
      <StopNotice
        stop={stop}
        // R-DERM-05 ("see a dermatologist") leaves the product in use.
        stoppedLabel={result?.step === "find_another" ? checkin.item.label : null}
        unsaved={!result}
      >
        <button type="button" onClick={onDone}>
          Close
        </button>
      </StopNotice>
    );
  }

  if (result) {
    return (
      <section aria-label="Check-in saved" className="card">
        <h2>Thank you</h2>
        <p>{result.message}</p>
        <div className="actions">
          {result.step === "open_reaction" && (
            <button type="button" onClick={() => onOpenReaction(checkin.item.id)}>
              Tell us what happened
            </button>
          )}
          {result.step === "find_another" && SEARCHABLE.includes(checkin.item.category) && (
            <button
              type="button"
              onClick={() => onFindAnother(checkin.item.category, checkin.item.id)}
            >
              Find another product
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
          {!form && !error && <p>Loading…</p>}
          {!form && error && (
            <p>
              We cannot show the safety question right now. If you have swelling of the face or
              lips, trouble breathing or an eye injury, go to the nearest hospital emergency
              department now.
            </p>
          )}
          {form && (
            <SignButtons signs={form.signs} busy={busy} onPick={(sign) => void send({ sign })} />
          )}
          {form && (
            <p>
              <button type="button" onClick={() => setSignsCleared(true)}>
                None of these
              </button>
            </p>
          )}
        </>
      ) : (
        <>
          <div className="stack">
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
            A note for yourself (optional). It is saved, and you can delete it in History.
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
