import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { RoutineScreen } from "./routine";
import { SafetyFlow } from "./safety-flow";
import { SignedIn } from "./signed-in";

// The design refresh, step 2: product cards and the profile on its own page.

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const ITEM = {
  id: "item-1",
  label: "Gentle Gel Cleanser",
  source: "APP",
  category: "CLEANSER",
  time_of_day: "BOTH",
  status: "PATCH_TESTING",
  product_id: "p-1",
  ingredients_readable: true,
  ingredient_count: 9,
  plan_id: null,
  plan_order: null,
  patch_started_at: "2026-12-10T08:00:00Z",
  patch_day: 3,
  patch_done: false,
  in_use_since: null,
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
  sample_catalogue: false,
};
const NO_PROFILE = {
  profile: null,
  version: null,
  suggested_weather: "cool_dry",
  common_allergens: ["Fragrance"],
};
const PROFILE_REQUIRED = Response.json(
  {
    code: "profile_required",
    message: "Please fill in your profile first.",
    next_action: "Open your profile.",
  },
  { status: 409 },
);
const LIST = { label: ITEM.label, readable: false, ingredients: [], note: "", lookup_links: [] };

function stub(answers: Record<string, object>) {
  const all: Record<string, object> = {
    "GET /api/routine": ROUTINE,
    "GET /api/profile": NO_PROFILE,
    "GET /api/checkins/due": [],
    "GET /api/reactions": [],
    "GET /api/reactions/form": {
      signs: [{ id: "face_swelling", label: "Swelling of the face", emergency: true }],
      symptoms: ["redness"],
      onsets: ["hours"],
      advice: [],
      not_a_diagnosis: "This is not a diagnosis.",
    },
    "GET /api/safety/form": { product_reaction_required: false },
    "GET /api/safety/answers/latest": {
      answered_at: null,
      older_than_30_days: false,
      health: null,
    },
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

function showRoutine(items: object[]): void {
  stub({
    "GET /api/routine": { ...ROUTINE, items },
    "GET /api/routine/items/item-1/ingredients": LIST,
  });
  render(<RoutineScreen onSearch={vi.fn()} onScratch={vi.fn()} onReaction={vi.fn()} />);
}

function showApp(answers: Record<string, object> = {}) {
  const fetchMock = stub(answers);
  render(<SignedIn user={{ email: "a@example.com" } as never} onLeft={vi.fn()} />);
  return fetchMock;
}

test("a patch test shows how far it is; a product in use has no bar", async () => {
  const inUse = { ...ITEM, id: "item-2", label: "Day Cream", status: "IN_USE", patch_day: null };
  showRoutine([ITEM, inUse]);

  const bar = within(await screen.findByRole("article", { name: ITEM.label })).getByRole(
    "progressbar",
    { name: "Patch test progress" },
  ) as HTMLProgressElement;
  expect([bar.value, bar.max]).toEqual([3, 7]);
  const other = screen.getByRole("article", { name: "Day Cream" });
  expect(within(other).queryByRole("progressbar")).toBeNull();
  expect(within(other).getByText("In use")).toBeDefined();
});

test("a long patch test never shows more than a full bar", async () => {
  showRoutine([{ ...ITEM, patch_day: 12, patch_done: true }]);

  const bar = (await screen.findByRole("progressbar")) as HTMLProgressElement;
  expect(bar.value).toBe(bar.max);
});

test("ingredients and the stop question open right below their own product", async () => {
  showRoutine([ITEM, { ...ITEM, id: "item-2", label: "Day Cream" }]);
  const card = await screen.findByRole("article", { name: ITEM.label });

  fireEvent.click(within(card).getByRole("button", { name: "Stop using" }));
  expect(card.nextElementSibling?.getAttribute("aria-label")).toBe("Stop using");
  fireEvent.click(screen.getByRole("button", { name: "Keep using it" }));

  fireEvent.click(within(card).getByRole("button", { name: "Ingredients" }));
  expect(card.nextElementSibling?.getAttribute("aria-label")).toBe("Ingredients");
});

test("the profile has its own page, opened from the account menu", async () => {
  showApp();
  expect(await screen.findByRole("button", { name: "Check my answers" })).toBeDefined();
  expect(screen.queryByText("Your skin profile")).toBeNull();

  fireEvent.click(screen.getByRole("button", { name: "Account menu" }));
  fireEvent.click(screen.getByRole("button", { name: "My skin profile" }));

  expect(await screen.findByRole("button", { name: "Save profile" })).toBeDefined();
  expect(screen.queryByRole("button", { name: "Check my answers" })).toBeNull();
  expect(screen.queryByRole("button", { name: "Log out" })).toBeNull(); // the menu closed
});

test("a search without a profile leads to the profile, and back to the same search", async () => {
  const fetchMock = showApp({ "POST /api/searches": PROFILE_REQUIRED });
  fireEvent.click(screen.getByRole("button", { name: "My routine" }));
  fireEvent.click(await screen.findByRole("button", { name: "Find a sunscreen" }));

  fireEvent.click(await screen.findByRole("button", { name: "Open my skin profile" }));
  expect(await screen.findByText("Your skin profile")).toBeDefined();
  fireEvent.click(screen.getByRole("button", { name: "Back to my search" }));

  await screen.findByRole("button", { name: "Open my skin profile" });
  const searches = fetchMock.mock.calls.filter(([url]) => url === "/api/searches");
  expect(searches).toHaveLength(2);
  expect(searches[1]?.[1]?.body).toBe(searches[0]?.[1]?.body);
});

async function assess(outcome: string, onProfile: (() => void) | null): Promise<void> {
  const health = {
    pregnant: "no",
    prescription: "no",
    isotretinoin_now: "no",
    isotretinoin_finished: "no",
    procedure: "no",
    conditions: { selected: [], skipped: false },
  };
  stub({
    "GET /api/safety/answers/latest": {
      answered_at: "2026-12-20T08:00:00Z",
      older_than_30_days: false,
      health,
    },
    "POST /api/safety/assessments": {
      outcome,
      saved: true,
      rules_version: "test",
      findings: [],
      what_to_bring: [],
      exclusions: { notes: [] },
    },
  });
  render(<SafetyFlow onHaveRoutine={vi.fn()} onScratch={vi.fn()} onProfile={onProfile} />);
  const signs = within(await screen.findByRole("region", { name: "Warning signs" }));
  for (const no of signs.getAllByLabelText("No")) fireEvent.click(no);
  fireEvent.click(screen.getByRole("button", { name: "Check my answers" }));
}

test("after a pass, a user without a profile is asked to fill it in", async () => {
  const onProfile = vi.fn();
  await assess("PROCEED", onProfile);

  fireEvent.click(await screen.findByRole("button", { name: "Open my skin profile" }));
  expect(onProfile).toHaveBeenCalled();
});

test("a user with a profile is not asked for it", async () => {
  await assess("PROCEED", null);

  expect(await screen.findByRole("button", { name: "I have a routine" })).toBeDefined();
  expect(screen.queryByRole("button", { name: "Open my skin profile" })).toBeNull();
});

test("a stop screen never points to the profile or to products", async () => {
  await assess("EMERGENCY", vi.fn());

  expect(
    await screen.findByText("Go to the nearest hospital emergency department now. Do not wait."),
  ).toBeDefined();
  expect(screen.queryByRole("button", { name: "Open my skin profile" })).toBeNull();
});

test("the reaction page shows no patch-test banner: the product may just have been stopped", async () => {
  showApp();
  expect(await screen.findByText(/Patch test: day 3/)).toBeDefined();

  fireEvent.click(screen.getByRole("button", { name: "Having a reaction?" }));

  expect(await screen.findByRole("button", { name: "Swelling of the face" })).toBeDefined();
  expect(screen.queryByText(/Patch test: day 3/)).toBeNull();
});
