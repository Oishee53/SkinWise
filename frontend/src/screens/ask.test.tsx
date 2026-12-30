import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { SignedIn } from "./signed-in";

// Feature 26, step 2: the "Ask SkinWise" page, opened through the real tabs.

afterEach(() => {
  cleanup();
  sessionStorage.clear();
  vi.unstubAllGlobals();
});

const REC = {
  id: "rec-1",
  rank: 1,
  category: "CLEANSER",
  product: {
    id: "p-1",
    name: "COSRX Gentle Gel Cleanser",
    brand: "COSRX",
    category: "CLEANSER",
    price_bdt: 405,
    in_stock: true,
    has_ingredients: true,
    shop_url: "https://www.skinnora.com/p/1",
    other_shop_url: null,
    reviews: [],
    sample: false,
    price_current: true,
    ingredients_current: true,
  },
  reason: "Passes your safety answers",
  reason_is_ai: false,
  cautions: ["Patch test first (R-PATCH-01)."],
  ai_caution: null,
  time_of_day: null,
  matches: [],
  compatibility: null,
};
const SEARCH = {
  id: "s-1",
  mode: "REPLACE",
  category: "CLEANSER",
  replaces_item_id: null,
  status: "DONE",
  failure_reason: null,
  ai_used: false,
  banners: [],
  compose_reason: null,
  empty_slots: {},
  agent_steps: [],
  expired: false,
  created_at: "2026-12-24T08:00:00Z",
  recommendations: [REC],
};
const ANSWER = {
  kind: "answer",
  text: "This cleanser fits your budget.",
  steps: ["Looked at your skin details and routine", "Searched cleanser products: 4 passed"],
  searches: [SEARCH],
  report_id: null,
  more: 0,
  chat_id: "c-1",
};
const WAITING = {
  id: "r-1",
  message: "my lips are swollen",
  routine_item_id: null,
  product_label: null,
  symptoms: [],
  onset: null,
  strength: null,
  eased_after_washing: null,
  red_flag: false,
  red_flag_rule_id: null,
  question_waiting: true,
  waiting_signs: [{ id: "face_swelling", label: "Swelling of the face", emergency: true }],
  read_by: "KEYWORD",
  created_at: "2026-12-24T08:00:00Z",
};
const EMPTY_ROUTINE = {
  items: [],
  findings: [],
  unknown_item_ids: [],
  strong_active_allowed: true,
  offer_scratch: true,
  is_empty: true,
  warnings: [],
  warnings_based_on: null,
  warnings_note: null,
  sample_catalogue: false,
};

type Reply = object | (() => object);

function refusal(status: number, code: string): Response {
  const body = { code, message: `Refused: ${code}.`, next_action: "Do this first." };
  return Response.json(body, { status });
}

function reply(kind: string, text: string, more: object = {}) {
  return { kind, text, steps: [], searches: [], report_id: null, more: 0, chat_id: "c-1", ...more };
}

function showApp(answers: Record<string, Reply> = {}, agent: boolean | null = true) {
  const all: Record<string, Reply> = {
    "GET /api/health": agent === null ? new Error("down") : { status: "ok", agent },
    "GET /api/routine": EMPTY_ROUTINE,
    "GET /api/profile": {
      profile: null,
      version: null,
      suggested_weather: "cool_dry",
      common_allergens: ["Fragrance"],
    },
    "GET /api/history": { reports: [], checkins: [], items: [], exclusions: [] },
    "GET /api/checkins/due": [],
    "GET /api/reactions": [],
    "GET /api/agent/chats": [],
    "GET /api/reactions/form": {
      signs: WAITING.waiting_signs,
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
  const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
    const found = all[`${init?.method ?? "GET"} ${url}`];
    const answer = typeof found === "function" ? await (found as () => object)() : found;
    if (answer instanceof Error) throw answer;
    if (answer instanceof Response) return answer.clone();
    return Response.json(answer ?? {});
  });
  vi.stubGlobal("fetch", fetchMock);
  render(<SignedIn user={{ email: "a@example.com" } as never} onLeft={vi.fn()} />);
  return fetchMock;
}

