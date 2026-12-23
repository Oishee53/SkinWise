import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { SafetyCheck, WARNING_SIGNS } from "./safety-check";

afterEach(cleanup);

const LATEST = { answered_at: null, older_than_30_days: false, health: null };

function show(askReaction: boolean): void {
  render(
    <SafetyCheck
      latest={LATEST}
      askReaction={askReaction}
      onResult={vi.fn()}
      onUnavailable={vi.fn()}
    />,
  );
}

test("the safety check counts the answered warning signs", () => {
  show(false);
  expect(screen.getByText("0 of 12 answered")).toBeDefined();

  const first = within(screen.getByRole("group", { name: WARNING_SIGNS[0].text }));
  fireEvent.click(first.getByLabelText("No"));
  expect(screen.getByText("1 of 12 answered")).toBeDefined();
  fireEvent.click(first.getByLabelText("Yes")); // a changed answer is not a second one
  expect(screen.getByText("1 of 12 answered")).toBeDefined();
});

test("the extra question after a reaction is counted too, and every question is on the page", () => {
  show(true);
  expect(screen.getByText("0 of 13 answered")).toBeDefined();
  for (const sign of WARNING_SIGNS) {
    expect(screen.getByRole("group", { name: sign.text })).toBeDefined();
  }
});
