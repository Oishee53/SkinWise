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

/** The twelve warning signs (docs 03-inputs). Never pre-filled: the user ticks what is there now, or
 * "None of these". An untouched list is never a no. */
export const WARNING_SIGNS = [
  {
    key: "face_swelling",
    text: "Swelling of face, lips, mouth, tongue or throat, a tight throat, or trouble swallowing",
  },
  { key: "breathing", text: "Trouble breathing, or blue, grey or pale lips or skin" },
  { key: "eye_injury", text: "Eye injury, or something harmful in the eye" },
  {
    key: "faint_with_swelling",
    text: "Feeling faint, dizzy or confused, with swelling or a skin infection",
  },
  {
    key: "blistering_rash",
    text: "A spreading rash with blisters or peeling skin, or with sores in the mouth or eyes",
  },
  { key: "non_fading_rash", text: "A rash that does not fade when you press it" },
  {
    key: "hot_swollen_with_fever",
    text: "Painful hot swollen skin or pus, together with a very high temperature or shivering",
  },
  {
    key: "painful_swelling_or_fever",
    text: "Painful hot swelling, pus, golden crusted sores, or fever",
  },
  { key: "fast_spreading_rash", text: "A rash that is spreading fast" },
  {
    key: "changed_mole",
    text: "A mole that changed, bleeds or is crusty, or a new mark that has not gone after a few weeks",
  },
  { key: "deep_painful_spots", text: "Deep painful spots" },
  { key: "acne_not_better", text: "Acne not better after 8 weeks of treatment" },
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
export const PRODUCT_REACTION_SIGN =
  "Since using a product: blisters where you applied it, widespread redness, intense itching or severe pain";

const PRODUCT_REACTION = "product_reaction";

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

/** The last answers in one line. A skipped question counts as yes, so it is named too. */
function lastAnswers(health: HealthAnswers): string {
  const asked = (answer: Answer) =>
    HEALTH_QUESTIONS.filter((question) => health[question.field] === answer).map((question) =>
      question.text.replace("?", ""),
    );
  const { selected, skipped } = health.conditions;
  const conditions = CONDITIONS.filter((condition) => selected.includes(condition.value));
  const yes = [...asked("yes"), ...conditions.map((condition) => condition.label)];
  const skip = [...asked("skip"), ...(skipped ? ["Known skin condition"] : [])];
  if (yes.length + skip.length === 0) return "Last time you answered no to everything.";
  return [
    "Last time you answered.",
    yes.length > 0 ? `Yes: ${yes.join("; ")}.` : "",
    skip.length > 0 ? `Skipped: ${skip.join("; ")}.` : "",
    "Everything else: no.",
  ]
    .filter(Boolean)
    .join(" ");
}

export function SafetyCheck({ latest, askReaction = false, onResult, onUnavailable }: Props) {
  const earlier = latest.health;
  const [ticked, setTicked] = useState<string[]>([]);
  const [none, setNone] = useState(false);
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
  // One line only when the answers are fresh. Old or missing answers must be looked at.
  const [open, setOpen] = useState(!earlier || latest.older_than_30_days);
  const [missing, setMissing] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const hasSign = ticked.length > 0;

  function toggleSign(key: string): void {
    setNone(false);
    setTicked((now) => (now.includes(key) ? now.filter((item) => item !== key) : [...now, key]));
  }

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

  /** Null while one is missing. A warning sign is a stop without them. */
  function completeHealth(): HealthAnswers | null {
    const { pregnant, prescription, isotretinoin_now, isotretinoin_finished, procedure } = health;
    const conditionAnswer = conditions();
    if (!pregnant || !prescription || !isotretinoin_now || !isotretinoin_finished || !procedure) {
      return null;
    }
    if (conditionAnswer === null) return null;
    return {
      pregnant,
      prescription,
      isotretinoin_now,
      isotretinoin_finished,
      procedure,
      conditions: conditionAnswer,
    };
  }

  async function submit(event: FormEvent): Promise<void> {
    event.preventDefault();
    if (busy) return;
    if (!hasSign && !none) {
      setMissing('Tick what you have right now, or "None of these".');
      return;
    }
    const healthAnswers = completeHealth();
    if (!hasSign && healthAnswers === null) {
      setMissing("Answer every health question before you continue.");
      setOpen(true);
      return;
    }
    setMissing(null);
    setBusy(true);
    const answerOf = (key: string): Answer => (ticked.includes(key) ? "yes" : "no");
    try {
      const result = await assess(
        Object.fromEntries(WARNING_SIGNS.map((sign) => [sign.key, answerOf(sign.key)])),
        healthAnswers,
        askReaction ? answerOf(PRODUCT_REACTION) : null,
      );
      onResult(result);
    } catch {
      onUnavailable();
    } finally {
      setBusy(false);
    }
  }

  const signs = askReaction
    ? [...WARNING_SIGNS, { key: PRODUCT_REACTION, text: PRODUCT_REACTION_SIGN }]
    : WARNING_SIGNS;
  const nothingNew = !hasSign && !open;

  return (
    <form onSubmit={(event) => void submit(event)} noValidate>
      <h2>Safety check</h2>
      <p>SkinWise does not diagnose. These questions only decide whether it is safe to go on.</p>
      <section aria-label="Warning signs">
        <fieldset className="tick-list">
          <legend>Do you have any of these right now? Tick every one you have.</legend>
          {signs.map((sign) => (
            <label key={sign.key}>
              <input
                type="checkbox"
                checked={ticked.includes(sign.key)}
                onChange={() => toggleSign(sign.key)}
              />{" "}
              {sign.text}
            </label>
          ))}
          <label>
            <input
              type="checkbox"
              checked={none}
              disabled={hasSign}
              onChange={() => setNone((now) => !now)}
            />{" "}
            None of these
          </label>
        </fieldset>
      </section>
      {!hasSign && (
        <section aria-label="Your health answers">
          <h3>{nothingNew ? "Has anything changed in your health?" : "Your health answers"}</h3>
          {latest.older_than_30_days && (
            <p>Your health answers are more than 30 days old. Please check each one.</p>
          )}
          {nothingNew && earlier && <p>{lastAnswers(earlier)}</p>}
          {open && (
            <>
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
            </>
          )}
        </section>
      )}
      {missing && <p role="alert">{missing}</p>}
      <div className="actions">
        <button type="submit" disabled={busy}>
          {busy ? "Checking…" : nothingNew ? "No, nothing new" : "Check my answers"}
        </button>
        {nothingNew && (
          <button type="button" onClick={() => setOpen(true)}>
            Yes, change them
          </button>
        )}
      </div>
    </form>
  );
}
