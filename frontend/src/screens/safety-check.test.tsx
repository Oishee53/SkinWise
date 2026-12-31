import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { LatestAnswers } from "../api/client";
import { PRODUCT_REACTION_SIGN, SafetyCheck, WARNING_SIGNS } from "./safety-check";

const RESULT = {
  outcome: "PROCEED",
  saved: true,
  rules_version: "test",
  findings: [],
  what_to_bring: [],
  exclusions: {
    excluded_tags: [],
    no_targeted_actives: false,
    prefer_mineral_sunscreen: false,
    prefer_pregnancy_preferred: false,
    notes: [],
  },
};
const NOTHING_BEFORE: LatestAnswers = {
  answered_at: null,
  older_than_30_days: false,
  health: null,
};
const HEALTH: NonNullable<LatestAnswers["health"]> = {
  pregnant: "yes",
  prescription: "no",
  isotretinoin_now: "no",
  isotretinoin_finished: "skip",
  procedure: "no",
  conditions: { selected: ["eczema"], skipped: false },
};
const EARLIER: LatestAnswers = {
  answered_at: "2026-12-10T08:00:00Z",
  older_than_30_days: false,
  health: HEALTH,
};
const HEALTH_LEGENDS = [
  "Pregnant, breastfeeding or trying?",
  "Using a prescribed skin product?",
  "Taking isotretinoin now?",
  "Finished isotretinoin in the last 12 months?",
  "Skin procedure in the last 4 weeks (peel, laser, injections, waxing)?",
];

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function stubFetch(result: () => Promise<Response>) {
  const fetchMock = vi.fn(result);
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

function renderCheck(latest: LatestAnswers, onResult = vi.fn(), onUnavailable = vi.fn()): void {
  render(<SafetyCheck latest={latest} onResult={onResult} onUnavailable={onUnavailable} />);
}

function group(name: string): HTMLElement {
  return screen.getByRole("group", { name });
}

function choose(name: string, answer: string): void {
  fireEvent.click(within(group(name)).getByLabelText(answer));
}

function box(label: string): HTMLInputElement {
  return screen.getByRole("checkbox", { name: label });
}

function tick(label: string): void {
  fireEvent.click(box(label));
}

function answerEveryHealthQuestion(): void {
  for (const legend of HEALTH_LEGENDS) choose(legend, "No");
  choose("Known skin condition?", "None");
}

function press(name: string): void {
  fireEvent.click(screen.getByRole("button", { name }));
}

function sent(fetchMock: ReturnType<typeof stubFetch>): {
  warning_signs: Record<string, string>;
  health: Record<string, unknown> | null;
  product_reaction?: string;
} {
  const [, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
  return JSON.parse(init.body as string) as ReturnType<typeof sent>;
}

const NONE = "None of these";
const SWELLING = WARNING_SIGNS[0].text;
const MOLE = WARNING_SIGNS[9].text;

// The warning signs

test("all twelve warning signs are in one list, and nothing is ticked when the form opens", () => {
  renderCheck(EARLIER);

  expect(WARNING_SIGNS).toHaveLength(12);
  for (const sign of WARNING_SIGNS) expect(box(sign.text).checked).toBe(false);
  expect(box(NONE).checked).toBe(false);
});

test("an untouched list is not a no: nothing is sent", () => {
  const fetchMock = stubFetch(() => Promise.resolve(Response.json(RESULT)));
  renderCheck(EARLIER);

  press("No, nothing new");

  expect(screen.getByRole("alert").textContent).toContain(NONE);
  expect(fetchMock).not.toHaveBeenCalled();
});

test("a sign that was ticked and unticked again is not a no either", () => {
  const fetchMock = stubFetch(() => Promise.resolve(Response.json(RESULT)));
  renderCheck(EARLIER);

  tick(SWELLING);
  tick(SWELLING);
  press("No, nothing new");

  expect(screen.getByRole("alert").textContent).toContain(NONE);
  expect(fetchMock).not.toHaveBeenCalled();
});

test("none of these and a sign can never be chosen together", () => {
  renderCheck(EARLIER);

  tick(NONE);
  tick(SWELLING);

  expect(box(NONE).checked).toBe(false);
  expect(box(NONE).disabled).toBe(true); // a tick cannot be wiped by accident
  expect(box(SWELLING).checked).toBe(true);
  tick(SWELLING);
  expect(box(NONE).disabled).toBe(false);
});

test("a sign is enough: the health questions go away and are not needed", async () => {
  const fetchMock = stubFetch(() =>
    Promise.resolve(Response.json({ ...RESULT, outcome: "EMERGENCY" })),
  );
  const onResult = vi.fn();
  renderCheck(NOTHING_BEFORE, onResult);

  tick(SWELLING);
  tick(MOLE);
  expect(screen.queryByRole("region", { name: "Your health answers" })).toBeNull();
  press("Check my answers");

  await vi.waitFor(() => expect(onResult).toHaveBeenCalled());
  const body = sent(fetchMock);
  expect(Object.keys(body.warning_signs)).toHaveLength(12);
  const yes = Object.entries(body.warning_signs).filter(([, answer]) => answer === "yes");
  expect(yes.map(([key]) => key)).toEqual(["face_swelling", "changed_mole"]);
  expect(body.health).toBeNull();
});

test("a sign keeps the health answers that are there", async () => {
  const fetchMock = stubFetch(() => Promise.resolve(Response.json(RESULT)));
  renderCheck(EARLIER);

  tick(MOLE);
  press("Check my answers");

  await vi.waitFor(() => expect(fetchMock).toHaveBeenCalled());
  expect(sent(fetchMock).health).toEqual(HEALTH);
});

// The health answers

test("a first-time user must answer every health question, and nothing is pre-filled", () => {
  const fetchMock = stubFetch(() => Promise.resolve(Response.json(RESULT)));
  renderCheck(NOTHING_BEFORE);

  expect(screen.queryByRole("button", { name: "No, nothing new" })).toBeNull();
  const radios = screen.getAllByRole("radio") as HTMLInputElement[];
  expect(radios.every((radio) => !radio.checked)).toBe(true);
  tick(NONE);
  press("Check my answers");

  expect(screen.getByRole("alert").textContent).toContain("Answer every health question");
  expect(fetchMock).not.toHaveBeenCalled();
});

test("taking isotretinoin now cannot be skipped, the other health questions can", () => {
  renderCheck(NOTHING_BEFORE);

  expect(within(group("Taking isotretinoin now?")).queryByLabelText("Skip")).toBeNull();
  expect(within(group("Pregnant, breastfeeding or trying?")).getByLabelText("Skip")).toBeDefined();
});

test("a full set of answers is sent as JSON and the result is passed on", async () => {
  const fetchMock = stubFetch(() => Promise.resolve(Response.json(RESULT)));
  const onResult = vi.fn();
  renderCheck(NOTHING_BEFORE, onResult);
  tick(NONE);
  answerEveryHealthQuestion();

  press("Check my answers");

  await vi.waitFor(() => expect(onResult).toHaveBeenCalledWith(RESULT));
  const [url, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
  expect(url).toBe("/api/safety/assessments");
  expect(init.method).toBe("POST");
  const body = sent(fetchMock);
  expect(Object.keys(body.warning_signs)).toHaveLength(12);
  expect(Object.values(body.warning_signs).every((answer) => answer === "no")).toBe(true);
  expect(body.health).toEqual({
    pregnant: "no",
    prescription: "no",
    isotretinoin_now: "no",
    isotretinoin_finished: "no",
    procedure: "no",
    conditions: { selected: [], skipped: false },
  });
});

test("a returning user is done in two clicks, and the last answers are sent again", async () => {
  const fetchMock = stubFetch(() => Promise.resolve(Response.json(RESULT)));
  renderCheck(EARLIER);

  tick(NONE);
  press("No, nothing new");

  await vi.waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(1));
  expect(sent(fetchMock).health).toEqual(HEALTH);
});

test("the last answers are shown, so the user knows what nothing new means", () => {
  renderCheck(EARLIER);

  const health = screen.getByRole("region", { name: "Your health answers" });
  expect(health.textContent).toContain("Yes: Pregnant, breastfeeding or trying; Eczema");
  expect(health.textContent).toContain("Skipped: Finished isotretinoin in the last 12 months");
  expect(health.textContent).toContain("Everything else: no");
});

test("when every last answer was no, that is what is shown", () => {
  const no = { pregnant: "no", prescription: "no", isotretinoin_now: "no" } as const;
  const health = {
    ...HEALTH,
    ...no,
    isotretinoin_finished: "no",
    conditions: { selected: [], skipped: false },
  } as const;
  renderCheck({ ...EARLIER, health: { ...health, conditions: { selected: [], skipped: false } } });

  const region = screen.getByRole("region", { name: "Your health answers" });
  expect(region.textContent).toContain("Last time you answered no to everything.");
});

test("something changed opens every health question, pre-filled, and the signs stay empty", () => {
  renderCheck(EARLIER);

  press("Yes, change them");

  const pregnant = within(group("Pregnant, breastfeeding or trying?"));
  expect((pregnant.getByLabelText("Yes") as HTMLInputElement).checked).toBe(true);
  expect(box("Eczema").checked).toBe(true);
  expect(screen.getByRole("button", { name: "Check my answers" })).toBeDefined();
  expect(screen.queryByRole("button", { name: "No, nothing new" })).toBeNull();
  for (const sign of WARNING_SIGNS) expect(box(sign.text).checked).toBe(false);
});

test("after 30 days every health question is open and pre-filled, except the warning signs", () => {
  renderCheck({ ...EARLIER, older_than_30_days: true });

  expect(screen.getByText(/more than 30 days/i)).toBeDefined();
  expect(screen.queryByRole("button", { name: "No, nothing new" })).toBeNull();
  const pregnant = within(group("Pregnant, breastfeeding or trying?"));
  expect((pregnant.getByLabelText("Yes") as HTMLInputElement).checked).toBe(true);
  for (const sign of WARNING_SIGNS) expect(box(sign.text).checked).toBe(false);
});

test("choosing conditions sends every one chosen, and skip sends skipped", async () => {
  const fetchMock = stubFetch(() => Promise.resolve(Response.json(RESULT)));
  renderCheck(NOTHING_BEFORE);
  tick(NONE);
  for (const legend of HEALTH_LEGENDS) choose(legend, "No");
  choose("Known skin condition?", "Yes, choose all that apply");
  tick("Eczema");
  tick("Rosacea");

  press("Check my answers");

  await vi.waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(1));
  expect(sent(fetchMock).health?.conditions).toEqual({
    selected: ["eczema", "rosacea"],
    skipped: false,
  });

  fetchMock.mockClear();
  await screen.findByRole("button", { name: "Check my answers" }); // the first request is over
  choose("Known skin condition?", "Skip");
  press("Check my answers");
  await vi.waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(1));
  expect(sent(fetchMock).health?.conditions).toEqual({ selected: [], skipped: true });
});

