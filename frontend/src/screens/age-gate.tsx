import { useState, type FormEvent } from "react";

import type { AdultAgeBand, AgeBand } from "../api/client";
import { TurnedAway } from "./turned-away";

const CHOICES: { band: AgeBand; label: string }[] = [
  { band: "under-18", label: "Under 18" },
  { band: "18-49", label: "18 to 49" },
  { band: "50+", label: "50 or older" },
];

type Props = {
  onContinue: (band: AdultAgeBand) => void;
  onLogin: () => void;
};

/** The first screen. Under 18 ends here: no request is sent and nothing is kept. */
export function AgeGate({ onContinue, onLogin }: Props) {
  const [band, setBand] = useState<AgeBand | null>(null);
  const [turnedAway, setTurnedAway] = useState(false);
  const [missing, setMissing] = useState(false);

  if (turnedAway) return <TurnedAway />;

  function submit(event: FormEvent): void {
    event.preventDefault();
    if (band === null) setMissing(true);
    else if (band === "under-18") setTurnedAway(true);
    else onContinue(band);
  }

  return (
    <form className="card" onSubmit={submit}>
      <fieldset>
        <legend>How old are you?</legend>
        {CHOICES.map((choice) => (
          <p key={choice.band}>
            <label>
              <input
                type="radio"
                name="age-band"
                checked={band === choice.band}
                onChange={() => {
                  setBand(choice.band);
                  setMissing(false);
                }}
              />{" "}
              {choice.label}
            </label>
          </p>
        ))}
      </fieldset>
      {missing && <p role="alert">Choose your age group.</p>}
      <button type="submit">Continue</button>
      <p>
        <button type="button" onClick={onLogin}>
          I already have an account
        </button>
      </p>
    </form>
  );
}
