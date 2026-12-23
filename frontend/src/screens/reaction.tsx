import { useEffect, useState, type FormEvent } from "react";

import {
  answerReactionQuestion,
  correctReaction,
  describeError,
  getReactionForm,
  getRoutine,
  reportReaction,
  type Item,
  type Onset,
  type ReactionForm,
  type ReactionResult,
  type Symptom,
} from "../api/client";
import { StopNotice } from "../components/stop-notice";

type Props = {
  itemId: string | null;
  onDone: () => void;
};

const SYMPTOM_LABEL: Record<Symptom, string> = {
  stinging: "Stinging",
  redness: "Redness",
  itching: "Itching",
  burning: "Burning",
  dryness: "Dryness or peeling",
  breakouts: "Breakouts",
};

const ONSET_LABEL: Record<Onset, string> = {
  minutes: "Within minutes",
  hours: "Within hours",
  days: "After days",
};

/** "Having a reaction?" (slices 6b, 6c). Warning signs come first and always stop. Every report
 * is saved straight away; nothing here is a diagnosis. */
export function ReactionScreen({ itemId, onDone }: Props) {
  const [form, setForm] = useState<ReactionForm | null>(null);
  const [items, setItems] = useState<Item[]>([]);
  const [result, setResult] = useState<ReactionResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");

  useEffect(() => {
    Promise.all([getReactionForm(), getRoutine()]).then(
      ([reactionForm, routine]) => {
        setForm(reactionForm);
        setItems(routine.items.filter((item) => item.status !== "PLANNED"));
      },
      (e: unknown) => setError(describeError(e)),
    );
  }, []);

  async function run(call: () => Promise<ReactionResult>): Promise<void> {
    if (busy) return;
    setBusy(true);
    try {
      setResult(await call());
      setError(null);
    } catch (e) {
      setError(describeError(e));
    } finally {
      setBusy(false);
    }
  }

  const emergencyHelp = (
    <p className="small">
      If you have swelling of the face or lips, trouble breathing or an eye injury, go to the
      nearest hospital emergency department now.
    </p>
  );

  if (!form) {
    return (
      <section aria-label="Having a reaction?">
        <h2>Having a reaction?</h2>
        {emergencyHelp}
        {error ? <p role="alert">{error}</p> : <p>Loading…</p>}
      </section>
    );
  }

  if (result?.stop) {
    return (
      <StopNotice stop={result.stop}>
        <p>
          <button type="button" onClick={onDone}>
            Close
          </button>
        </p>
      </StopNotice>
    );
  }

  const report = result?.report ?? null;

  if (result?.kind === "question" && report) {
    return (
      <section aria-label="Safety question" className="stop-box">
        <h2>One safety question first</h2>
        <p>Do you have any of these right now?</p>
        <ul>
          {report.waiting_signs.map((sign) => (
            <li key={sign.id}>{sign.label}</li>
          ))}
        </ul>
        {error && <p role="alert">{error}</p>}
        <div className="actions">
          <button
            type="button"
            disabled={busy}
            onClick={() => void run(() => answerReactionQuestion(report.id, true))}
          >
            Yes, I have one of these
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => void run(() => answerReactionQuestion(report.id, false))}
          >
            No, none of these
          </button>
        </div>
      </section>
    );
  }

  if (result && report && (result.kind === "recorded" || result.kind === "off_topic")) {
    return (
      <section aria-label="Reaction saved">
        <h2>Saved</h2>
        {result.notice && <p>{result.notice}</p>}
        {result.kind === "recorded" && (
          <>
            <p>We stopped {report.product_label ?? "the product"} and will not suggest it again.</p>
            <h3>What to do now</h3>
            <ul>
              {result.advice.map((line) => (
                <li key={line}>{line}</li>
              ))}
            </ul>
          </>
        )}
        <p className="small">{result.not_a_diagnosis}</p>
        {emergencyHelp}
        <p>
          <button type="button" onClick={onDone}>
            Close
          </button>
        </p>
      </section>
    );
  }

  return (
    <section aria-label="Having a reaction?">
      <h2>Having a reaction?</h2>
      {error && <p role="alert">{error}</p>}
      {result?.notice && <p>{result.notice}</p>}

      {!report && (
        <>
          <h3>Do you have any of these right now?</h3>
          <p className="small">Tap one. We will tell you what to do.</p>
          <div className="actions">
            {form.signs.map((sign) => (
              <button
                key={sign.id}
                type="button"
                className="reaction-button"
                disabled={busy}
                onClick={() =>
                  void run(() => reportReaction({ warning_sign: sign.id, item_id: itemId }))
                }
              >
                {sign.label}
              </button>
            ))}
          </div>

          <h3>None of these? Tell us what happened</h3>
          <form
            onSubmit={(event) => {
              event.preventDefault();
              if (message.trim()) void run(() => reportReaction({ message: message.trim() }));
            }}
          >
            <label>
              In your own words (which product, what you feel, when it started)
              <textarea
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                maxLength={500}
                rows={3}
              />
            </label>
            <button type="submit" disabled={busy || !message.trim()}>
              Send
            </button>
          </form>
        </>
      )}

      <h3>{report ? "Please pick the product and what you feel" : "Or pick from lists"}</h3>
      <PickForm
        form={form}
        items={items}
        itemId={report?.routine_item_id ?? itemId}
        busy={busy}
        onSubmit={(details) =>
          void run(() => (report ? correctReaction(report.id, details) : reportReaction(details)))
        }
      />
      <p className="small">{form.not_a_diagnosis}</p>
      <p>
        <button type="button" onClick={onDone}>
          Cancel
        </button>
      </p>
    </section>
  );
}

