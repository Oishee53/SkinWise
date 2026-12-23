import type { Stop } from "../api/client";

type Props = {
  stop: Stop;
  children?: React.ReactNode;
};

/** The fixed stop screen after a reaction or a check-in (DRAFT wording, like the safety check).
 * Never a diagnosis; no products are suggested past this point. */
export function StopNotice({ stop, children }: Props) {
  const emergency = stop.outcome === "EMERGENCY";
  return (
    <section className="stop-box" role="alert">
      <h2>{emergency ? "This could be an emergency" : "Please see a doctor"}</h2>
      {emergency ? (
        <p>Go to the nearest hospital emergency department now. Do not wait.</p>
      ) : (
        <p>
          This is not a diagnosis. A doctor or dermatologist should look at your skin before you use
          any new product.
        </p>
      )}
      <p>{stop.message}</p>
      <p>We stopped the product and will not suggest it again.</p>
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
