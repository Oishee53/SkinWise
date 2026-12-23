import type { Sign } from "../api/client";

type Props = {
  signs: Sign[];
  busy: boolean;
  onPick: (sign: Sign) => void;
};

/** The warning signs, one per row: a tap reports the sign at once. */
export function SignButtons({ signs, busy, onPick }: Props) {
  return (
    <div className="stack">
      {signs.map((sign) => (
        <button
          key={sign.id}
          type="button"
          className="sign-button"
          disabled={busy}
          onClick={() => onPick(sign)}
        >
          {sign.label}
        </button>
      ))}
    </div>
  );
}
