import type { Sign, Stop } from "../api/client";
import { StopHeading } from "./stop-heading";

type Props = {
  stop: Stop;
  /** The product that was really stopped; without one the screen claims nothing. */
  stoppedLabel?: string | null;
  /** The server could not be reached: the advice still shows, but nothing was recorded. */
  unsaved?: boolean;
  children?: React.ReactNode;
};

/** The stop screen for a warning sign when the server cannot be reached (never wait for it). */
export function localStop(signs: Sign[]): Stop {
  return {
    rule_id: "",
    outcome: signs.some((sign) => sign.emergency) ? "EMERGENCY" : "SEE_DERMATOLOGIST",
    message: signs.map((sign) => sign.label).join(". "),
    what_to_bring: [],
  };
}

/** The fixed stop screen after a reaction or a check-in (DRAFT wording, like the safety check).
 * Never a diagnosis; no products are suggested past this point. */
export function StopNotice({ stop, stoppedLabel, unsaved, children }: Props) {
  const emergency = stop.outcome === "EMERGENCY";
  return (
    <section className="stop-box" role="alert">
      <StopHeading>{emergency ? "This could be an emergency" : "Please see a doctor"}</StopHeading>
      {emergency ? (
        <p>Go to the nearest hospital emergency department now. Do not wait.</p>
      ) : (
        <p>
          This is not a diagnosis. A doctor or dermatologist should look at your skin before you use
          any new product.
        </p>
      )}
      <p>{stop.message}</p>
      {stoppedLabel && <p>We stopped {stoppedLabel} and will not suggest it again.</p>}
      {unsaved && (
        <p>
          Stop using the product. We could not save this. Report it again when you are safe and
          online.
        </p>
      )}
      {stop.what_to_bring.length > 0 && (
        <>
          <h3>What to bring</h3>
          <ul>
            {stop.what_to_bring.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </>
      )}
      {children}
    </section>
  );
}
