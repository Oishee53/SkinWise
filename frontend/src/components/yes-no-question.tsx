import type { Answer } from "../api/client";

type Props = {
  name: string;
  legend: string;
  value: Answer | null;
  /** Warning signs and "taking isotretinoin now" cannot be skipped. */
  allowSkip: boolean;
  onChange: (answer: Answer) => void;
};

const LABELS: Record<Answer, string> = { yes: "Yes", no: "No", skip: "Skip" };

export function YesNoQuestion({ name, legend, value, allowSkip, onChange }: Props) {
  const choices: Answer[] = allowSkip ? ["yes", "no", "skip"] : ["yes", "no"];
  return (
    <fieldset>
      <legend>{legend}</legend>
      <div className="choices">
        {choices.map((choice) => (
          <label key={choice}>
            <input
              type="radio"
              name={name}
              checked={value === choice}
              onChange={() => onChange(choice)}
            />{" "}
            {LABELS[choice]}{" "}
          </label>
        ))}
      </div>
    </fieldset>
  );
}
