import { useEffect, useState } from "react";

import { getHealth } from "../api/client";

/** Says so when SkinWise is not available or its test tools are on; otherwise shows nothing. */
export function Home() {
  const [failed, setFailed] = useState(false);
  const [testTools, setTestTools] = useState(false);

  useEffect(() => {
    getHealth().then(
      (health) => {
        setFailed(false);
        setTestTools(health.test_tools);
      },
      (error: unknown) => {
        console.error(error);
        setFailed(true);
      },
    );
  }, []);

  if (testTools) {
    return (
      <p className="page-note banner">
        Test tools are on. This copy of SkinWise is for testing: saved dates can be moved.
      </p>
    );
  }
  if (!failed) return null;
  return (
    <p role="alert" className="page-note">
      SkinWise is not available right now. Wait a minute and reload the page.
    </p>
  );
}
