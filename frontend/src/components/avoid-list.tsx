import { useState } from "react";

const MAX_ENTRIES = 30;
const MAX_LENGTH = 60;

/** Capitals, spacing and look-alike forms are ignored when two entries are compared. */
function key(text: string): string {
  return text.normalize("NFKC").toLowerCase().split(/\s+/).filter(Boolean).join(" ");
}

type Props = {
  /** The pick-list from the API. */
  choices: string[];
  /** Chosen and typed entries, in the order they were added. */
  value: string[];
  onChange: (value: string[]) => void;
};

export function AvoidList({ choices, value, onChange }: Props) {
  const [typed, setTyped] = useState("");
  const [problem, setProblem] = useState<string | null>(null);

  const choiceKeys = choices.map(key);
  const has = (text: string) => value.some((entry) => key(entry) === key(text));
  const own = value.filter((entry) => !choiceKeys.includes(key(entry)));

  function toggle(choice: string): void {
    onChange(
      has(choice) ? value.filter((entry) => key(entry) !== key(choice)) : [...value, choice],
    );
  }

  function add(): void {
    const text = typed.split(/\s+/).filter(Boolean).join(" ");
    if (!text) return;
    if (text.length > MAX_LENGTH) {
      setProblem(`An entry can be at most ${MAX_LENGTH} characters.`);
      return;
    }
    if (!has(text)) {
      if (value.length >= MAX_ENTRIES) {
        setProblem(`The list can have at most ${MAX_ENTRIES} entries.`);
        return;
      }
      onChange([...value, text]);
    }
    setProblem(null);
    setTyped("");
  }

  return (
    <fieldset>
      <legend>Avoid list</legend>
      <p>Tick anything that gives you a reaction, or add your own.</p>
      {choices.map((choice) => (
        <label key={choice}>
          <input type="checkbox" checked={has(choice)} onChange={() => toggle(choice)} /> {choice}
        </label>
      ))}
      {own.length > 0 && (
        <ul>
          {own.map((entry) => (
            <li key={key(entry)}>
              <span>{entry}</span>{" "}
              <button
                type="button"
                aria-label={`Remove ${entry}`}
                onClick={() => onChange(value.filter((item) => key(item) !== key(entry)))}
              >
                Remove
              </button>
            </li>
          ))}
        </ul>
      )}
      <p>
        <label>
          Add another ingredient to avoid
          <input
            type="text"
            value={typed}
            onChange={(event) => setTyped(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter") {
                event.preventDefault();
                add();
              }
            }}
          />
        </label>{" "}
        <button type="button" onClick={add}>
          Add
        </button>
      </p>
      {problem && <p role="alert">{problem}</p>}
    </fieldset>
  );
}
