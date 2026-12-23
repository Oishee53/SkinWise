import { useEffect, useState, type FormEvent } from "react";

import {
  describeError,
  getProfile,
  saveProfile,
  type Concern,
  type ProfileResponse,
  type SkinType,
  type Tri,
  type Weather,
} from "../api/client";
import { AvoidList } from "../components/avoid-list";

const MAX_BUDGET = 100_000;

const SKIN_TYPES: { value: SkinType; label: string }[] = [
  { value: "oily", label: "Oily" },
  { value: "dry", label: "Dry" },
  { value: "combination", label: "Combination" },
  { value: "normal", label: "Normal" },
  { value: "not_sure", label: "Not sure" },
];

const TRI: { value: Tri; label: string }[] = [
  { value: "yes", label: "Yes" },
  { value: "no", label: "No" },
  { value: "not_sure", label: "Not sure" },
];

const CONCERNS: { value: Concern; label: string }[] = [
  { value: "breakouts", label: "Breakouts" },
  { value: "dark_marks", label: "Dark marks" },
  { value: "dryness", label: "Dryness" },
  { value: "oiliness", label: "Oiliness" },
  { value: "uneven_dull", label: "Uneven or dull skin" },
  { value: "fine_lines", label: "Fine lines" },
  { value: "sun_protection", label: "Sun protection" },
];

const WEATHER: { value: Weather; label: string }[] = [
  { value: "hot_humid", label: "Hot and humid" },
  { value: "cool_dry", label: "Cool and dry" },
];

type Choice<T extends string> = { value: T; label: string };

function Radios<T extends string>(props: {
  legend: string;
  name: string;
  choices: Choice<T>[];
  value: T | "";
  onChange: (value: T) => void;
}) {
  return (
    <fieldset>
      <legend>{props.legend}</legend>
      {props.choices.map((choice) => (
        <label key={choice.value}>
          <input
            type="radio"
            name={props.name}
            checked={props.value === choice.value}
            onChange={() => props.onChange(choice.value)}
          />{" "}
          {choice.label}
        </label>
      ))}
    </fieldset>
  );
}

type Load = { name: "loading" } | { name: "failed" } | { name: "ready"; data: ProfileResponse };

/** The skin profile form. The logged-in user reads and saves only their own. */
export function Profile() {
  const [load, setLoad] = useState<Load>({ name: "loading" });
  const [round, setRound] = useState(0);

  useEffect(() => {
    let current = true;
    getProfile().then(
      (data) => current && setLoad({ name: "ready", data }),
      () => current && setLoad({ name: "failed" }),
    );
    return () => {
      current = false;
    };
  }, [round]);

  return (
    <section>
      <h2>Your skin profile</h2>
      {load.name === "loading" && <p>Loading your profile…</p>}
      {load.name === "failed" && (
        <>
          <p role="alert">We could not load your profile.</p>
          <p>
            <button
              type="button"
              onClick={() => {
                setLoad({ name: "loading" });
                setRound((now) => now + 1);
              }}
            >
              Try again
            </button>
          </p>
        </>
      )}
      {load.name === "ready" && <ProfileForm data={load.data} />}
    </section>
  );
}

