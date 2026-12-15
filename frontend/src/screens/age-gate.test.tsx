import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { AgeGate } from "./age-gate";

const EMERGENCY = "Go to the nearest hospital emergency department now. Do not wait.";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function choose(label: string): void {
  fireEvent.click(screen.getByLabelText(label));
  fireEvent.click(screen.getByRole("button", { name: "Continue" }));
}

test("under 18 shows the hospital emergency instruction and sends no request", () => {
  const fetchMock = vi.fn();
  vi.stubGlobal("fetch", fetchMock);
  const onContinue = vi.fn();
  render(<AgeGate onContinue={onContinue} onLogin={vi.fn()} />);

  choose("Under 18");

  expect(screen.getByText(EMERGENCY)).toBeDefined();
  expect(screen.getByText(/ask a parent or see a doctor/i)).toBeDefined();
  expect(fetchMock).not.toHaveBeenCalled();
  expect(onContinue).not.toHaveBeenCalled();
  expect(screen.queryByLabelText("Email")).toBeNull();
});

test("under 18 stores nothing in the browser", () => {
  vi.stubGlobal("fetch", vi.fn());
  render(<AgeGate onContinue={vi.fn()} onLogin={vi.fn()} />);

  choose("Under 18");

  expect(window.localStorage.length).toBe(0);
  expect(window.sessionStorage.length).toBe(0);
  expect(document.cookie).toBe("");
});

test("continuing without choosing an age group shows a message", () => {
  const onContinue = vi.fn();
  render(<AgeGate onContinue={onContinue} onLogin={vi.fn()} />);

  fireEvent.click(screen.getByRole("button", { name: "Continue" }));

  expect(screen.getByRole("alert").textContent).toContain("Choose your age group");
  expect(onContinue).not.toHaveBeenCalled();
});

test.each([
  ["18 to 49", "18-49"],
  ["50 or older", "50+"],
])("%s goes on to registration with that age band", (label, band) => {
  const onContinue = vi.fn();
  render(<AgeGate onContinue={onContinue} onLogin={vi.fn()} />);

  choose(label);

  expect(onContinue).toHaveBeenCalledWith(band);
});

test("an existing user can go to the login screen", () => {
  const onLogin = vi.fn();
  render(<AgeGate onContinue={vi.fn()} onLogin={onLogin} />);

  fireEvent.click(screen.getByRole("button", { name: "I already have an account" }));

  expect(onLogin).toHaveBeenCalled();
});
