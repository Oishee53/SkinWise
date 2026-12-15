import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { Register } from "./register";

const USER = { email: "ana@example.com", age_band: "18-49" };

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function stubFetch(result: () => Promise<Response>) {
  const fetchMock = vi.fn(result);
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

function renderForm(onRegistered = vi.fn()): void {
  render(<Register band="18-49" onRegistered={onRegistered} onLogin={vi.fn()} />);
}

function submit(email = "ana@example.com", password = "a-long-test-password"): void {
  fireEvent.change(screen.getByLabelText("Email"), { target: { value: email } });
  fireEvent.change(screen.getByLabelText("Password"), { target: { value: password } });
  fireEvent.click(screen.getByRole("button", { name: "Create account" }));
}

test("shows the server message and keeps the typed email when the email is already used", async () => {
  stubFetch(() =>
    Promise.resolve(
      Response.json(
        {
          code: "email_taken",
          message: "That email is already used.",
          next_action: "Log in instead.",
        },
        { status: 409 },
      ),
    ),
  );
  renderForm();

  submit("ana@example.com");

  const alert = await screen.findByRole("alert");
  expect(alert.textContent).toContain("That email is already used.");
  expect(alert.textContent).toContain("Log in instead.");
  expect((screen.getByLabelText("Email") as HTMLInputElement).value).toBe("ana@example.com");
  expect(
    (screen.getByRole("button", { name: "Create account" }) as HTMLButtonElement).disabled,
  ).toBe(false);
});

test("shows a plain error when the API cannot be reached and keeps the typed email", async () => {
  stubFetch(() => Promise.reject(new TypeError("network down")));
  renderForm();

  submit("ana@example.com");

  expect((await screen.findByRole("alert")).textContent).toContain("not available");
  expect((screen.getByLabelText("Email") as HTMLInputElement).value).toBe("ana@example.com");
});

test("shows a loading state and blocks a second click while waiting", async () => {
  let finish: (response: Response) => void = () => undefined;
  const fetchMock = stubFetch(
    () =>
      new Promise<Response>((resolve) => {
        finish = resolve;
      }),
  );
  renderForm();

  submit();

  const button = await screen.findByRole("button", { name: "Creating account…" });
  expect((button as HTMLButtonElement).disabled).toBe(true);
  fireEvent.click(button);
  expect(fetchMock).toHaveBeenCalledTimes(1);
  finish(Response.json(USER, { status: 201 }));
  expect(await screen.findByRole("button", { name: "Create account" })).toBeDefined();
});

test("sends the email, password and age band as JSON and reports the new user", async () => {
  const fetchMock = stubFetch(() => Promise.resolve(Response.json(USER, { status: 201 })));
  const onRegistered = vi.fn();
  renderForm(onRegistered);

  submit("ana@example.com", "a-long-test-password");

  await vi.waitFor(() => expect(onRegistered).toHaveBeenCalledWith(USER));
  const [url, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
  expect(url).toBe("/api/auth/register");
  expect(init.method).toBe("POST");
  expect(new Headers(init.headers).get("Content-Type")).toBe("application/json");
  expect(JSON.parse(init.body as string)).toEqual({
    email: "ana@example.com",
    password: "a-long-test-password",
    age_band: "18-49",
  });
});

test("tells the user the password length limits before sending", () => {
  stubFetch(() => Promise.resolve(Response.json(USER)));
  renderForm();

  expect(screen.getByText("Use 10 to 200 characters.")).toBeDefined();
});
