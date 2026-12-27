import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { ProductCard } from "../components/product-card";
import { CheckinScreen } from "./checkin";
import { ReactionScreen } from "./reaction";
import { Results } from "./results";
import { RoutineScreen } from "./routine";
import { PRODUCT_REACTION_QUESTION, SafetyCheck, WARNING_SIGNS } from "./safety-check";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const ITEM = {
  id: "item-1",
  label: "COSRX Gentle Gel Cleanser",
  source: "APP",
  category: "CLEANSER",
  time_of_day: "BOTH",
  matches: [],
  compatibility: null,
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
  findings: [
    {
      rule_ids: ["R-BAL-01"],
      item_ids: ["item-1"],
      reasons: [],
      messages: ["A drying product needs a moisturiser in the routine."],
      blocking: false,
    },
  ],
  unknown_item_ids: [],
  strong_active_allowed: true,
  offer_scratch: false,
  is_empty: false,
  warnings: [],
  warnings_based_on: null,
  warnings_note: null,
  sample_catalogue: true,
};

const FORM = {
  signs: [
    {
      id: "face_swelling",
      label: "Swelling of the face, lips, mouth, tongue or throat",
      emergency: true,
    },
    { id: "product_reaction", label: "Blisters where applied", emergency: false },
  ],
  symptoms: ["stinging", "redness", "itching", "burning", "dryness", "breakouts"],
  onsets: ["minutes", "hours", "days"],
  advice: ["Wash the product off and stop using it."],
  not_a_diagnosis: "This is not a diagnosis.",
};

const STOP = {
  rule_id: "R-EMG-01",
  outcome: "EMERGENCY",
  message: "Swelling of the face or throat can be an emergency.",
  what_to_bring: [],
};

type Route = (url: string, init?: RequestInit) => unknown;

