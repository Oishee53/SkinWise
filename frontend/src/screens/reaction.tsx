import { useEffect, useState, type FormEvent } from "react";

import {
  answerReactionQuestion,
  correctReaction,
  deleteReaction,
  describeError,
  getReactionForm,
  getRoutine,
  reportReaction,
  type Category,
  type Item,
  type Onset,
  type ReactionForm,
  type ReactionResult,
  type Report,
  type Sign,
  type Symptom,
} from "../api/client";
import { SEARCHABLE, SYMPTOM_LABEL } from "../components/labels";
import { SignButtons } from "../components/sign-buttons";
import { StopNotice, localStop } from "../components/stop-notice";

type Props = {
  itemId: string | null;
  /** A saved report whose safety question was never answered: ask it again. */
  waiting: Report | null;
  onFindAnother: (category: Category, itemId: string) => void;
  onDone: () => void;
};

/** R-DERM-07: the sign that means "this reaction is severe". */
const GETTING_WORSE = "product_reaction";

type Unsaved = { signs: Sign[]; retry: () => Promise<ReactionResult> };

const ONSET_LABEL: Record<Onset, string> = {
  minutes: "Within minutes",
  hours: "Within hours",
  days: "After days",
};

/** "Having a reaction?" (slices 6b, 6c). Warning signs come first and always stop. Every report
 * is saved straight away; nothing here is a diagnosis. */
