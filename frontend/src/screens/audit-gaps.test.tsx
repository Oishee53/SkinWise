import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { StrictMode } from "react";
import { afterEach, expect, test, vi } from "vitest";

import { CheckinScreen } from "./checkin";
import { ReactionScreen } from "./reaction";
import { Results } from "./results";
import { RoutineScreen } from "./routine";
import { SignedIn } from "./signed-in";

// Gaps found in the audit of 2026-12-23 (slices 6b, 6c, 7a and 7b).

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

const HOSPITAL = "Go to the nearest hospital emergency department now. Do not wait.";

const ITEM = {
  id: "item-1",
  label: "COSRX Gentle Gel Cleanser",
  source: "APP",
  category: "CLEANSER",
  time_of_day: "BOTH",
  status: "IN_USE",
  product_id: "p-1",
  ingredients_readable: true,
  ingredient_count: 9,
  plan_id: null,
  plan_order: null,
  patch_started_at: null,
  patch_day: null,
  patch_done: false,
  in_use_since: "2026-12-10T08:00:00Z",
  stopped_at: null,
  replaces_item_id: null,
};
const ROUTINE = {
  items: [ITEM],
  findings: [],
  unknown_item_ids: [],
  strong_active_allowed: true,
  offer_scratch: false,
  is_empty: false,
  warnings: [],
  warnings_based_on: null,
  warnings_note: null,
  sample_catalogue: true,
};
const SWELLING = { id: "face_swelling", label: "Swelling of the face", emergency: true };
const BLISTERS = { id: "product_reaction", label: "Blisters where applied", emergency: false };
const FORM = {
  signs: [SWELLING, BLISTERS],
  symptoms: ["stinging", "redness"],
  onsets: ["minutes", "hours", "days"],
  advice: ["Wash the product off and stop using it."],
  not_a_diagnosis: "This is not a diagnosis.",
};
const REPORT = {
  id: "r-1",
  message: null,
  routine_item_id: null as string | null,
  product_label: null as string | null,
  symptoms: [] as string[],
  onset: null,
  strength: null,
  eased_after_washing: null,
  red_flag: false,
  red_flag_rule_id: null,
  question_waiting: false,
  waiting_signs: [] as (typeof SWELLING)[],
  read_by: "PICK",
  created_at: "2026-12-20T08:00:00Z",
};
const WAITING = { ...REPORT, question_waiting: true, waiting_signs: [SWELLING] };
const STOP = {
  rule_id: "R-EMG-01",
  outcome: "EMERGENCY",
  message: "Swelling of the face can be an emergency.",
  what_to_bring: [],
};
const RESULT = {
  report: REPORT,
  stop: null,
  notice: null,
  advice: FORM.advice,
  not_a_diagnosis: "",
};
const stopped = (label: string | null) => ({
  ...RESULT,
  kind: "stop",
  stop: STOP,
  report: { ...REPORT, red_flag: true, product_label: label, routine_item_id: label && "item-1" },
});
const RECORDED = {
  ...RESULT,
  kind: "recorded",
  report: {
    ...REPORT,
    routine_item_id: "item-1",
    product_label: ITEM.label,
    symptoms: ["redness"],
  },
};
const SEARCH = {
  id: "s-1",
  mode: "REPLACE",
  category: "CLEANSER",
  replaces_item_id: null,
  status: "NO_MATCH",
  failure_reason: "No safe match within your limits.",
  ai_used: false,
  banners: [],
  compose_reason: null,
  empty_slots: {},
  agent_steps: [],
  expired: false,
  created_at: "2026-12-20T08:00:00Z",
  recommendations: [],
};

type Answer = object | Response | Error;