function stub(route: Route) {
  const fetchMock = vi.fn((url: string, init?: RequestInit) => {
    const body = route(url, init);
    if (body instanceof Response) return Promise.resolve(body);
    return Promise.resolve(Response.json(body ?? {}));
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

function sent(fetchMock: ReturnType<typeof stub>, url: string): unknown {
  const call = fetchMock.mock.calls.find(([called]) => called === url);
  const init = call?.[1];
  return init?.body ? JSON.parse(String(init.body)) : undefined;
}

test("the routine shows its sample-data label, statuses and the routine check", async () => {
  stub(() => ROUTINE);
  render(<RoutineScreen onSearch={vi.fn()} onScratch={vi.fn()} onReaction={vi.fn()} />);

  expect(await screen.findByText(/sample data for testing/)).toBeDefined();
  expect(screen.getByText(/Patch test: day 3 of 7 to 10/)).toBeDefined();
  expect(screen.getByText("A drying product needs a moisturiser in the routine.")).toBeDefined();
  expect(screen.queryByRole("button", { name: "Start using" })).toBeNull();
});

test("a tapped warning sign shows the emergency stop screen at once", async () => {
  const fetchMock = stub((url) => {
    if (url === "/api/reactions/form") return FORM;
    if (url === "/api/routine") return ROUTINE;
    return {
      kind: "stop",
      report: null,
      stop: STOP,
      notice: null,
      advice: [],
      not_a_diagnosis: "",
    };
  });
  render(
    <ReactionScreen waiting={null} itemId="item-1" onFindAnother={vi.fn()} onDone={vi.fn()} />,
  );

  fireEvent.click(await screen.findByRole("button", { name: FORM.signs[0].label }));

  expect(
    await screen.findByText("Go to the nearest hospital emergency department now. Do not wait."),
  ).toBeDefined();
  expect(sent(fetchMock, "/api/reactions")).toEqual({
    warning_sign: "face_swelling",
    item_id: "item-1",
  });
});

test("a typed message with a warning word asks the safety question before anything else", async () => {
  stub((url) => {
    if (url === "/api/reactions/form") return FORM;
    if (url === "/api/routine") return ROUTINE;
    return {
      kind: "question",
      report: {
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
        waiting_signs: [FORM.signs[0]],
        read_by: "KEYWORD",
        created_at: "2026-12-20T08:00:00Z",
      },
      stop: null,
      notice: null,
      advice: [],
      not_a_diagnosis: "",
    };
  });
  render(<ReactionScreen waiting={null} itemId={null} onFindAnother={vi.fn()} onDone={vi.fn()} />);

  fireEvent.change(await screen.findByLabelText(/In your own words/), {
    target: { value: "my lips are swollen" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Send" }));

  expect(await screen.findByText("Do you have any of these right now?")).toBeDefined();
  expect(screen.getByRole("button", { name: "Yes, I have one of these" })).toBeDefined();
  expect(screen.getByRole("button", { name: "No, none of these" })).toBeDefined();
});

test("after a reaction stop the safety form also asks the product-reaction question", async () => {
  const fetchMock = stub(() => ({ outcome: "PROCEED" }));
  const latest = { answered_at: null, older_than_30_days: false, health: null };
  render(<SafetyCheck latest={latest} askReaction onResult={vi.fn()} onUnavailable={vi.fn()} />);

  for (const sign of WARNING_SIGNS) {
    fireEvent.click(within(screen.getByRole("group", { name: sign.text })).getByLabelText("No"));
  }
  const question = screen.getByRole("group", { name: PRODUCT_REACTION_QUESTION });
  expect(within(question).queryByLabelText("Skip")).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "Check my answers" }));
  expect(screen.getByText("Answer every question before you continue.")).toBeDefined();
  expect(fetchMock).not.toHaveBeenCalled();
});

test("results show the AI-down banner, sample label and fixed cautions", async () => {
  stub(() => ({
    id: "s-1",
    mode: "REPLACE",
    category: "CLEANSER",
    replaces_item_id: null,
    status: "DONE",
    failure_reason: null,
    ai_used: false,
    banners: ["Products are ordered by our ingredient knowledge base."],
    agent_steps: ["Concern agent: compared the best 8"],
    compose_reason: null,
    empty_slots: {},
    expired: false,
    created_at: "2026-12-20T08:00:00Z",
    recommendations: [
      {
        id: "rec-1",
        rank: 1,
        category: "CLEANSER",
        product: {
          id: "p-1",
          name: "COSRX Gentle Gel Cleanser",
          brand: "COSRX",
          category: "CLEANSER",
          price_bdt: 1150,
          in_stock: true,
          has_ingredients: true,
          shop_url: null,
          other_shop_url: null,
          reviews: [],
          sample: true,
          price_current: true,
          ingredients_current: true,
        },
        reason: "Passes your safety answers",
        reason_is_ai: false,
        cautions: ["Patch test first (R-PATCH-01)."],
        ai_caution: null,
        time_of_day: null,
        matches: [
          {
            need: "dark_marks",
            ingredient: "Niacinamide",
            evidence: "good",
            low_amount: true,
            source: "https://example.org/study",
          },
        ],
        compatibility: "No clash found with My cream.",
      },
    ],
  }));
  render(
    <Results
      request={{ mode: "REPLACE", category: "CLEANSER", replacesItemId: null }}
      onSafetyCheck={vi.fn()}
      onQuestion={vi.fn()}
      onProfile={vi.fn()}
      onStarted={vi.fn()}
    />,
  );

  expect(await screen.findByText(/ordered by our ingredient/)).toBeDefined();
  expect(screen.getByText("Patch test first (R-PATCH-01).")).toBeDefined();
  const why = screen.getByRole("list", { name: "Why it fits you" });
  expect(why.textContent).toContain("Dark marks: Niacinamide");
  expect(why.textContent).toContain("low in the list");
  expect(within(why).getByRole("link", { name: "good evidence" }).getAttribute("href")).toBe(
    "https://example.org/study",
  );
  expect(screen.getByText("No clash found with My cream.")).toBeDefined();
  expect(screen.getByText("Concern agent: compared the best 8")).toBeDefined();
  expect(screen.getByText(/৳1,150/)).toBeDefined();
  expect(screen.queryByRole("link", { name: /See it at/ })).toBeNull();
});

test("a closed safety gate sends the user back to the safety questions", async () => {
  stub(
    () =>
      new Response(
        JSON.stringify({
          code: "safety_check_required",
          message: "Please do the safety check first.",
          next_action: "Answer the safety questions again.",
        }),
        { status: 403 },
      ),
  );
  const onSafetyCheck = vi.fn();
  render(
    <Results
      request={{ mode: "SCRATCH" }}
      onSafetyCheck={onSafetyCheck}
      onQuestion={vi.fn()}
      onProfile={vi.fn()}
      onStarted={vi.fn()}
    />,
  );

  fireEvent.click(await screen.findByRole("button", { name: "Answer the safety questions" }));
  expect(onSafetyCheck).toHaveBeenCalled();
});

test("a check-in asks about warning signs before how it is going", async () => {
  const fetchMock = stub((url) =>
    url === "/api/reactions/form"
      ? FORM
      : { step: "find_another", message: "We stopped it.", stop: null },
  );
  const checkin = { id: "c-1", item: { ...ITEM, status: "IN_USE" }, sequence: 1, due_at: "" };
  render(
    <CheckinScreen
      checkin={checkin as never}
      onOpenReaction={vi.fn()}
      onFindAnother={vi.fn()}
      onDone={vi.fn()}
    />,
  );

  expect(await screen.findByText("First: do you have any of these right now?")).toBeDefined();
  expect(screen.queryByRole("button", { name: "I stopped using it" })).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "None of these" }));
  fireEvent.click(screen.getByRole("button", { name: "I stopped using it" }));

  expect(await screen.findByText("We stopped it.")).toBeDefined();
  expect(sent(fetchMock, "/api/checkins/c-1")).toEqual({ answer: "stopped" });
});