async function openAsk(): Promise<HTMLInputElement> {
  fireEvent.click(await screen.findByRole("button", { name: "Ask" }));
  return screen.getByLabelText<HTMLInputElement>("Your question");
}

async function ask(text: string): Promise<void> {
  fireEvent.change(await openAsk(), { target: { value: text } });
  fireEvent.click(screen.getByRole("button", { name: "Send" }));
}

function bodies(fetchMock: ReturnType<typeof showApp>, url: string): unknown[] {
  return fetchMock.mock.calls
    .filter(([called, init]) => called === url && init?.body)
    .map(([, init]) => JSON.parse(String(init?.body)));
}

// Errors and safety first

test.each([[false], [null]])("without an agent (%s) there is no Ask page", async (agent) => {
  showApp({}, agent);
  await screen.findByRole("button", { name: "Check my answers" });
  expect(screen.queryByRole("button", { name: "Ask" })).toBeNull();
});

test("an empty question is not sent, and the box takes at most 500 characters", async () => {
  const fetchMock = showApp();
  const box = await openAsk();
  expect(box.maxLength).toBe(500);
  fireEvent.change(box, { target: { value: "   " } });
  fireEvent.submit(box.form as HTMLFormElement);
  expect(bodies(fetchMock, "/api/agent/ask")).toEqual([]);
});

test("when nothing answers, it says where to go in an emergency and keeps the question", async () => {
  showApp({ "POST /api/agent/ask": new TypeError("network down") });
  await ask("my lips are swollen");

  expect((await screen.findByRole("alert")).textContent).toContain("not available right now");
  expect(screen.getByText(/go to the nearest hospital emergency department now/)).toBeDefined();
  expect(screen.getByLabelText<HTMLInputElement>("Your question").value).toBe(
    "my lips are swollen",
  );
});

test.each([
  ["safety_check_required", 403, "Answer the safety questions", "Check my answers"],
  ["profile_required", 409, "Open my skin profile", "Save profile"],
  ["reaction_question_waiting", 403, "Answer the safety question", "Yes, I have one of these"],
])("%s shows the way out", async (code, status, button, there) => {
  const answers = { "POST /api/agent/ask": refusal(status, code), "GET /api/reactions": [WAITING] };
  showApp(answers);
  await ask("Find a cleanser");
  const alert = await screen.findByRole("alert");
  expect(alert.textContent).toContain(code);

  const page = screen.getByRole("region", { name: "Ask SkinWise" });
  fireEvent.click(within(page).getByRole("button", { name: button }));
  expect(await screen.findByRole("button", { name: there })).toBeDefined();
});

test("a warning word opens the safety question by itself", async () => {
  let saved = false;
  showApp({
    "POST /api/agent/ask": () => {
      saved = true;
      return reply("safety_question", "Please answer the safety question first.", {
        report_id: "r-1",
      });
    },
    "GET /api/reactions": () => (saved ? [WAITING] : []),
  });
  await ask("my lips are swollen");
  expect(await screen.findByRole("button", { name: "Yes, I have one of these" })).toBeDefined();
});

test("if the question cannot be loaded, the warning-sign page opens instead", async () => {
  let saved = false;
  showApp({
    "POST /api/agent/ask": () => {
      saved = true;
      return reply("safety_question", "Please answer the safety question first.");
    },
    "GET /api/reactions": () => (saved ? new TypeError("network down") : []),
  });
  await ask("my lips are swollen");
  expect(await screen.findByRole("heading", { name: "Having a reaction?" })).toBeDefined();
});

test.each(["answer", "unavailable", "reaction", "health", "allergy", "partial"])(
  "a %s reply without products says where to go in an emergency",
  async (kind) => {
    showApp({ "POST /api/agent/ask": reply(kind, "Some text.") });
    await ask("something");
    expect(await screen.findByText("Some text.")).toBeDefined();
    expect(screen.getByText(/go to the nearest hospital emergency department now/)).toBeDefined();
  },
);

