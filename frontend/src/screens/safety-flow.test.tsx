import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { SafetyFlow } from "./safety-flow";
import { WARNING_SIGNS } from "./safety-check";

const EMERGENCY = "Go to the nearest hospital emergency department now. Do not wait.";
const FAIL_CLOSED =
  "We cannot check safety right now. If you have swelling of the face or lips, trouble breathing or an eye injury, go to the nearest hospital emergency department now.";
const EARLIER = {
  answered_at: "2026-12-10T08:00:00Z",
  older_than_30_days: false,
  health: {
    pregnant: "no",
    prescription: "no",
    isotretinoin_now: "no",
    isotretinoin_finished: "no",
    procedure: "no",
    conditions: { selected: [], skipped: false },
  },
};
const NO_EXCLUSIONS = {
  excluded_tags: [],
  no_targeted_actives: false,
  prefer_mineral_sunscreen: false,
  prefer_pregnancy_preferred: false,
  notes: [],
};

function result(outcome: string, extra: Record<string, unknown> = {}) {
  return {
    outcome,
    saved: true,
    rules_version: "test",
    findings: [],
    what_to_bring: [],
    exclusions: NO_EXCLUSIONS,
    ...extra,
  };
}

const onHaveRoutine = vi.fn();
const onScratch = vi.fn();

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  onHaveRoutine.mockClear();
  onScratch.mockClear();
});

