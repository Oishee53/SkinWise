import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { Account } from "./account";

const USER = { email: "ana@example.com", age_band: "18-49" } as const;

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

/** The account actions are inside a menu. */
function openMenu(): void {
  fireEvent.click(screen.getByRole("button", { name: "Account menu" }));
}

function stubFetch(result: () => Promise<Response>) {
  const fetchMock = vi.fn(result);
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

test("shows who is logged in", () => {
  render(<Account user={USER} onProfile={vi.fn()} onLeft={vi.fn()} />);
  openMenu();

  expect(screen.getByText(/ana@example.com/)).toBeDefined();
});

test("logging out calls the API and then leaves", async () => {
  const fetchMock = stubFetch(() => Promise.resolve(new Response(null, { status: 204 })));
  const onLeft = vi.fn();
  render(<Account user={USER} onProfile={vi.fn()} onLeft={onLeft} />);
  openMenu();

  fireEvent.click(screen.getByRole("button", { name: "Log out" }));

  await vi.waitFor(() => expect(onLeft).toHaveBeenCalled());
  const [url, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
  expect(url).toBe("/api/auth/logout");
  expect(init.method).toBe("POST");
});

test("deleting the account asks first and sends nothing until the user confirms", () => {
  const fetchMock = stubFetch(() => Promise.resolve(new Response(null, { status: 204 })));
  render(<Account user={USER} onProfile={vi.fn()} onLeft={vi.fn()} />);
  openMenu();

  fireEvent.click(screen.getByRole("button", { name: "Delete my account" }));

  expect(screen.getByText(/cannot be undone/i)).toBeDefined();
  expect(fetchMock).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
  expect(screen.queryByText(/cannot be undone/i)).toBeNull();
  expect(fetchMock).not.toHaveBeenCalled();
});

test("confirming deletes the account and leaves", async () => {
  const fetchMock = stubFetch(() => Promise.resolve(new Response(null, { status: 204 })));
  const onLeft = vi.fn();
  render(<Account user={USER} onProfile={vi.fn()} onLeft={onLeft} />);
  openMenu();

  fireEvent.click(screen.getByRole("button", { name: "Delete my account" }));
  fireEvent.click(screen.getByRole("button", { name: "Yes, delete everything" }));

  await vi.waitFor(() => expect(onLeft).toHaveBeenCalled());
  const [url, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
  expect(url).toBe("/api/me");
  expect(init.method).toBe("DELETE");
});

test("leaves for the start screen when the session has already ended", async () => {
  const body = {
    code: "not_logged_in",
    message: "You are not logged in.",
    next_action: "Log in and try again.",
  };
  stubFetch(() => Promise.resolve(Response.json(body, { status: 401 })));
  const onLeft = vi.fn();
  render(<Account user={USER} onProfile={vi.fn()} onLeft={onLeft} />);
  openMenu();

  fireEvent.click(screen.getByRole("button", { name: "Delete my account" }));
  fireEvent.click(screen.getByRole("button", { name: "Yes, delete everything" }));

  await vi.waitFor(() => expect(onLeft).toHaveBeenCalled());
});

test("shows a plain error and stays when deleting fails", async () => {
  stubFetch(() => Promise.reject(new TypeError("network down")));
  const onLeft = vi.fn();
  render(<Account user={USER} onProfile={vi.fn()} onLeft={onLeft} />);
  openMenu();

  fireEvent.click(screen.getByRole("button", { name: "Delete my account" }));
  fireEvent.click(screen.getByRole("button", { name: "Yes, delete everything" }));

  expect((await screen.findByRole("alert")).textContent).toContain("not available");
  expect(onLeft).not.toHaveBeenCalled();
});

test("the account menu is closed at first, and Escape or a click elsewhere closes it", () => {
  render(<Account user={USER} onProfile={vi.fn()} onLeft={vi.fn()} />);
  const menu = screen.getByRole("button", { name: "Account menu" });
  expect(menu.getAttribute("aria-expanded")).toBe("false");
  expect(screen.queryByRole("button", { name: "Delete my account" })).toBeNull();

  openMenu();
  expect(menu.getAttribute("aria-expanded")).toBe("true");
  fireEvent.keyDown(menu, { key: "Escape" });
  expect(screen.queryByRole("button", { name: "Log out" })).toBeNull();

  openMenu();
  fireEvent.pointerDown(document.body);
  expect(screen.queryByRole("button", { name: "Log out" })).toBeNull();
});