/** Answers by "METHOD path"; the form and the routine are always there. */
function stub(answers: Record<string, Answer>) {
  const all: Record<string, Answer> = {
    "GET /api/reactions/form": FORM,
    "GET /api/routine": ROUTINE,
    ...answers,
  };
  const fetchMock = vi.fn((url: string, init?: RequestInit) => {
    const answer = all[`${init?.method ?? "GET"} ${url}`];
    if (answer instanceof Error) return Promise.reject(answer);
    if (answer instanceof Response) return Promise.resolve(answer.clone());
    return Promise.resolve(Response.json(answer ?? {}));
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

function bodies(fetchMock: ReturnType<typeof stub>, method: string, path: string): unknown[] {
  return fetchMock.mock.calls
    .filter(([url, init]) => url === path && (init?.method ?? "GET") === method)
    .map(([, init]) => JSON.parse(String(init?.body ?? "{}")) as unknown);
}

const refused = (code: string) =>
  Response.json({ code, message: "Refused.", next_action: "Do this." }, { status: 403 });

function reaction(waiting: typeof WAITING | null = null) {
  const onFindAnother = vi.fn();
  render(
    <ReactionScreen
      itemId={null}
      waiting={waiting as never}
      onDone={vi.fn()}
      onFindAnother={onFindAnother}
    />,
  );
  return onFindAnother;
}

test("a tapped warning sign shows the stop screen even when it cannot be saved", async () => {
  stub({ "POST /api/reactions": new TypeError("network down") });
  reaction();

  fireEvent.click(await screen.findByRole("button", { name: SWELLING.label }));

  expect(await screen.findByText(HOSPITAL)).toBeDefined();
  expect(screen.getByText(/could not save/i)).toBeDefined();
  expect(screen.queryByText(/^We stopped/)).toBeNull();
});

test("a check-in warning sign shows the stop screen even when it cannot be saved", async () => {
  stub({ "POST /api/checkins/c-1": new TypeError("network down") });
  const checkin = { id: "c-1", item: ITEM, sequence: 1, due_at: "" };
  render(
    <CheckinScreen
      checkin={checkin as never}
      onOpenReaction={vi.fn()}
      onFindAnother={vi.fn()}
      onDone={vi.fn()}
    />,
  );

  fireEvent.click(await screen.findByRole("button", { name: SWELLING.label }));

  expect(await screen.findByText(HOSPITAL)).toBeDefined();
  expect(screen.getByText(/could not save/i)).toBeDefined();
});

test("a check-in cannot skip the warning signs when they do not load", async () => {
  stub({ "GET /api/reactions/form": new TypeError("network down") });
  const checkin = { id: "c-1", item: ITEM, sequence: 1, due_at: "" };
  render(
    <CheckinScreen
      checkin={checkin as never}
      onOpenReaction={vi.fn()}
      onFindAnother={vi.fn()}
      onDone={vi.fn()}
    />,
  );

  await screen.findByRole("alert");
  expect(screen.queryByRole("button", { name: "None of these" })).toBeNull();
  expect(screen.getByText(/nearest hospital emergency department/)).toBeDefined();
});

test("a stop without a product does not claim one was stopped, and asks which it was", async () => {
  const fetchMock = stub({
    "POST /api/reactions": stopped(null),
    "PATCH /api/reactions/r-1": stopped(ITEM.label),
  });
  reaction();
  fireEvent.click(await screen.findByRole("button", { name: SWELLING.label }));
  await screen.findByText(HOSPITAL);
  expect(screen.queryByText(/^We stopped/)).toBeNull();

  fireEvent.change(screen.getByLabelText(/Which product was it/), { target: { value: "item-1" } });
  fireEvent.click(screen.getByRole("button", { name: "Stop this product" }));

  expect(
    await screen.findByText(`We stopped ${ITEM.label} and will not suggest it again.`),
  ).toBeDefined();
  expect(screen.getByText(HOSPITAL)).toBeDefined();
  expect(bodies(fetchMock, "PATCH", "/api/reactions/r-1")).toEqual([{ item_id: "item-1" }]);
});

test("a waiting safety question opens again, with the hospital instruction", async () => {
  stub({});
  reaction(WAITING);

  expect(await screen.findByText("One safety question first")).toBeDefined();
  expect(screen.getByText(SWELLING.label)).toBeDefined();
  expect(screen.getByText(/nearest hospital emergency department/)).toBeDefined();
});

test("before sending, the screen says the message is saved and read by an AI", async () => {
  stub({});
  reaction();

  expect(await screen.findByText(/saved.*delete it.*AI service/)).toBeDefined();
});

test("a saved report can be changed, deleted, made worse, or lead to another product", async () => {
  const fetchMock = stub({
    "POST /api/reactions": RECORDED,
    "DELETE /api/reactions/r-1": new Response(null, { status: 204 }),
  });
  const onFindAnother = reaction();
  fireEvent.change(await screen.findByLabelText(/In your own words/), {
    target: { value: "red cheeks" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Send" }));

  fireEvent.click(await screen.findByRole("button", { name: "Find another product" }));
  expect(onFindAnother).toHaveBeenCalledWith("CLEANSER", "item-1");

  fireEvent.click(screen.getByRole("button", { name: "It is getting worse" }));
  await waitFor(() =>
    expect(bodies(fetchMock, "POST", "/api/reactions")).toContainEqual({
      warning_sign: "product_reaction",
      item_id: "item-1",
    }),
  );

  fireEvent.click(await screen.findByRole("button", { name: "Change" }));
  expect(screen.getByRole<HTMLInputElement>("checkbox", { name: "Redness" }).checked).toBe(true);
  fireEvent.click(screen.getByRole("button", { name: "Back" }));

  fireEvent.click(screen.getByRole("button", { name: "Delete this report" }));
  expect(await screen.findByText("Report deleted.")).toBeDefined();
});

test("a waiting question and a running patch test are shown after login", async () => {
  const testing = { ...ITEM, status: "PATCH_TESTING", patch_day: 3 };
  stub({
    "GET /api/reactions": [WAITING],
    "GET /api/checkins/due": [],
    "GET /api/profile": new TypeError("not needed here"),
    "GET /api/safety/answers/latest": new TypeError("not needed here"),
    "GET /api/routine": { ...ROUTINE, items: [testing] },
  });
  render(<SignedIn user={{ email: "a@example.com" } as never} onLeft={vi.fn()} />);

  expect(await screen.findByText(/Patch test: day 3/)).toBeDefined();
  fireEvent.click(await screen.findByRole("button", { name: "Answer the safety question" }));
  expect(await screen.findByText("One safety question first")).toBeDefined();
});

test("a search blocked by a waiting question leads to that question", async () => {
  stub({ "POST /api/searches": refused("reaction_question_waiting") });
  const onQuestion = vi.fn();
  render(
    <Results
      request={{ mode: "SCRATCH" }}
      onSafetyCheck={vi.fn()}
      onQuestion={onQuestion}
      onProfile={vi.fn()}
      onStarted={vi.fn()}
    />,
  );

  fireEvent.click(await screen.findByRole("button", { name: "Answer the safety question" }));
  expect(onQuestion).toHaveBeenCalled();
});

test("one search is sent, also in React's strict mode, with time for the AI", async () => {
  const timeout = vi.spyOn(AbortSignal, "timeout");
  const fetchMock = stub({ "POST /api/searches": SEARCH });
  render(
    <StrictMode>
      <Results
        request={{ mode: "REPLACE", category: "CLEANSER", replacesItemId: null }}
        onSafetyCheck={vi.fn()}
        onQuestion={vi.fn()}
        onProfile={vi.fn()}
        onStarted={vi.fn()}
      />
    </StrictMode>,
  );

  expect(await screen.findByText(SEARCH.failure_reason)).toBeDefined();
  expect(bodies(fetchMock, "POST", "/api/searches")).toHaveLength(1);
  // The API may use 30 s for the shortlists and 2 x 30 s to compose.
  expect(Math.max(...timeout.mock.calls.map(([ms]) => ms))).toBeGreaterThan(90_000);
});

test("a check-in that stops the product offers to find another", async () => {
  stub({
    "POST /api/checkins/c-1": { step: "find_another", message: "We stopped it.", stop: null },
  });
  const onFindAnother = vi.fn();
  const checkin = { id: "c-1", item: ITEM, sequence: 1, due_at: "" };
  render(
    <CheckinScreen
      checkin={checkin as never}
      onOpenReaction={vi.fn()}
      onFindAnother={onFindAnother}
      onDone={vi.fn()}
    />,
  );
  fireEvent.click(await screen.findByRole("button", { name: "None of these" }));
  fireEvent.click(screen.getByRole("button", { name: "I stopped using it" }));

  fireEvent.click(await screen.findByRole("button", { name: "Find another product" }));
  expect(onFindAnother).toHaveBeenCalledWith("CLEANSER", "item-1");
});

test("a stopped product offers another one, until it has been replaced", async () => {
  const gone = { ...ITEM, status: "STOPPED" };
  const replaced = { ...gone, id: "item-2", label: "Old Foam" };
  const newer = { ...ITEM, id: "item-3", label: "New Foam", replaces_item_id: "item-2" };
  stub({ "GET /api/routine": { ...ROUTINE, items: [gone, replaced, newer] } });
  const onSearch = vi.fn();
  render(<RoutineScreen onSearch={onSearch} onScratch={vi.fn()} onReaction={vi.fn()} />);

  fireEvent.click(await screen.findByRole("button", { name: `Find another for ${ITEM.label}` }));
  expect(onSearch).toHaveBeenCalledWith("CLEANSER", "item-1");
  expect(screen.queryByRole("button", { name: "Find another for Old Foam" })).toBeNull();
});