const REAL_REC = {
  id: "rec-1",
  rank: 1,
  category: "CLEANSER",
  product: {
    id: "p-1",
    name: "COSRX Low pH Good Morning Gel Cleanser",
    brand: "COSRX",
    category: "CLEANSER",
    price_bdt: 935,
    in_stock: true,
    has_ingredients: true,
    shop_url: "https://www.skinnora.com/product/low-ph/",
    other_shop_url: "https://skincarebd.com/product/low-ph/",
    reviews: [
      { liked: true, who: "A verified buyer", summary: "Gentle.", url: "https://r.example/1" },
      { liked: false, who: "A buyer", summary: "Felt dry after it.", url: "https://r.example/1" },
    ],
    sample: false,
    price_current: true,
    ingredients_current: true,
  },
  reason: "Passes your safety answers",
  reason_is_ai: false,
  cautions: [],
  ai_caution: null,
  time_of_day: null,
  matches: [],
  compatibility: null,
};

test("a real product shows both shop links and what buyers liked and disliked", () => {
  render(<ProductCard rec={REAL_REC as never} />);

  const link = (name: RegExp) => screen.getByRole("link", { name }).getAttribute("href");
  expect(link(/See it at Skinnora/)).toBe("https://www.skinnora.com/product/low-ph/");
  expect(link(/See it at SkincareBD/)).toBe("https://skincarebd.com/product/low-ph/");
  const liked = screen.getByRole("list", { name: "People liked" });
  expect(within(liked).getByText(/Gentle/).textContent).toContain("A verified buyer");
  const disliked = screen.getByRole("list", { name: "People complained about" });
  expect(within(disliked).getByText(/Felt dry after it/)).toBeDefined();
  expect(screen.getByText(/personal opinions, not medical advice/)).toBeDefined();
});

test("a real product without reviews says so instead of guessing", () => {
  const rec = {
    ...REAL_REC,
    product: { ...REAL_REC.product, reviews: [], other_shop_url: null },
  };
  render(<ProductCard rec={rec as never} />);

  expect(screen.getByText("We have not found reviews yet.")).toBeDefined();
  expect(screen.queryByRole("link", { name: /SkincareBD/ })).toBeNull();
});

test("a clash offers to say which product was stopped, without excluding it", async () => {
  const own = { ...ITEM, id: "item-2", label: "My retinol", source: "OWN", status: "IN_USE" };
  const clash = { ...ROUTINE.findings[0], item_ids: ["item-1", "item-2"], blocking: true };
  const fetchMock = stub(() => ({ ...ROUTINE, items: [ITEM, own], findings: [clash] }));
  render(<RoutineScreen onSearch={vi.fn()} onScratch={vi.fn()} onReaction={vi.fn()} />);

  const button = await screen.findByRole("button", { name: "I have stopped using My retinol" });
  expect(screen.getByText(/If it was prescribed, ask your doctor first/)).toBeDefined();
  expect(screen.queryByRole("button", { name: /I have stopped using COSRX/ })).toBeNull();
  fireEvent.click(button);

  expect(await screen.findByText("Stopped.")).toBeDefined();
  expect(sent(fetchMock, "/api/routine-items/item-2/stop")).toEqual({ did_not_suit: false });
});
