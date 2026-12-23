import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { App } from "./app";

const HEALTH = {
  status: "ok",
  schema_version: "0002",
  llm_provider: "fake",
  product_source: "fake",
};
const USER = { email: "ana@example.com", age_band: "18-49" };
const NOT_LOGGED_IN = {
  code: "not_logged_in",
  message: "You are not logged in.",
  next_action: "Log in.",
};

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function stubApi(me: Response) {
  const fetchMock = vi.fn((url: string) => {
    if (url === "/api/me") return Promise.resolve(me.clone());
    if (url === "/api/health") return Promise.resolve(Response.json(HEALTH));
    if (url === "/api/profile") {
      const body = {
        profile: null,
        version: null,
        suggested_weather: "cool_dry",
        common_allergens: ["Fragrance"],
      };
      return Promise.resolve(Response.json(body));
    }
    if (url === "/api/safety/answers/latest") {
      const body = { answered_at: null, older_than_30_days: false, health: null };
      return Promise.resolve(Response.json(body));
    }
    return Promise.resolve(new Response(null, { status: 204 }));
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

test("a visitor who is not logged in starts at the age question", async () => {
  stubApi(Response.json(NOT_LOGGED_IN, { status: 401 }));

  render(<App />);

  expect(await screen.findByText("How old are you?")).toBeDefined();
});

test("a logged-in user sees who they are and can log out", async () => {
  stubApi(Response.json(USER));

  render(<App />);

  fireEvent.click(await screen.findByRole("button", { name: "Account menu" }));
  expect(screen.getByText(/ana@example.com/)).toBeDefined();
  expect(await screen.findByRole("button", { name: "Check my answers" })).toBeDefined();
  fireEvent.click(screen.getByRole("button", { name: "Log out" }));
  expect(await screen.findByText("How old are you?")).toBeDefined();
});

test("shows a plain error when the API cannot tell who is logged in", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn((url: string) =>
      url === "/api/health"
        ? Promise.resolve(Response.json(HEALTH))
        : Promise.reject(new TypeError("network down")),
    ),
  );

  render(<App />);

  expect((await screen.findByRole("alert")).textContent).toContain("not available");
  expect(screen.getByText("How old are you?")).toBeDefined();
});

test("under 18 still sees the hospital instruction when the API is down", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(() => Promise.reject(new TypeError("network down"))),
  );
  render(<App />);
  await screen.findByText("How old are you?");

  fireEvent.click(screen.getByLabelText("Under 18"));
  fireEvent.click(screen.getByRole("button", { name: "Continue" }));

  expect(
    screen.getByText("Go to the nearest hospital emergency department now. Do not wait."),
  ).toBeDefined();
});

test("an adult goes from the age question to the registration form", async () => {
  stubApi(Response.json(NOT_LOGGED_IN, { status: 401 }));
  render(<App />);
  await screen.findByText("How old are you?");

  fireEvent.click(screen.getByLabelText("18 to 49"));
  fireEvent.click(screen.getByRole("button", { name: "Continue" }));

  expect(screen.getByRole("button", { name: "Create account" })).toBeDefined();
});

test("a returning user can reach the login form", async () => {
  stubApi(Response.json(NOT_LOGGED_IN, { status: 401 }));
  render(<App />);
  await screen.findByText("How old are you?");

  fireEvent.click(screen.getByRole("button", { name: "I already have an account" }));

  expect(screen.getByRole("button", { name: "Log in" })).toBeDefined();
});
