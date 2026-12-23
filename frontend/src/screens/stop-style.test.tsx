import { cleanup, render } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { AssessmentResult } from "../api/client";
import { Caution } from "./caution";
import { Emergency } from "./emergency";
import { RoutineChoice } from "./routine-choice";
import { SafetyFlow } from "./safety-flow";
import { SeeDermatologist } from "./see-dermatologist";
import { TurnedAway } from "./turned-away";

const RESULT: AssessmentResult = {
  outcome: "EMERGENCY",
  saved: true,
  rules_version: "test",
  findings: [],
  what_to_bring: [],
  exclusions: {
    excluded_tags: [],
    no_targeted_actives: false,
    prefer_mineral_sunscreen: false,
    prefer_pregnancy_preferred: false,
    notes: [],
  },
};

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test("every stop screen has the stop box", () => {
  const stops = [
    <Emergency key="e" result={RESULT} onAnswerAgain={vi.fn()} />,
    <SeeDermatologist key="d" result={RESULT} onAnswerAgain={vi.fn()} />,
    <TurnedAway key="t" />,
  ];
  for (const screen of stops) {
    const { container, unmount } = render(screen);
    expect(container.querySelectorAll(".stop-box")).toHaveLength(1);
    unmount();
  }
});

test("the fail-closed screen has the stop box too", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(() => Promise.reject(new TypeError("network down"))),
  );

  const { container, findByRole } = render(
    <SafetyFlow onHaveRoutine={vi.fn()} onScratch={vi.fn()} />,
  );

  await findByRole("alert");
  expect(container.querySelectorAll(".stop-box")).toHaveLength(1);
});

test("normal screens do not have the stop box", () => {
  const normal = [
    <Caution key="c" result={RESULT} onContinue={vi.fn()} />,
    <RoutineChoice key="r" onHaveRoutine={vi.fn()} onScratch={vi.fn()} />,
  ];
  for (const screen of normal) {
    const { container, unmount } = render(screen);
    expect(container.querySelector(".stop-box")).toBeNull();
    unmount();
  }
});
