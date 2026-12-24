import { act, cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { Home } from "./home";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function stubFetch(result: () => Promise<Response>): void {
  vi.stubGlobal("fetch", vi.fn(result));
}

test("shows a plain error when the health check fails", async () => {
  stubFetch(() => Promise.resolve(new Response("{}", { status: 503 })));

  render(<Home />);

  expect((await screen.findByRole("alert")).textContent).toContain("not available");
});

test("shows a plain error when the API cannot be reached", async () => {
  stubFetch(() => Promise.reject(new TypeError("network down")));

  render(<Home />);

  expect((await screen.findByRole("alert")).textContent).toContain("not available");
});

test("shows no technical text when the health check succeeds", async () => {
  const body = {
    status: "ok",
    schema_version: "0001",
    llm_provider: "fake",
    product_source: "fake",
    test_tools: false,
  };
  stubFetch(() => Promise.resolve(Response.json(body)));

  const { container } = render(<Home />);
  await act(async () => {}); // lets the health answer arrive

  expect(fetch).toHaveBeenCalled();
  expect(container.textContent).toBe("");
});

test("says so when the test tools are switched on", async () => {
  stubFetch(() => Promise.resolve(Response.json({ status: "ok", test_tools: true })));

  render(<Home />);

  expect(await screen.findByText(/Test tools are on/)).toBeDefined();
});
