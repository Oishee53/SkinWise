import { useEffect, useState } from "react";

import {
  getLatestAnswers,
  getSafetyForm,
  type AssessmentResult,
  type LatestAnswers,
} from "../api/client";
import { Caution } from "./caution";
import { Emergency } from "./emergency";
import { RoutineChoice } from "./routine-choice";
import { SafetyCheck } from "./safety-check";
import { SeeDermatologist } from "./see-dermatologist";

/** DRAFT wording (doc 06). Shown whenever the rules cannot be reached. Never a pass. */
const CANNOT_CHECK =
  "We cannot check safety right now. If you have swelling of the face or lips, trouble breathing or an eye injury, go to the nearest hospital emergency department now.";

type State =
  | { name: "loading" }
  | { name: "unavailable" }
  | { name: "form"; latest: LatestAnswers; askReaction: boolean }
  | { name: "result"; result: AssessmentResult }
  | { name: "choice" };

type Props = {
  onHaveRoutine: () => void;
  onScratch: () => void;
};

/** The safety check and what follows it. Nothing past this point opens without a pass. */
export function SafetyFlow({ onHaveRoutine, onScratch }: Props) {
  const [state, setState] = useState<State>({ name: "loading" });
  // Changes on every restart, so the form is rebuilt and the warning signs start empty.
  const [round, setRound] = useState(0);

  useEffect(() => {
    let current = true;
    // R-DERM-07 is asked after a stop from a reaction or a check-in. If the form info cannot be
    // read, the question is asked anyway: an extra question is safe, a missing one is not.
    const askReaction = getSafetyForm().then(
      (form) => form.product_reaction_required !== false,
      () => true,
    );
    Promise.all([getLatestAnswers(), askReaction]).then(
      ([latest, ask]) => current && setState({ name: "form", latest, askReaction: ask }),
      () => current && setState({ name: "unavailable" }),
    );
    return () => {
      current = false;
    };
  }, [round]);

  function again(): void {
    setState({ name: "loading" });
    setRound((now) => now + 1);
  }

  switch (state.name) {
    case "loading":
      return <p>Loading…</p>;
    case "unavailable":
      return (
        <section className="stop-box">
          <p role="alert">{CANNOT_CHECK}</p>
          <p>
            <button type="button" onClick={again}>
              Try again
            </button>
          </p>
        </section>
      );
    case "form":
      return (
        <SafetyCheck
          key={round}
          latest={state.latest}
          askReaction={state.askReaction}
          onResult={(result) => setState({ name: "result", result })}
          onUnavailable={() => setState({ name: "unavailable" })}
        />
      );
    case "result":
      switch (state.result.outcome) {
        case "EMERGENCY":
          return <Emergency result={state.result} onAnswerAgain={again} />;
        case "SEE_DERMATOLOGIST":
          return <SeeDermatologist result={state.result} onAnswerAgain={again} />;
        case "PROCEED_WITH_CAUTION":
          return <Caution result={state.result} onContinue={() => setState({ name: "choice" })} />;
        case "PROCEED":
          return <RoutineChoice onHaveRoutine={onHaveRoutine} onScratch={onScratch} />;
      }
      return null;
    case "choice":
      return <RoutineChoice onHaveRoutine={onHaveRoutine} onScratch={onScratch} />;
  }
}
