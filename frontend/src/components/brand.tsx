import { Droplet } from "lucide-react";

/** The name with its mark. The page's only h1. */
export function Brand() {
  return (
    <h1 className="brand">
      <Droplet aria-hidden="true" size={22} strokeWidth={2.25} /> SkinWise
    </h1>
  );
}
