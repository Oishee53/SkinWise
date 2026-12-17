import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { ProfileResponse } from "../api/client";
import { Profile } from "./profile";

const ALLERGENS = ["Fragrance", "Essential oils", "Lanolin"];

const NOTHING_YET: ProfileResponse = {
  profile: null,
  version: null,
  suggested_weather: "cool_dry",
  common_allergens: ALLERGENS,
};

const SAVED: ProfileResponse = {
  profile: {
    skin_type: "oily",
    acne_prone: "yes",
    dehydrated: "no",
    sensitive: "not_sure",
    top_goal: "breakouts",
    other_concerns: ["dark_marks"],
    weather: "hot_humid",
    air_conditioning: true,
    avoid_list: [{ text: "Fragrance", recognised: true }],
    budget_bdt: 1500,
  },
  version: 3,
  suggested_weather: "cool_dry",
  common_allergens: ALLERGENS,
};

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function stubApi(
  first: ProfileResponse,
  put: () => Promise<Response> = () => Promise.resolve(Response.json(SAVED)),
) {
  const fetchMock = vi.fn((_url: string, init?: RequestInit) =>
    init?.method === "PUT" ? put() : Promise.resolve(Response.json(first)),
  );
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

function group(name: string): HTMLElement {
  return screen.getByRole("group", { name });
}

function choose(name: string, answer: string): void {
  fireEvent.click(within(group(name)).getByLabelText(answer));
}

async function openEmptyForm(): Promise<void> {
  stubApi(NOTHING_YET);
  render(<Profile />);
  await screen.findByRole("button", { name: "Save profile" });
}

function fillRequired(): void {
  fireEvent.change(screen.getByLabelText("Top goal"), { target: { value: "dryness" } });
  fireEvent.change(screen.getByLabelText("Most you will pay for one product (BDT)"), {
    target: { value: "900" },
  });
}

function save(): void {
  fireEvent.click(screen.getByRole("button", { name: "Save profile" }));
}

function putCalls(fetchMock: ReturnType<typeof stubApi>) {
  return fetchMock.mock.calls.filter(([, init]) => init?.method === "PUT");
}

test("a first-time user sees the weather chosen for the month and nothing else filled in", async () => {
  await openEmptyForm();

  expect(
    (within(group("Weather now")).getByLabelText("Cool and dry") as HTMLInputElement).checked,
  ).toBe(true);
  expect(
    (within(group("Weather now")).getByLabelText("Hot and humid") as HTMLInputElement).checked,
  ).toBe(false);
  expect((screen.getByLabelText("Top goal") as HTMLSelectElement).value).toBe("");
  expect(
    (screen.getByLabelText("Most you will pay for one product (BDT)") as HTMLInputElement).value,
  ).toBe("");
  expect((within(group("Skin type")).getByLabelText("Not sure") as HTMLInputElement).checked).toBe(
    true,
  );
});

test("a saved profile is shown filled in", async () => {
  stubApi(SAVED);
  render(<Profile />);

  await screen.findByRole("button", { name: "Save profile" });

  expect((within(group("Skin type")).getByLabelText("Oily") as HTMLInputElement).checked).toBe(
    true,
  );
  expect((within(group("Acne-prone?")).getByLabelText("Yes") as HTMLInputElement).checked).toBe(
    true,
  );
  expect((screen.getByLabelText("Top goal") as HTMLSelectElement).value).toBe("breakouts");
  expect((screen.getByLabelText("Dark marks") as HTMLInputElement).checked).toBe(true);
  expect(
    (within(group("Weather now")).getByLabelText("Hot and humid") as HTMLInputElement).checked,
  ).toBe(true);
  expect(
    (screen.getByLabelText("Most you will pay for one product (BDT)") as HTMLInputElement).value,
  ).toBe("1500");
  expect((screen.getByLabelText("Fragrance") as HTMLInputElement).checked).toBe(true);
  expect(screen.getByText(/profile version 3/i)).toBeDefined();
});

// 10
test("without the top goal and the budget nothing is sent and the form says what is missing", async () => {
  const fetchMock = stubApi(NOTHING_YET);
  render(<Profile />);
  await screen.findByRole("button", { name: "Save profile" });

  save();

  expect(screen.getByRole("alert").textContent).toMatch(/top goal/i);
  expect(putCalls(fetchMock)).toHaveLength(0);
});

test("a budget that is not a whole number above zero is not sent", async () => {
  const fetchMock = stubApi(NOTHING_YET);
  render(<Profile />);
  await screen.findByRole("button", { name: "Save profile" });
  fillRequired();

  for (const bad of ["0", "-5", "12.5", "abc"]) {
    fireEvent.change(screen.getByLabelText("Most you will pay for one product (BDT)"), {
      target: { value: bad },
    });
    save();
    expect(screen.getByRole("alert")).toBeDefined();
  }
  expect(putCalls(fetchMock)).toHaveLength(0);
});

test("a full form is sent as JSON with the chosen values", async () => {
  const fetchMock = stubApi(NOTHING_YET);
  render(<Profile />);
  await screen.findByRole("button", { name: "Save profile" });
  fillRequired();
  choose("Skin type", "Dry");
  choose("Sensitive?", "Yes");
  choose("Mostly in air-conditioning?", "No");
  fireEvent.click(screen.getByLabelText("Oiliness"));

  save();

  await vi.waitFor(() => expect(putCalls(fetchMock)).toHaveLength(1));
  const [url, init] = putCalls(fetchMock)[0] as [string, RequestInit];
  expect(url).toBe("/api/profile");
  expect(new Headers(init.headers).get("Content-Type")).toBe("application/json");
  expect(JSON.parse(init.body as string)).toEqual({
    skin_type: "dry",
    acne_prone: "not_sure",
    dehydrated: "not_sure",
    sensitive: "yes",
    top_goal: "dryness",
    other_concerns: ["oiliness"],
    weather: "cool_dry",
    air_conditioning: false,
    avoid_list: [],
    budget_bdt: 900,
  });
});

test("after a save the version is shown", async () => {
  stubApi(NOTHING_YET);
  render(<Profile />);
  await screen.findByRole("button", { name: "Save profile" });
  fillRequired();

  save();

  expect(await screen.findByText(/saved/i)).toBeDefined();
  expect(screen.getByText(/profile version 3/i)).toBeDefined();
});

// 10
test.each([
  ["the API cannot be reached", () => Promise.reject(new TypeError("network down"))],
  [
    "the API answers with an error",
    () =>
      Promise.resolve(
        Response.json(
          {
            code: "invalid_profile",
            message: "The budget is not valid.",
            next_action: "Check it.",
          },
          { status: 422 },
        ),
      ),
  ],
])(
  "when %s the answers stay on screen and the form says the save failed",
  async (_name, failure) => {
    stubApi(NOTHING_YET, failure);
    render(<Profile />);
    await screen.findByRole("button", { name: "Save profile" });
    fillRequired();

    save();

    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toMatch(/not saved/i);
    expect(alert.textContent).toMatch(/still here/i);
    expect((screen.getByLabelText("Top goal") as HTMLSelectElement).value).toBe("dryness");
    expect(
      (screen.getByLabelText("Most you will pay for one product (BDT)") as HTMLInputElement).value,
    ).toBe("900");
    expect(
      (screen.getByRole("button", { name: "Save profile" }) as HTMLButtonElement).disabled,
    ).toBe(false);
  },
);

test("the save button shows a loading state and blocks a second click", async () => {
  let finish: (response: Response) => void = () => undefined;
  const fetchMock = stubApi(
    NOTHING_YET,
    () =>
      new Promise<Response>((resolve) => {
        finish = resolve;
      }),
  );
  render(<Profile />);
  await screen.findByRole("button", { name: "Save profile" });
  fillRequired();

  save();

  const button = await screen.findByRole("button", { name: "Saving…" });
  expect((button as HTMLButtonElement).disabled).toBe(true);
  fireEvent.click(button);
  expect(putCalls(fetchMock)).toHaveLength(1);
  finish(Response.json(SAVED));
  expect(await screen.findByRole("button", { name: "Save profile" })).toBeDefined();
});

test("when the profile cannot be loaded the screen says so and offers another try", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(() => Promise.reject(new TypeError("network down"))),
  );
  render(<Profile />);

  expect((await screen.findByRole("alert")).textContent).toMatch(/could not load/i);
  expect(screen.getByRole("button", { name: "Try again" })).toBeDefined();
});