// Sending

test("a failed request is reported as unavailable, never as a result", async () => {
  stubFetch(() => Promise.reject(new TypeError("network down")));
  const onResult = vi.fn();
  const onUnavailable = vi.fn();
  renderCheck(EARLIER, onResult, onUnavailable);
  tick(NONE);

  press("No, nothing new");

  await vi.waitFor(() => expect(onUnavailable).toHaveBeenCalled());
  expect(onResult).not.toHaveBeenCalled();
});

test("the button shows a loading state and blocks a second click while waiting", async () => {
  let finish: (response: Response) => void = () => undefined;
  const fetchMock = stubFetch(
    () =>
      new Promise<Response>((resolve) => {
        finish = resolve;
      }),
  );
  renderCheck(EARLIER);
  tick(NONE);

  press("No, nothing new");

  const button = await screen.findByRole("button", { name: "Checking…" });
  expect((button as HTMLButtonElement).disabled).toBe(true);
  fireEvent.click(button);
  expect(fetchMock).toHaveBeenCalledTimes(1);
  finish(Response.json(RESULT));
  expect(await screen.findByRole("button", { name: "No, nothing new" })).toBeDefined();
});

// After a reaction

test("after a reaction the product question is in the list, and none covers it too", async () => {
  const fetchMock = stubFetch(() => Promise.resolve(Response.json(RESULT)));
  render(<SafetyCheck latest={EARLIER} askReaction onResult={vi.fn()} onUnavailable={vi.fn()} />);
  expect(box(PRODUCT_REACTION_SIGN).checked).toBe(false);

  tick(NONE);
  press("No, nothing new");

  await vi.waitFor(() => expect(fetchMock).toHaveBeenCalled());
  expect(sent(fetchMock).product_reaction).toBe("no");
});

test("a product reaction alone is sent as yes, and is not one of the twelve signs", async () => {
  const fetchMock = stubFetch(() => Promise.resolve(Response.json(RESULT)));
  render(<SafetyCheck latest={EARLIER} askReaction onResult={vi.fn()} onUnavailable={vi.fn()} />);

  tick(PRODUCT_REACTION_SIGN);
  press("Check my answers");

  await vi.waitFor(() => expect(fetchMock).toHaveBeenCalled());
  const body = sent(fetchMock);
  expect(body.product_reaction).toBe("yes");
  expect(Object.values(body.warning_signs)).toEqual(Array(12).fill("no"));
});

test("without a reaction the product question is not asked and not sent", async () => {
  const fetchMock = stubFetch(() => Promise.resolve(Response.json(RESULT)));
  renderCheck(EARLIER);
  expect(screen.queryByRole("checkbox", { name: PRODUCT_REACTION_SIGN })).toBeNull();

  tick(NONE);
  press("No, nothing new");

  await vi.waitFor(() => expect(fetchMock).toHaveBeenCalled());
  expect(sent(fetchMock)).not.toHaveProperty("product_reaction");
});
