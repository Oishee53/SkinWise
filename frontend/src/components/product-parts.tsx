import { Droplets, FlaskConical, Milk, Sparkles, Sun, type LucideIcon } from "lucide-react";

import type { Category, Item } from "../api/client";
import { statusText } from "./labels";

const ICON: Record<Category, LucideIcon> = {
  CLEANSER: Droplets,
  MOISTURISER: Milk,
  SUNSCREEN: Sun,
  TARGETED: FlaskConical,
  OTHER: Sparkles,
};

/** A small picture of the kind of product; the words next to it carry the meaning. */
export function CategoryIcon({ category }: { category: Category }) {
  const Icon = ICON[category];
  return (
    <span className="product-icon">
      <Icon aria-hidden="true" size={22} />
    </span>
  );
}

/** Where a product stands, always in words. */
export function StatusLabel({ item }: { item: Item }) {
  const active = item.status === "PATCH_TESTING" || item.status === "IN_USE";
  return <span className={active ? "status active" : "status"}>{statusText(item)}</span>;
}
