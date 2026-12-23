import { useEffect, useState } from "react";

import { getHealth } from "../api/client";

/** Says so when SkinWise is not available; otherwise shows nothing. */
export function Home() {
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    getHealth().then(
      () => setFailed(false),
      (error: unknown) => {
        console.error(error);
        setFailed(true);
      },
    );
  }, []);

  if (!failed) return null;
  return (
    <p role="alert" className="page-note">
      SkinWise is not available right now. Wait a minute and reload the page.
    </p>
  );
}
