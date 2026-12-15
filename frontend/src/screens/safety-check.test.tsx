import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { LatestAnswers } from "../api/client";
import { SafetyCheck, WARNING_SIGNS } from "./safety-check";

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

function answerEveryWarningSign(answer = "No"): void {
  for (const sign of WARNING_SIGNS) choose(sign.text, answer);
}

function answerEveryHealthQuestion(): void {
  for (const legend of HEALTH_LEGENDS) choose(legend, "No");
  choose("Known skin condition?", "None");
}

function submit(): void {
  fireEvent.click(screen.getByRole("button", { name: "Check my answers" }));
}

test("there are twelve warning-sign questions, and none is answered when the form opens", () => {
  renderCheck(EARLIER);

  expect(WARNING_SIGNS).toHaveLength(12);
  for (const sign of WARNING_SIGNS) {
    const radios = within(group(sign.text)).getAllByRole("radio") as HTMLInputElement[];
    expect(radios.map((radio) => radio.labels?.[0]?.textContent?.trim())).toEqual(["Yes", "No"]);
    expect(radios.every((radio) => !radio.checked)).toBe(true);
  }
});

test("a warning sign cannot be skipped and the isotretinoin-now question cannot be skipped", () => {
  renderCheck(NOTHING_BEFORE);

  for (const sign of WARNING_SIGNS) {
    expect(within(group(sign.text)).queryByLabelText("Skip")).toBeNull();
  }
  expect(within(group("Taking isotretinoin now?")).queryByLabelText("Skip")).toBeNull();
  expect(within(group("Pregnant, breastfeeding or trying?")).getByLabelText("Skip")).toBeDefined();
});

test("the form cannot be sent until every warning sign is answered", () => {
  const fetchMock = stubFetch(() => Promise.resolve(Response.json(RESULT)));
  renderCheck(EARLIER);

  submit();
  expect(screen.getByRole("alert").textContent).toContain("Answer every");

  for (const sign of WARNING_SIGNS.slice(0, 11)) choose(sign.text, "No");
  submit();

  expect(screen.getByRole("alert").textContent).toContain("Answer every");
  expect(fetchMock).not.toHaveBeenCalled();
});

test("the form cannot be sent until the health questions are answered when nothing is pre-filled", () => {
  const fetchMock = stubFetch(() => Promise.resolve(Response.json(RESULT)));
  renderCheck(NOTHING_BEFORE);
  answerEveryWarningSign();

  submit();

  expect(screen.getByRole("alert").textContent).toContain("Answer every");
  expect(fetchMock).not.toHaveBeenCalled();
});

