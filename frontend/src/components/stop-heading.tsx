import { TriangleAlert } from "lucide-react";
import type { ReactNode } from "react";

/** The heading of every stop screen. */
export function StopHeading({ children }: { children: ReactNode }) {
  return (
    <h2 className="stop-heading">
      <TriangleAlert aria-hidden="true" size={30} /> <span>{children}</span>
    </h2>
  );
}