function stubApi(assessment: () => Promise<Response>, latest = EARLIER) {
  const fetchMock = vi.fn((url: string) => {
    if (url === "/api/safety/answers/latest") return Promise.resolve(Response.json(latest));
    if (url === "/api/safety/form") {
      return Promise.resolve(Response.json({ product_reaction_required: false }));
    }
    return assessment();
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

async function answerAndSubmit(yes?: string): Promise<void> {
  await screen.findByRole("button", { name: "Check my answers" });
  for (const sign of WARNING_SIGNS) {
    const answer = sign.text === yes ? "Yes" : "No";
    fireEvent.click(within(screen.getByRole("group", { name: sign.text })).getByLabelText(answer));
  }
  fireEvent.click(screen.getByRole("button", { name: "Check my answers" }));
}

function expectNoPhoneNumber(): void {
  expect(document.body.textContent).not.toMatch(/\d{3,}/);
  expect(document.body.textContent).not.toContain("999");
}

test("an emergency result shows the hospital instruction and no phone number", async () => {
  stubApi(() => Promise.resolve(Response.json(result("EMERGENCY"))));
  render(<SafetyFlow onHaveRoutine={onHaveRoutine} onScratch={onScratch} />);

  await answerAndSubmit(WARNING_SIGNS[0]?.text);

  expect(await screen.findByText(EMERGENCY)).toBeDefined();
  expectNoPhoneNumber();
  expect(screen.queryByRole("button", { name: /routine/i })).toBeNull();
});

test("after an emergency the only way back is to answer the questions again, with the signs empty", async () => {
  stubApi(() => Promise.resolve(Response.json(result("EMERGENCY"))));
  render(<SafetyFlow onHaveRoutine={onHaveRoutine} onScratch={onScratch} />);
  await answerAndSubmit(WARNING_SIGNS[0]?.text);
  await screen.findByText(EMERGENCY);

  fireEvent.click(screen.getByRole("button", { name: "Answer the questions again" }));

  const form = await screen.findByRole("button", { name: "Check my answers" });
  expect(form).toBeDefined();
  for (const sign of WARNING_SIGNS) {
    const radios = within(screen.getByRole("group", { name: sign.text })).getAllByRole("radio");
    expect(radios.every((radio) => !(radio as HTMLInputElement).checked)).toBe(true);
  }
});

test("an emergency still shows when it could not be saved, and says so", async () => {
  stubApi(() => Promise.resolve(Response.json(result("EMERGENCY", { saved: false }))));
  render(<SafetyFlow onHaveRoutine={onHaveRoutine} onScratch={onScratch} />);

  await answerAndSubmit(WARNING_SIGNS[0]?.text);

  expect(await screen.findByText(EMERGENCY)).toBeDefined();
  expect(screen.getByText(/could not save/i)).toBeDefined();
});

test("a dermatologist result shows the reason, what to bring and that it is not a diagnosis", async () => {
  const body = result("SEE_DERMATOLOGIST", {
    findings: [
      { rule_id: "R-DERM-03", message: "A mole that has changed needs a doctor's check." },
    ],
    what_to_bring: ["A list of the products you use"],
  });
  stubApi(() => Promise.resolve(Response.json(body)));
  render(<SafetyFlow onHaveRoutine={onHaveRoutine} onScratch={onScratch} />);

  await answerAndSubmit(
    "A mole that changed, bleeds or is crusty, or a new mark that has not gone after a few weeks?",
  );

  expect(await screen.findByText("A mole that has changed needs a doctor's check.")).toBeDefined();
  expect(screen.getByText("A list of the products you use")).toBeDefined();
  expect(screen.getByText(/not a diagnosis/i)).toBeDefined();
  expect(screen.queryByRole("button", { name: /routine/i })).toBeNull();
  expectNoPhoneNumber();
});

test("a caution result lists what is excluded and why, then offers the two buttons", async () => {
  const body = result("PROCEED_WITH_CAUTION", {
    findings: [{ rule_id: "R-PREG-01", message: "No retinoids or hydroquinone while pregnant." }],
    exclusions: {
      ...NO_EXCLUSIONS,
      excluded_tags: ["RETINOID", "HYDROQUINONE"],
      notes: ["Ask your doctor before using a new product."],
    },
  });
  stubApi(() => Promise.resolve(Response.json(body)));
  render(<SafetyFlow onHaveRoutine={onHaveRoutine} onScratch={onScratch} />);

  await answerAndSubmit();

  expect(await screen.findByText("No retinoids or hydroquinone while pregnant.")).toBeDefined();
  expect(screen.getByText("Retinoids")).toBeDefined();
  expect(screen.getByText("Hydroquinone")).toBeDefined();
  expect(screen.getByText("Ask your doctor before using a new product.")).toBeDefined();
  fireEvent.click(screen.getByRole("button", { name: "Continue" }));
  expect(screen.getByRole("button", { name: "I have a routine" })).toBeDefined();
  expect(screen.getByRole("button", { name: "Start from scratch" })).toBeDefined();
});

test("a proceed result goes straight to the two buttons; I have a routine opens it", async () => {
  stubApi(() => Promise.resolve(Response.json(result("PROCEED"))));
  render(<SafetyFlow onHaveRoutine={onHaveRoutine} onScratch={onScratch} />);

  await answerAndSubmit();

  fireEvent.click(await screen.findByRole("button", { name: "I have a routine" }));
  expect(onHaveRoutine).toHaveBeenCalledTimes(1);
  expect(onScratch).not.toHaveBeenCalled();
});

test("start from scratch opens the from-scratch search", async () => {
  stubApi(() => Promise.resolve(Response.json(result("PROCEED"))));
  render(<SafetyFlow onHaveRoutine={onHaveRoutine} onScratch={onScratch} />);

  await answerAndSubmit();

  fireEvent.click(await screen.findByRole("button", { name: "Start from scratch" }));
  expect(onScratch).toHaveBeenCalledTimes(1);
});

test.each([
  ["the API cannot be reached", () => Promise.reject(new TypeError("network down"))],
  [
    "the API answers with an error",
    () =>
      Promise.resolve(
        Response.json(
          { code: "safety_check_unavailable", message: "x", next_action: "y" },
          { status: 503 },
        ),
      ),
  ],
  [
    "the API answers with something that is not JSON",
    () => Promise.resolve(new Response("<html>", { status: 502 })),
  ],
])(
  "when %s the fail-closed text with the hospital instruction is shown",
  async (_name, failure) => {
    stubApi(failure);
    render(<SafetyFlow onHaveRoutine={onHaveRoutine} onScratch={onScratch} />);

    await answerAndSubmit();

    expect(await screen.findByText(FAIL_CLOSED)).toBeDefined();
    expectNoPhoneNumber();
    expect(screen.queryByRole("button", { name: /routine/i })).toBeNull();
    expect(screen.queryByText("Status: ok")).toBeNull();
  },
);

test("the fail-closed screen lets the user try again", async () => {
  stubApi(() => Promise.reject(new TypeError("network down")));
  render(<SafetyFlow onHaveRoutine={onHaveRoutine} onScratch={onScratch} />);
  await answerAndSubmit();
  await screen.findByText(FAIL_CLOSED);

  fireEvent.click(screen.getByRole("button", { name: "Try again" }));

  expect(await screen.findByRole("button", { name: "Check my answers" })).toBeDefined();
});

test("when the earlier answers cannot be loaded the fail-closed text is shown", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(() => Promise.reject(new TypeError("network down"))),
  );
  render(<SafetyFlow onHaveRoutine={onHaveRoutine} onScratch={onScratch} />);

  expect(await screen.findByText(FAIL_CLOSED)).toBeDefined();
});