test("a full set of answers is sent as JSON and the result is passed on", async () => {
  const fetchMock = stubFetch(() => Promise.resolve(Response.json(RESULT)));
  const onResult = vi.fn();
  renderCheck(NOTHING_BEFORE, onResult);
  answerEveryWarningSign();
  answerEveryHealthQuestion();

  submit();

  await vi.waitFor(() => expect(onResult).toHaveBeenCalledWith(RESULT));
  const [url, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
  expect(url).toBe("/api/safety/assessments");
  expect(init.method).toBe("POST");
  const body = JSON.parse(init.body as string) as Record<string, Record<string, unknown>>;
  expect(Object.keys(body.warning_signs ?? {})).toHaveLength(12);
  expect(Object.values(body.warning_signs ?? {}).every((answer) => answer === "no")).toBe(true);
  expect(body.health).toEqual({
    pregnant: "no",
    prescription: "no",
    isotretinoin_now: "no",
    isotretinoin_finished: "no",
    procedure: "no",
    conditions: { selected: [], skipped: false },
  });
});

test("a yes to a warning sign is sent as yes", async () => {
  const fetchMock = stubFetch(() =>
    Promise.resolve(Response.json({ ...RESULT, outcome: "EMERGENCY" })),
  );
  renderCheck(EARLIER);
  answerEveryWarningSign();
  choose(WARNING_SIGNS[0]?.text ?? "", "Yes");

  submit();

  await vi.waitFor(() => expect(fetchMock).toHaveBeenCalled());
  const [, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
  const body = JSON.parse(init.body as string) as { warning_signs: Record<string, string> };
  expect(Object.values(body.warning_signs).filter((answer) => answer === "yes")).toHaveLength(1);
});

test("a failed request is reported as unavailable, never as a result", async () => {
  stubFetch(() => Promise.reject(new TypeError("network down")));
  const onResult = vi.fn();
  const onUnavailable = vi.fn();
  renderCheck(EARLIER, onResult, onUnavailable);
  answerEveryWarningSign();

  submit();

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
  answerEveryWarningSign();

  submit();

  const button = await screen.findByRole("button", { name: "Checking…" });
  expect((button as HTMLButtonElement).disabled).toBe(true);
  fireEvent.click(button);
  expect(fetchMock).toHaveBeenCalledTimes(1);
  finish(Response.json(RESULT));
  expect(await screen.findByRole("button", { name: "Check my answers" })).toBeDefined();
});

test("health answers from last time are pre-filled and folded away", () => {
  const { container } = render(
    <SafetyCheck latest={EARLIER} onResult={vi.fn()} onUnavailable={vi.fn()} />,
  );

  const details = container.querySelector("details");
  expect(details?.open).toBe(false);
  expect(
    (within(group("Pregnant, breastfeeding or trying?")).getByLabelText("Yes") as HTMLInputElement)
      .checked,
  ).toBe(true);
  expect(
    (
      within(group("Finished isotretinoin in the last 12 months?")).getByLabelText(
        "Skip",
      ) as HTMLInputElement
    ).checked,
  ).toBe(true);
  expect((screen.getByLabelText("Eczema") as HTMLInputElement).checked).toBe(true);
});

test("'Is there anything new?' opens every health question", () => {
  const { container } = render(
    <SafetyCheck latest={EARLIER} onResult={vi.fn()} onUnavailable={vi.fn()} />,
  );

  fireEvent.click(screen.getByRole("button", { name: "Is there anything new?" }));

  expect(container.querySelector("details")?.open).toBe(true);
  for (const sign of WARNING_SIGNS) {
    const radios = within(group(sign.text)).getAllByRole("radio") as HTMLInputElement[];
    expect(radios.every((radio) => !radio.checked)).toBe(true);
  }
});

test("after 30 days every section is open and pre-filled, except the warning signs", () => {
  const stale: LatestAnswers = { ...EARLIER, older_than_30_days: true };
  const { container } = render(
    <SafetyCheck latest={stale} onResult={vi.fn()} onUnavailable={vi.fn()} />,
  );

  expect(container.querySelector("details")?.open).toBe(true);
  expect(screen.getByText(/more than 30 days/i)).toBeDefined();
  expect(
    (within(group("Pregnant, breastfeeding or trying?")).getByLabelText("Yes") as HTMLInputElement)
      .checked,
  ).toBe(true);
  for (const sign of WARNING_SIGNS) {
    const radios = within(group(sign.text)).getAllByRole("radio") as HTMLInputElement[];
    expect(radios.every((radio) => !radio.checked)).toBe(true);
  }
});

test("a first-time user sees the health questions open and nothing pre-filled", () => {
  const { container } = render(
    <SafetyCheck latest={NOTHING_BEFORE} onResult={vi.fn()} onUnavailable={vi.fn()} />,
  );

  expect(container.querySelector("details")?.open).toBe(true);
  expect(screen.queryByRole("button", { name: "Is there anything new?" })).toBeNull();
  expect(
    (
      within(group("Pregnant, breastfeeding or trying?")).getAllByRole(
        "radio",
      ) as HTMLInputElement[]
    ).every((radio) => !radio.checked),
  ).toBe(true);
});

test("choosing conditions sends every one chosen, and skip sends skipped", async () => {
  const fetchMock = stubFetch(() => Promise.resolve(Response.json(RESULT)));
  renderCheck(NOTHING_BEFORE);
  answerEveryWarningSign();
  for (const legend of HEALTH_LEGENDS) choose(legend, "No");
  choose("Known skin condition?", "Yes, choose all that apply");
  fireEvent.click(screen.getByLabelText("Eczema"));
  fireEvent.click(screen.getByLabelText("Rosacea"));

  submit();

  await vi.waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(1));
  const [, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
  const body = JSON.parse(init.body as string) as { health: { conditions: unknown } };
  expect(body.health.conditions).toEqual({ selected: ["eczema", "rosacea"], skipped: false });

  fetchMock.mockClear();
  await screen.findByRole("button", { name: "Check my answers" }); // the first request is over
  choose("Known skin condition?", "Skip");
  submit();
  await vi.waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(1));
  const [, again] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
  const second = JSON.parse(again.body as string) as { health: { conditions: unknown } };
  expect(second.health.conditions).toEqual({ selected: [], skipped: true });
});