function ProfileForm({ data }: { data: ProfileResponse }) {
  const saved = data.profile;
  const [skinType, setSkinType] = useState<SkinType>(saved?.skin_type ?? "not_sure");
  const [acne, setAcne] = useState<Tri>(saved?.acne_prone ?? "not_sure");
  const [dehydrated, setDehydrated] = useState<Tri>(saved?.dehydrated ?? "not_sure");
  const [sensitive, setSensitive] = useState<Tri>(saved?.sensitive ?? "not_sure");
  const [topGoal, setTopGoal] = useState<Concern | "">(saved?.top_goal ?? "");
  const [others, setOthers] = useState<Concern[]>(saved?.other_concerns ?? []);
  const [weather, setWeather] = useState<Weather>(saved?.weather ?? data.suggested_weather);
  const [airCon, setAirCon] = useState<"yes" | "no" | "">(
    saved?.air_conditioning == null ? "" : saved.air_conditioning ? "yes" : "no",
  );
  const [avoid, setAvoid] = useState<string[]>(saved?.avoid_list.map((entry) => entry.text) ?? []);
  const [budget, setBudget] = useState(saved ? String(saved.budget_bdt) : "");
  const [version, setVersion] = useState<number | null>(data.version);
  const [justSaved, setJustSaved] = useState(false);
  const [notRecognised, setNotRecognised] = useState<string[]>([]);
  const [problem, setProblem] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  function chooseGoal(goal: Concern | ""): void {
    setTopGoal(goal);
    setOthers((now) => now.filter((concern) => concern !== goal));
  }

  function toggleOther(concern: Concern): void {
    setOthers((now) =>
      now.includes(concern) ? now.filter((item) => item !== concern) : [...now, concern],
    );
  }

  async function submit(event: FormEvent): Promise<void> {
    event.preventDefault();
    if (busy) return;
    const trimmed = budget.trim();
    if (topGoal === "" || trimmed === "") {
      setProblem("Choose your top goal and enter your budget.");
      return;
    }
    const amount = /^\d+$/.test(trimmed) ? Number(trimmed) : 0;
    if (amount < 1 || amount > MAX_BUDGET) {
      setProblem(`The budget must be a whole number from 1 to ${MAX_BUDGET} BDT.`);
      return;
    }
    setProblem(null);
    setBusy(true);
    try {
      const answer = await saveProfile({
        skin_type: skinType,
        acne_prone: acne,
        dehydrated,
        sensitive,
        top_goal: topGoal,
        other_concerns: CONCERNS.map((c) => c.value).filter((c) => others.includes(c)),
        weather,
        air_conditioning: airCon === "" ? null : airCon === "yes",
        avoid_list: avoid,
        budget_bdt: amount,
      });
      setVersion(answer.version);
      setJustSaved(true);
      if (answer.profile) {
        setAvoid(answer.profile.avoid_list.map((entry) => entry.text));
        setNotRecognised(
          answer.profile.avoid_list.filter((entry) => !entry.recognised).map((entry) => entry.text),
        );
      }
    } catch (failure) {
      setJustSaved(false);
      setProblem(
        `Your profile was not saved. Your answers are still here. ${describeError(failure)}`,
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={(event) => void submit(event)} noValidate>
      <Radios
        legend="Skin type"
        name="skin-type"
        choices={SKIN_TYPES}
        value={skinType}
        onChange={setSkinType}
      />
      <Radios legend="Acne-prone?" name="acne" choices={TRI} value={acne} onChange={setAcne} />
      <Radios
        legend="Dehydrated (tight or flaky)?"
        name="dehydrated"
        choices={TRI}
        value={dehydrated}
        onChange={setDehydrated}
      />
      <Radios
        legend="Sensitive?"
        name="sensitive"
        choices={TRI}
        value={sensitive}
        onChange={setSensitive}
      />
      <p className="card">
        <label htmlFor="top-goal">Top goal</label>
        <select
          id="top-goal"
          value={topGoal}
          onChange={(event) => chooseGoal(event.target.value as Concern | "")}
        >
          <option value="">Choose one…</option>
          {CONCERNS.map((concern) => (
            <option key={concern.value} value={concern.value}>
              {concern.label}
            </option>
          ))}
        </select>
      </p>
      <fieldset>
        <legend>Other concerns (up to 2)</legend>
        {CONCERNS.map((concern) => {
          const chosen = others.includes(concern.value);
          const disabled = concern.value === topGoal || (!chosen && others.length >= 2);
          return (
            <label key={concern.value}>
              <input
                type="checkbox"
                checked={chosen}
                disabled={disabled}
                onChange={() => toggleOther(concern.value)}
              />{" "}
              {concern.label}
            </label>
          );
        })}
      </fieldset>
      <Radios
        legend="Weather now"
        name="weather"
        choices={WEATHER}
        value={weather}
        onChange={setWeather}
      />
      <Radios
        legend="Mostly in air-conditioning?"
        name="air-conditioning"
        choices={[
          { value: "yes", label: "Yes" },
          { value: "no", label: "No" },
        ]}
        value={airCon}
        onChange={setAirCon}
      />
      <AvoidList choices={data.common_allergens} value={avoid} onChange={setAvoid} />
      <p className="card">
        <label>
          Most you will pay for one product (BDT)
          <input
            type="text"
            inputMode="numeric"
            value={budget}
            onChange={(event) => setBudget(event.target.value)}
          />
        </label>
      </p>
      {problem && <p role="alert">{problem}</p>}
      {justSaved && <p role="status">Saved.</p>}
      {notRecognised.map((text) => (
        <p key={text} role="status">
          “{text}” is not recognised. SkinWise will match it as exact text.
        </p>
      ))}
      {version !== null && <p>Profile version {version}</p>}
      <button type="submit" disabled={busy}>
        {busy ? "Saving…" : "Save profile"}
      </button>
    </form>
  );
}