test("at most two other concerns, and the top goal cannot be one of them", async () => {
  await openEmptyForm();
  fireEvent.change(screen.getByLabelText("Top goal"), { target: { value: "breakouts" } });

  expect((screen.getByLabelText("Breakouts") as HTMLInputElement).disabled).toBe(true);
  fireEvent.click(screen.getByLabelText("Dryness"));
  fireEvent.click(screen.getByLabelText("Oiliness"));

  expect((screen.getByLabelText("Fine lines") as HTMLInputElement).disabled).toBe(true);
  expect((screen.getByLabelText("Dryness") as HTMLInputElement).disabled).toBe(false);
  fireEvent.click(screen.getByLabelText("Dryness"));
  expect((screen.getByLabelText("Fine lines") as HTMLInputElement).disabled).toBe(false);
});

test("choosing the top goal clears it from the other concerns", async () => {
  await openEmptyForm();
  fireEvent.click(screen.getByLabelText("Dryness"));

  fireEvent.change(screen.getByLabelText("Top goal"), { target: { value: "dryness" } });

  expect((screen.getByLabelText("Dryness") as HTMLInputElement).checked).toBe(false);
});

test("pick-list names and typed names are sent as the avoid list", async () => {
  const fetchMock = stubApi(NOTHING_YET);
  render(<Profile />);
  await screen.findByRole("button", { name: "Save profile" });
  fillRequired();
  fireEvent.click(screen.getByLabelText("Lanolin"));
  fireEvent.change(screen.getByLabelText("Add another ingredient to avoid"), {
    target: { value: "Mystery Oil" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Add" }));

  expect(screen.getByText("Mystery Oil")).toBeDefined();
  save();

  await vi.waitFor(() => expect(putCalls(fetchMock)).toHaveLength(1));
  const [, init] = putCalls(fetchMock)[0] as [string, RequestInit];
  expect((JSON.parse(init.body as string) as { avoid_list: string[] }).avoid_list).toEqual([
    "Lanolin",
    "Mystery Oil",
  ]);
});

test("a typed entry can be removed again, and a blank or repeated one is not added", async () => {
  await openEmptyForm();
  const input = screen.getByLabelText("Add another ingredient to avoid");
  const add = screen.getByRole("button", { name: "Add" });

  fireEvent.change(input, { target: { value: "   " } });
  fireEvent.click(add);
  fireEvent.change(input, { target: { value: "Mystery Oil" } });
  fireEvent.click(add);
  fireEvent.change(input, { target: { value: "mystery  oil" } });
  fireEvent.click(add);

  expect(screen.getAllByText(/mystery/i)).toHaveLength(1);
  fireEvent.click(screen.getByRole("button", { name: "Remove Mystery Oil" }));
  expect(screen.queryByText("Mystery Oil")).toBeNull();
});

test("a typed entry over 60 characters is refused on the screen", async () => {
  await openEmptyForm();

  fireEvent.change(screen.getByLabelText("Add another ingredient to avoid"), {
    target: { value: "x".repeat(61) },
  });
  fireEvent.click(screen.getByRole("button", { name: "Add" }));

  expect(screen.getByRole("alert").textContent).toMatch(/60 characters/);
});

// 11
test("the not-recognised notice shows for an unknown typed entry after a save", async () => {
  const answer: ProfileResponse = {
    ...SAVED,
    profile: {
      ...(SAVED.profile as NonNullable<ProfileResponse["profile"]>),
      avoid_list: [
        { text: "Fragrance", recognised: true },
        { text: "Mystery Oil", recognised: false },
      ],
    },
  };
  stubApi(NOTHING_YET, () => Promise.resolve(Response.json(answer)));
  render(<Profile />);
  await screen.findByRole("button", { name: "Save profile" });
  fillRequired();

  save();

  const notice = await screen.findByText(/not recognised/i);
  expect(notice.textContent).toContain("Mystery Oil");
  expect(notice.textContent).not.toContain("Fragrance");
});

test("no notice is shown when every entry is on the pick-list", async () => {
  stubApi(SAVED);
  render(<Profile />);

  await screen.findByRole("button", { name: "Save profile" });

  expect(screen.queryByText(/not recognised/i)).toBeNull();
});
