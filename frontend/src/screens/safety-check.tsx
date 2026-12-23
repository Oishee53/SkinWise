import { useState, type FormEvent } from "react";

import {
  assess,
  type Answer,
  type AssessmentResult,
  type Condition,
  type HealthAnswers,
  type LatestAnswers,
} from "../api/client";
import { YesNoQuestion } from "../components/yes-no-question";

/** The twelve warning-sign questions (docs 03-inputs). Required, never pre-filled, no skip. */
export const WARNING_SIGNS = [
  {
    key: "face_swelling",
    text: "Swelling of face, lips, mouth, tongue or throat, a tight throat, or trouble swallowing?",
  },
  { key: "breathing", text: "Trouble breathing, or blue, grey or pale lips or skin?" },
  { key: "eye_injury", text: "Eye injury, or something harmful in the eye?" },
  {
    key: "faint_with_swelling",
    text: "Feeling faint, dizzy or confused, with swelling or a skin infection?",
  },
  {
    key: "blistering_rash",
    text: "A spreading rash with blisters or peeling skin, or with sores in the mouth or eyes?",
  },
  { key: "non_fading_rash", text: "A rash that does not fade when you press it?" },
  {
    key: "hot_swollen_with_fever",
    text: "Painful hot swollen skin or pus, together with a very high temperature or shivering?",
  },
  {
    key: "painful_swelling_or_fever",
    text: "Painful hot swelling, pus, golden crusted sores, or fever?",
  },
  { key: "fast_spreading_rash", text: "A rash that is spreading fast?" },
  {
    key: "changed_mole",
    text: "A mole that changed, bleeds or is crusty, or a new mark that has not gone after a few weeks?",
  },
  { key: "deep_painful_spots", text: "Deep painful spots?" },
  { key: "acne_not_better", text: "Acne not better after 8 weeks of treatment?" },
] as const;

type YesNoField = Exclude<keyof HealthAnswers, "conditions">;

const HEALTH_QUESTIONS: { field: YesNoField; text: string; allowSkip: boolean }[] = [
  { field: "pregnant", text: "Pregnant, breastfeeding or trying?", allowSkip: true },
  { field: "prescription", text: "Using a prescribed skin product?", allowSkip: true },
  { field: "isotretinoin_now", text: "Taking isotretinoin now?", allowSkip: false },
  {
    field: "isotretinoin_finished",
    text: "Finished isotretinoin in the last 12 months?",
    allowSkip: true,
  },
  {
    field: "procedure",
    text: "Skin procedure in the last 4 weeks (peel, laser, injections, waxing)?",
    allowSkip: true,
  },
];

const CONDITIONS: { value: Condition; label: string }[] = [
  { value: "eczema", label: "Eczema" },
  { value: "rosacea", label: "Rosacea" },
  {
    value: "perioral_dermatitis",
    label: "Perioral dermatitis (rash around the mouth, nose or eyes)",
  },
  { value: "other", label: "Another skin condition" },
];

type ConditionMode = "none" | "some" | "skip";

/** R-DERM-07, asked only after a stop from a reaction or a check-in. DRAFT wording. */
export const PRODUCT_REACTION_QUESTION =
  "Since using a product: blisters where you applied it, widespread redness, intense itching or severe pain?";

type Props = {
  latest: LatestAnswers;
  /** Ask R-DERM-07 too (no skip). */
  askReaction?: boolean;
  onResult: (result: AssessmentResult) => void;
  /** Called when the rules could not be reached or answered. Never treated as a pass. */
  onUnavailable: () => void;
};

function initialMode(health: LatestAnswers["health"]): ConditionMode | null {
  if (!health) return null;
  if (health.conditions.skipped) return "skip";
  return health.conditions.selected.length > 0 ? "some" : "none";
}