test("a reply with products does not repeat the emergency line", async () => {
  showApp({ "POST /api/agent/ask": ANSWER });
  await ask("something");
  expect(await screen.findByText("This cleanser fits your budget.")).toBeDefined();
  expect(screen.queryByText(/nearest hospital emergency department/)).toBeNull();
});

test.each([
  ["reaction", "Report a reaction", "Having a reaction?"],
  ["health", "Open the safety check", "Safety check"],
  ["unavailable", "Go to the product search", "My routine"],
  ["allergy", "Open my profile", "Your skin profile"],
])("a %s reply has a button to the right page", async (kind, button, heading) => {
  showApp({ "POST /api/agent/ask": reply(kind, `Text for ${kind}.`) });
  await ask("something");
  expect(await screen.findByText(`Text for ${kind}.`)).toBeDefined();
  fireEvent.click(screen.getByRole("button", { name: button }));
  if (kind === "health") {
    expect(await screen.findByRole("button", { name: "Check my answers" })).toBeDefined();
  } else {
    expect(await screen.findByRole("heading", { name: heading })).toBeDefined();
  }
});

test("a refused choice shows its reason and the way out", async () => {
  showApp({
    "POST /api/agent/ask": ANSWER,
    "POST /api/routine-items/choose": refusal(403, "safety_check_required"),
  });
  await ask("Find a cleanser");
  fireEvent.click(await screen.findByRole("button", { name: "Choose and start the patch test" }));
  expect((await screen.findByRole("alert")).textContent).toContain("safety_check_required");
  expect(screen.getByRole("button", { name: "Answer the safety questions" })).toBeDefined();
});

test("a routine that could not be built says why only once", async () => {
  const why = "No product passed every check.";
  const empty = { ...SEARCH, mode: "SCRATCH", failure_reason: why, recommendations: [] };
  showApp({ "POST /api/agent/ask": { ...ANSWER, text: why, searches: [empty] } });
  await ask("Build a routine");
  expect(await screen.findAllByText(why)).toHaveLength(1);
});

// It works

test("the page says what happens to the text before anything is typed", async () => {
  showApp();
  await openAsk();
  expect(screen.getByText(/sent to Groq/)).toBeDefined();
  expect(screen.getByText(/saved in your account until you delete them/)).toBeDefined();
  expect(screen.getByText(/warning sign is also kept as a reaction report/)).toBeDefined();
  expect(screen.getByText(/can be wrong/)).toBeDefined();
});

test("it shows the answer, what the agent did, and cards; choosing opens the routine", async () => {
  const fetchMock = showApp({ "POST /api/agent/ask": ANSWER });
  await ask("  Find a cheap cleanser ");

  expect(await screen.findByText(ANSWER.text)).toBeDefined();
  const did = screen.getByRole("list", { name: "What I did" });
  expect(
    within(did)
      .getAllByRole("listitem")
      .map((li) => li.textContent),
  ).toEqual(ANSWER.steps);
  expect(screen.getByText("Find a cheap cleanser")).toBeDefined();
  expect(screen.getByRole("link", { name: "See it at Skinnora" })).toBeDefined();
  expect(screen.getByLabelText<HTMLInputElement>("Your question").value).toBe("");
  expect(bodies(fetchMock, "/api/routine-items/choose")).toEqual([]); // never by itself

  fireEvent.click(screen.getByRole("button", { name: "Choose and start the patch test" }));
  expect(await screen.findByRole("heading", { name: "My routine" })).toBeDefined();
  expect(bodies(fetchMock, "/api/routine-items/choose")).toEqual([{ recommendation_id: "rec-1" }]);
});

