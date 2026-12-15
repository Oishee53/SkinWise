import { useEffect, useState } from "react";

import { getHealth, type Health } from "../api/client";

type State = { kind: "loading" } | { kind: "error" } | { kind: "ok"; health: Health };

export function Home() {
  const [state, setState] = useState<State>({ kind: "loading" });

  useEffect(() => {
    getHealth().then(
      (health) => setState({ kind: "ok", health }),
      (error: unknown) => {
        console.error(error);
        setState({ kind: "error" });
      },
    );
  }, []);

  if (state.kind === "loading") return <p>Checking SkinWise…</p>;
  if (state.kind === "error") {
    return (
      <p role="alert">SkinWise is not available right now. Wait a minute and reload the page.</p>
    );
  }
  return (
    <>
      <p>Status: {state.health.status}</p>
      <p>Database schema version: {state.health.schema_version}</p>
    </>
  );
}