export function SafetyCheck({ latest, askReaction = false, onResult, onUnavailable }: Props) {
  const earlier = latest.health;
  const [signs, setSigns] = useState<Record<string, Answer>>({});
  const [reaction, setReaction] = useState<Answer | null>(null);
  const [health, setHealth] = useState<Partial<Record<YesNoField, Answer>>>(
    earlier
      ? {
          pregnant: earlier.pregnant,
          prescription: earlier.prescription,
          isotretinoin_now: earlier.isotretinoin_now,
          isotretinoin_finished: earlier.isotretinoin_finished,
          procedure: earlier.procedure,
        }
      : {},
  );
  const [mode, setMode] = useState<ConditionMode | null>(initialMode(earlier));
  const [chosen, setChosen] = useState<Condition[]>(earlier?.conditions.selected ?? []);
  // Folded away only when the answers are fresh. Old or missing answers must be looked at.
  const [open, setOpen] = useState(!earlier || latest.older_than_30_days);
  const [missing, setMissing] = useState(false);
  const [busy, setBusy] = useState(false);

  function toggle(condition: Condition): void {
    setChosen((now) =>
      now.includes(condition) ? now.filter((item) => item !== condition) : [...now, condition],
    );
  }

  function conditions(): HealthAnswers["conditions"] | null {
    if (mode === "skip") return { selected: [], skipped: true };
    if (mode === "none") return { selected: [], skipped: false };
    if (mode === "some" && chosen.length > 0) {
      return {
        selected: CONDITIONS.map((c) => c.value).filter((c) => chosen.includes(c)),
        skipped: false,
      };
    }
    return null;
  }

  async function submit(event: FormEvent): Promise<void> {
    event.preventDefault();
    if (busy) return;
    const answeredSigns =
      WARNING_SIGNS.every((sign) => signs[sign.key] !== undefined) &&
      (!askReaction || reaction !== null);
    const answeredHealth = HEALTH_QUESTIONS.every((question) => health[question.field]);
    const conditionAnswer = conditions();
    if (!answeredSigns || !answeredHealth || conditionAnswer === null) {
      setMissing(true);
      if (!answeredHealth || conditionAnswer === null) setOpen(true);
      return;
    }
    setMissing(false);
    setBusy(true);
    try {
      const result = await assess(
        signs,
        {
          pregnant: health.pregnant ?? "yes",
          prescription: health.prescription ?? "yes",
          isotretinoin_now: health.isotretinoin_now ?? "yes",
          isotretinoin_finished: health.isotretinoin_finished ?? "yes",
          procedure: health.procedure ?? "yes",
          conditions: conditionAnswer,
        },
        askReaction ? reaction : null,
      );
      onResult(result);
    } catch {
      onUnavailable();
    } finally {
      setBusy(false);
    }
  }

  const total = WARNING_SIGNS.length + (askReaction ? 1 : 0);
  const answered = Object.keys(signs).length + (askReaction && reaction !== null ? 1 : 0);

  return (
    <form onSubmit={(event) => void submit(event)} noValidate>
      <h2>Safety check</h2>
      <p>SkinWise does not diagnose. These questions only decide whether it is safe to go on.</p>
      <section aria-label="Warning signs">
        <h3>Do you have any of these right now?</h3>
        <div className="progress">
          <span>
            {answered} of {total} answered
          </span>
          <progress value={answered} max={total} aria-label="Warning signs answered" />
        </div>
        {WARNING_SIGNS.map((sign) => (
          <YesNoQuestion
            key={sign.key}
            name={sign.key}
            legend={sign.text}
            value={signs[sign.key] ?? null}
            allowSkip={false}
            onChange={(answer) => setSigns((now) => ({ ...now, [sign.key]: answer }))}
          />
        ))}
        {askReaction && (
          <YesNoQuestion
            name="product_reaction"
            legend={PRODUCT_REACTION_QUESTION}
            value={reaction}
            allowSkip={false}
            onChange={setReaction}
          />
        )}
      </section>
      <section aria-label="Your health answers">
        {latest.older_than_30_days && (
          <p>Your health answers are more than 30 days old. Please check each one.</p>
        )}
        {earlier && !latest.older_than_30_days && !open && (
          <p>
            <button type="button" onClick={() => setOpen(true)}>
              Is there anything new?
            </button>
          </p>
        )}
        <details open={open} onToggle={(event) => setOpen(event.currentTarget.open)}>
          <summary>Your health answers</summary>
          {HEALTH_QUESTIONS.map((question) => (
            <YesNoQuestion
              key={question.field}
              name={question.field}
              legend={question.text}
              value={health[question.field] ?? null}
              allowSkip={question.allowSkip}
              onChange={(answer) => setHealth((now) => ({ ...now, [question.field]: answer }))}
            />
          ))}
          <fieldset>
            <legend>Known skin condition?</legend>
            <label>
              <input
                type="radio"
                name="conditions"
                checked={mode === "none"}
                onChange={() => setMode("none")}
              />{" "}
              None{" "}
            </label>
            <label>
              <input
                type="radio"
                name="conditions"
                checked={mode === "some"}
                onChange={() => setMode("some")}
              />{" "}
              Yes, choose all that apply{" "}
            </label>
            <label>
              <input
                type="radio"
                name="conditions"
                checked={mode === "skip"}
                onChange={() => setMode("skip")}
              />{" "}
              Skip{" "}
            </label>
            {mode === "some" && (
              <div>
                {CONDITIONS.map((condition) => (
                  <p key={condition.value}>
                    <label>
                      <input
                        type="checkbox"
                        checked={chosen.includes(condition.value)}
                        onChange={() => toggle(condition.value)}
                      />{" "}
                      {condition.label}
                    </label>
                  </p>
                ))}
              </div>
            )}
          </fieldset>
        </details>
      </section>
      {missing && <p role="alert">Answer every question before you continue.</p>}
      <button type="submit" disabled={busy}>
        {busy ? "Checking…" : "Check my answers"}
      </button>
    </form>
  );
}