test("while it works it says so, and a second question has to wait", async () => {
  let finish: (body: object) => void = () => undefined;
  const pending = new Promise<object>((resolve) => (finish = resolve));
  const fetchMock = showApp({ "POST /api/agent/ask": () => pending });
  await ask("Find a cleanser");

  expect(screen.getByRole("status").textContent).toMatch(/working/i);
  const box = screen.getByLabelText<HTMLInputElement>("Your question");
  fireEvent.change(box, { target: { value: "Another one" } });
  fireEvent.submit(box.form as HTMLFormElement);
  expect(bodies(fetchMock, "/api/agent/ask")).toHaveLength(1);

  finish(ANSWER);
  expect(await screen.findByText(ANSWER.text)).toBeDefined();
  expect(box.value).toBe("Another one");
});

test("when more passed, a button asks for them, and only under the newest answer", async () => {
  let turn = 0;
  const fetchMock = showApp({
    "POST /api/agent/ask": () => ({
      ...ANSWER,
      text: `Answer ${++turn}.`,
      more: turn === 1 ? 6 : 0,
    }),
  });
  await ask("Find a cleanser under 1500");
  await screen.findByText("Answer 1.");
  await waitFor(() => expect(screen.getByRole("status").textContent).toBe(""));
  fireEvent.click(screen.getByRole("button", { name: "Show more (6 more passed your checks)" }));
  await screen.findByText("Answer 2.");

  const [, second] = bodies(fetchMock, "/api/agent/ask") as { message: string }[];
  expect(second.message).toBe("Show me more of these");
  expect(screen.queryByRole("button", { name: /Show more/ })).toBeNull();
});

// Saved chats (feature 34)

const LISTED = { id: "c-1", title: "Find a cleanser", used_at: "2026-12-29T08:00:00Z" };
const OPENED = { ...LISTED, turns: [{ question: "Find a cleanser", reply: ANSWER }] };
const SAVED = { "GET /api/agent/chats": [LISTED], "GET /api/agent/chats/c-1": OPENED };

async function openSaved(): Promise<void> {
  await openAsk();
  fireEvent.click(await screen.findByText("Your chats (1)"));
  fireEvent.click(screen.getByRole("button", { name: /^Find a cleanser\s*29 Dec/ }));
  await screen.findByText(ANSWER.text);
}

test("a list that does not load never blocks a question", async () => {
  showApp({ "GET /api/agent/chats": new TypeError("down"), "POST /api/agent/ask": ANSWER });
  await ask("Find a cleanser");
  expect(await screen.findByText(ANSWER.text)).toBeDefined();
  expect(screen.getByText(/could not load your chats/i)).toBeDefined();
});

test("a chat deleted somewhere else: it says so, and the question starts a new one", async () => {
  let gone = true;
  const fetchMock = showApp({
    ...SAVED,
    "POST /api/agent/ask": () => (gone ? refusal(404, "not_found") : ANSWER),
  });
  await openSaved();
  await ask("And a cheaper one?");
  expect((await screen.findByRole("alert")).textContent).toContain("not_found");
  await waitFor(() => expect(screen.getByRole("status").textContent).toBe(""));
  gone = false;
  fireEvent.click(screen.getByRole("button", { name: "Send" }));
  await waitFor(() =>
    expect(bodies(fetchMock, "/api/agent/ask")).toEqual([
      { message: "And a cheaper one?", chat_id: "c-1" },
      { message: "And a cheaper one?", chat_id: null },
    ]),
  );
});

test("the remembered chat of another account is dropped without an error", async () => {
  sessionStorage.setItem("skinwise.chat", "c-9");
  showApp({ "GET /api/agent/chats/c-9": () => refusal(404, "not_found") });
  await openAsk();
  await waitFor(() => expect(sessionStorage.getItem("skinwise.chat")).toBeNull());
  expect(screen.queryByRole("alert")).toBeNull();
  expect(screen.getByRole("button", { name: "Find a cleanser under 1000 taka" })).toBeDefined();
});