export function ReactionScreen({ itemId, waiting, onFindAnother, onDone }: Props) {
  const [form, setForm] = useState<ReactionForm | null>(null);
  const [items, setItems] = useState<Item[]>([]);
  const [result, setResult] = useState<ReactionResult | null>(
    waiting && {
      kind: "question",
      report: waiting,
      stop: null,
      notice: null,
      advice: [],
      not_a_diagnosis: "",
    },
  );
  const [unsaved, setUnsaved] = useState<Unsaved | null>(null);
  const [editing, setEditing] = useState(false);
  const [deleted, setDeleted] = useState(false);
  const [named, setNamed] = useState(false);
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

  /** `signs` are the warning signs this call reports: if it fails, the stop screen still shows. */
  async function run(call: () => Promise<ReactionResult>, signs: Sign[] = []): Promise<void> {
    if (busy) return;
    setBusy(true);
    try {
      setResult(await call());
      setError(null);
      setUnsaved(null);
      setEditing(false);
    } catch (e) {
      if (signs.length > 0) setUnsaved({ signs, retry: call });
      setError(describeError(e));
    } finally {
      setBusy(false);
    }
  }

  async function remove(reportId: string): Promise<void> {
    if (busy) return;
    setBusy(true);
    try {
      await deleteReaction(reportId);
      setDeleted(true);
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

  // The stop screen and the question come before anything that needs a loaded form.
  if (unsaved) {
    return (
      <StopNotice stop={localStop(unsaved.signs)} unsaved>
        <div className="actions">
          <button
            type="button"
            disabled={busy}
            onClick={() => void run(unsaved.retry, unsaved.signs)}
          >
            Try saving again
          </button>
          <button type="button" onClick={onDone}>
            Close
          </button>
        </div>
      </StopNotice>
    );
  }

  if (result?.stop) {
    const stopped = result.report;
    return (
      <StopNotice stop={result.stop} stoppedLabel={stopped?.product_label}>
        {error && <p>{error}</p>}
        {stopped && itemId === null && !named && items.length > 0 && (
          <WhichProduct
            label={stopped.product_label ? "Was it another product?" : "Which product was it?"}
            items={items.filter((item) => item.id !== stopped.routine_item_id)}
            busy={busy}
            onPick={(picked) =>
              void run(async () => {
                const updated = await correctReaction(stopped.id, { item_id: picked });
                setNamed(true);
                return updated;
              })
            }
          />
        )}
        <p>
          <button type="button" onClick={onDone}>
            Close
          </button>
        </p>
      </StopNotice>
    );
  }

  if (deleted) {
    return (
      <section aria-label="Report deleted">
        <p role="status">Report deleted.</p>
        <p>
          <button type="button" onClick={onDone}>
            Close
          </button>
        </p>
      </section>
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
        {emergencyHelp}
        {error && <p role="alert">{error}</p>}
        <div className="actions">
          <button
            type="button"
            disabled={busy}
            onClick={() =>
              void run(() => answerReactionQuestion(report.id, true), report.waiting_signs)
            }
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

  if (!form) {
    return (
      <section aria-label="Having a reaction?">
        <h2>Having a reaction?</h2>
        {emergencyHelp}
        {error ? <p role="alert">{error}</p> : <p>Loading…</p>}
      </section>
    );
  }

  if (result && report && !editing && (result.kind === "recorded" || result.kind === "off_topic")) {
    const item = items.find((i) => i.id === report.routine_item_id);
    const worse = form.signs.filter((sign) => sign.id === GETTING_WORSE);
    return (
      <section aria-label="Reaction saved" className="card">
        <h2>Saved</h2>
        {error && <p role="alert">{error}</p>}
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
        <div className="actions">
          {result.kind === "recorded" && worse.length > 0 && (
            <button
              type="button"
              className="reaction-button"
              disabled={busy}
              onClick={() =>
                void run(
                  () =>
                    reportReaction({
                      warning_sign: GETTING_WORSE,
                      item_id: report.routine_item_id,
                    }),
                  worse,
                )
              }
            >
              It is getting worse
            </button>
          )}
          {result.kind === "recorded" && item && SEARCHABLE.includes(item.category) && (
            <button type="button" onClick={() => onFindAnother(item.category, item.id)}>
              Find another product
            </button>
          )}
          <button type="button" onClick={() => setEditing(true)}>
            Change
          </button>
          <button
            type="button"
            className="danger"
            disabled={busy}
            onClick={() => void remove(report.id)}
          >
            Delete this report
          </button>
          <button type="button" onClick={onDone}>
            Close
          </button>
        </div>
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
          <SignButtons
            signs={form.signs}
            busy={busy}
            onPick={(sign) =>
              void run(() => reportReaction({ warning_sign: sign.id, item_id: itemId }), [sign])
            }
          />

          <h3>None of these? Tell us what happened</h3>
          <p className="small">
            Your report is saved straight away, and you can delete it in History. A message you type
            is read by an AI service.
          </p>
          <form
            className="panel"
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
        key={report?.id ?? "new"}
        form={form}
        report={report}
        items={items}
        itemId={report?.routine_item_id ?? itemId}
        busy={busy}
        onSubmit={(details) =>
          void run(() => (report ? correctReaction(report.id, details) : reportReaction(details)))
        }
      />
      <p className="small">{form.not_a_diagnosis}</p>
      <p>
        <button type="button" onClick={editing ? () => setEditing(false) : onDone}>
          {editing ? "Back" : "Cancel"}
        </button>
      </p>
    </section>
  );
}

type WhichProps = {
  label: string;
  items: Item[];
  busy: boolean;
  onPick: (itemId: string) => void;
};

function WhichProduct({ label, items, busy, onPick }: WhichProps) {
  const [item, setItem] = useState("");
  return (
    <div className="panel">
      <label>
        {label}
        <select value={item} onChange={(e) => setItem(e.target.value)}>
          <option value="">Choose…</option>
          {items.map((option) => (
            <option key={option.id} value={option.id}>
              {option.label}
            </option>
          ))}
        </select>
      </label>
      <button type="button" disabled={busy || !item} onClick={() => onPick(item)}>
        Stop this product
      </button>
    </div>
  );
}

type PickProps = {
  form: ReactionForm;
  /** The saved report to complete or change: its details are filled in. */
  report: Report | null;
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

function PickForm({ form, report, items, itemId, busy, onSubmit }: PickProps) {
  const [item, setItem] = useState(itemId ?? "");
  const [symptoms, setSymptoms] = useState<Symptom[]>((report?.symptoms ?? []) as Symptom[]);
  const [onset, setOnset] = useState<Onset | null>((report?.onset ?? null) as Onset | null);
  const [strength, setStrength] = useState<number | null>(report?.strength ?? null);
  const [eased, setEased] = useState<boolean | null>(report?.eased_after_washing ?? null);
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
