import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { Login } from "./login";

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

function renderForm(onLoggedIn = vi.fn()): void {
  render(<Login onLoggedIn={onLoggedIn} onBack={vi.fn()} />);
}

function submit(email = "ana@example.com", password = "a-long-test-password"): void {
  fireEvent.change(screen.getByLabelText("Email"), { target: { value: email } });
  fireEvent.change(screen.getByLabelText("Password"), { target: { value: password } });
  fireEvent.click(screen.getByRole("button", { name: "Log in" }));
}

test("shows the server message and keeps the typed email after a wrong password", async () => {
  stubFetch(() =>
    Promise.resolve(
      Response.json(
        {
          code: "invalid_credentials",
          message: "The email or password is not right.",
          next_action: "Check them and try again.",
        },
        { status: 401 },
      ),
    ),
  );
  renderForm();

  submit("ana@example.com");

  const alert = await screen.findByRole("alert");
  expect(alert.textContent).toContain("The email or password is not right.");
  expect((screen.getByLabelText("Email") as HTMLInputElement).value).toBe("ana@example.com");
});

test("shows the lock message after too many attempts", async () => {
  stubFetch(() =>
    Promise.resolve(
      Response.json(
        {
          code: "too_many_attempts",
          message: "Too many wrong passwords.",
          next_action: "Wait 15 minutes and try again.",
        },
        { status: 429 },
      ),
    ),
  );
  renderForm();

  submit();

  expect((await screen.findByRole("alert")).textContent).toContain("Wait 15 minutes");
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

  const button = await screen.findByRole("button", { name: "Logging in…" });
  expect((button as HTMLButtonElement).disabled).toBe(true);
  fireEvent.click(button);
  expect(fetchMock).toHaveBeenCalledTimes(1);
  finish(Response.json(USER));
  expect(await screen.findByRole("button", { name: "Log in" })).toBeDefined();
});

test("sends the email and password as JSON and reports the user", async () => {
  const fetchMock = stubFetch(() => Promise.resolve(Response.json(USER)));
  const onLoggedIn = vi.fn();
  renderForm(onLoggedIn);

  submit("ana@example.com", "a-long-test-password");

  await vi.waitFor(() => expect(onLoggedIn).toHaveBeenCalledWith(USER));
  const [url, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
  expect(url).toBe("/api/auth/login");
  expect(new Headers(init.headers).get("Content-Type")).toBe("application/json");
  expect(JSON.parse(init.body as string)).toEqual({
    email: "ana@example.com",
    password: "a-long-test-password",
  });
});