test("products from before a new safety check cannot be chosen, only searched again", async () => {
  const old = { ...ANSWER, searches: [{ ...SEARCH, expired: true }] };
  const fetchMock = showApp({
    ...SAVED,
    "GET /api/agent/chats/c-1": { ...LISTED, turns: [{ question: "Find it", reply: old }] },
    "POST /api/agent/ask": ANSWER,
  });
  await openSaved();
  expect(screen.queryByRole("button", { name: /Choose and start/ })).toBeNull();
  expect(screen.getByText(/safety check or profile has changed/)).toBeDefined();
  fireEvent.click(screen.getByRole("button", { name: "Search again" }));
  expect(await screen.findByRole("button", { name: /Choose and start/ })).toBeDefined();
  expect(bodies(fetchMock, "/api/agent/ask")).toEqual([{ message: "Find it", chat_id: "c-1" }]);
});

test("an old routine cannot be started either", async () => {
  const plan = { ...SEARCH, mode: "SCRATCH", expired: true };
  const turns = [{ question: "Build it", reply: { ...ANSWER, searches: [plan] } }];
  showApp({ ...SAVED, "GET /api/agent/chats/c-1": { ...LISTED, turns } });
  await openSaved();
  expect(screen.queryByRole("button", { name: "Start this routine" })).toBeNull();
});

test("a warning sign in an old chat does not open the safety question by itself", async () => {
  const turns = [{ question: "lips", reply: reply("safety_question", ANSWER.text) }];
  showApp({ ...SAVED, "GET /api/agent/chats/c-1": { ...LISTED, turns } });
  await openSaved();
  expect(screen.queryByRole("heading", { name: "Having a reaction?" })).toBeNull();
  expect(screen.getByRole("button", { name: "Answer the safety question" })).toBeDefined();
});

test("a chat is deleted only after a second click", async () => {
  let left = [LISTED];
  const fetchMock = showApp({
    ...SAVED,
    "GET /api/agent/chats": () => left,
    "DELETE /api/agent/chats/c-1": () => {
      left = [];
      return new Response(null, { status: 204 });
    },
  });
  const deletes = () => fetchMock.mock.calls.filter(([, init]) => init?.method === "DELETE");
  await openSaved();
  fireEvent.click(screen.getByRole("button", { name: "Delete the chat Find a cleanser" }));
  expect(deletes()).toHaveLength(0);
  fireEvent.click(screen.getByRole("button", { name: "Yes, delete this chat" }));
  await waitFor(() => expect(screen.queryByText(ANSWER.text)).toBeNull());
  expect(deletes()).toHaveLength(1);
  expect(await screen.findByText("Your chats (0)")).toBeDefined();
});

test("the next question goes on in the same chat, and New chat starts another", async () => {
  const fetchMock = showApp({ "POST /api/agent/ask": ANSWER });
  for (const question of ["one", "two"]) {
    await ask(question);
    await screen.findByText(question);
    await waitFor(() => expect(screen.getByRole("status").textContent).toBe(""));
  }
  fireEvent.click(screen.getByRole("button", { name: "New chat" }));
  expect(screen.queryByText("one")).toBeNull();
  await ask("three");
  await screen.findByText("three");
  expect(bodies(fetchMock, "/api/agent/ask")).toEqual([
    { message: "one", chat_id: null },
    { message: "two", chat_id: "c-1" },
    { message: "three", chat_id: null },
  ]);
});

test("an example can be tapped, and the chat is there again after leaving the page", async () => {
  const fetchMock = showApp({ ...SAVED, "POST /api/agent/ask": ANSWER });
  await openAsk();
  fireEvent.click(screen.getByRole("button", { name: "Find a cleanser under 1000 taka" }));
  expect(await screen.findByText(ANSWER.text)).toBeDefined();
  expect(bodies(fetchMock, "/api/agent/ask")).toEqual([
    { message: "Find a cleanser under 1000 taka", chat_id: null },
  ]);

  fireEvent.click(screen.getByRole("button", { name: "History" }));
  expect(screen.queryByText(ANSWER.text)).toBeNull();
  await openAsk();
  expect(await screen.findByText(ANSWER.text)).toBeDefined();
});
