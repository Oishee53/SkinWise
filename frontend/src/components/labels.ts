import type { Category, Item, Symptom, TimeOfDay } from "../api/client";

export const CATEGORY_LABEL: Record<Category, string> = {
  CLEANSER: "Cleanser",
  MOISTURISER: "Moisturiser",
  SUNSCREEN: "Sunscreen",
  TARGETED: "Targeted product (serum, treatment)",
  OTHER: "Other (toner, essence, mask)",
};

export const TIME_LABEL: Record<TimeOfDay, string> = {
  MORNING: "Morning",
  EVENING: "Evening",
  BOTH: "Morning and evening",
};

export const SYMPTOM_LABEL: Record<Symptom, string> = {
  stinging: "Stinging",
  redness: "Redness",
  itching: "Itching",
  burning: "Burning",
  dryness: "Dryness or peeling",
  breakouts: "Breakouts",
};

export const SEARCHABLE: Category[] = ["CLEANSER", "MOISTURISER", "SUNSCREEN", "TARGETED"];

export function statusText(item: Item): string {
  switch (item.status) {
    case "PLANNED":
      return "Planned: starts after the earlier products";
    case "PATCH_TESTING":
      return item.patch_done
        ? `Patch test done (day ${item.patch_day ?? "?"}). You can start using it.`
        : `Patch test: day ${item.patch_day ?? "?"} of 7 to 10`;
    case "IN_USE":
      return "In use";
    case "STOPPED":
      return "Stopped";
  }
}

export function formatDate(value: string | null | undefined): string {
  if (!value) return "";
  return new Date(value).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

/** The needs of the ingredient knowledge base. */
export const NEED_LABEL: Record<string, string> = {
  breakouts: "Breakouts",
  dark_marks: "Dark marks",
  dryness: "Dryness",
  oiliness: "Oiliness",
  uneven_dull: "Uneven or dull skin",
  fine_lines: "Fine lines",
  sun_protection: "Sun protection",
  calming: "Calming sensitive skin",
};

export const EVIDENCE_LABEL: Record<"good" | "some" | "early", string> = {
  good: "good evidence",
  some: "some evidence",
  early: "early evidence only",
};