type PickProps = {
  form: ReactionForm;
  items: Item[];
  itemId: string | null;
  busy: boolean;
  onSubmit: (details: {
    item_id: string;
    symptoms: Symptom[];
    onset: Onset | null;
    strength: number | null;
    eased_after_washing: boolean | null;
  }) => void;
};

function PickForm({ form, items, itemId, busy, onSubmit }: PickProps) {
  const [item, setItem] = useState(itemId ?? "");
  const [symptoms, setSymptoms] = useState<Symptom[]>([]);
  const [onset, setOnset] = useState<Onset | null>(null);
  const [strength, setStrength] = useState<number | null>(null);
  const [eased, setEased] = useState<boolean | null>(null);
  const [missing, setMissing] = useState(false);

  function submit(event: FormEvent): void {
    event.preventDefault();
    if (!item || symptoms.length === 0) {
      setMissing(true);
      return;
    }
    onSubmit({ item_id: item, symptoms, onset, strength, eased_after_washing: eased });
  }

  return (
    <form onSubmit={submit} noValidate className="panel">
      <label>
        Which product?
        <select value={item} onChange={(e) => setItem(e.target.value)}>
          <option value="">Choose…</option>
          {items.map((option) => (
            <option key={option.id} value={option.id}>
              {option.label}
            </option>
          ))}
        </select>
      </label>
      <fieldset>
        <legend>What do you feel?</legend>
        {form.symptoms.map((symptom) => (
          <label key={symptom}>
            <input
              type="checkbox"
              checked={symptoms.includes(symptom)}
              onChange={() =>
                setSymptoms((now) =>
                  now.includes(symptom) ? now.filter((s) => s !== symptom) : [...now, symptom],
                )
              }
            />{" "}
            {SYMPTOM_LABEL[symptom]}{" "}
          </label>
        ))}
      </fieldset>
      <fieldset>
        <legend>When did it start? (optional)</legend>
        {form.onsets.map((value) => (
          <label key={value}>
            <input
              type="radio"
              name="onset"
              checked={onset === value}
              onChange={() => setOnset(value)}
            />{" "}
            {ONSET_LABEL[value]}{" "}
          </label>
        ))}
      </fieldset>
      <label>
        How strong, 1 (mild) to 5 (very strong)? (optional)
        <select
          value={strength ?? ""}
          onChange={(e) => setStrength(e.target.value ? Number(e.target.value) : null)}
        >
          <option value="">Not sure</option>
          {[1, 2, 3, 4, 5].map((n) => (
            <option key={n} value={n}>
              {n}
            </option>
          ))}
        </select>
      </label>
      <fieldset>
        <legend>Did it ease after washing it off? (optional)</legend>
        <label>
          <input
            type="radio"
            name="eased"
            checked={eased === true}
            onChange={() => setEased(true)}
          />{" "}
          Yes{" "}
        </label>
        <label>
          <input
            type="radio"
            name="eased"
            checked={eased === false}
            onChange={() => setEased(false)}
          />{" "}
          No{" "}
        </label>
      </fieldset>
      {missing && <p role="alert">Choose the product and at least one symptom.</p>}
      <button type="submit" disabled={busy}>
        Save the report
      </button>
    </form>
  );
}
