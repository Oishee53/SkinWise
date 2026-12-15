import { useState } from "react";

import { ApiError, deleteAccount, describeError, logout, type User } from "../api/client";

type Props = {
  user: User;
  /** Called after the user has logged out or deleted the account. */
  onLeft: () => void;
};

export function Account({ user, onLeft }: Props) {
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function run(action: () => Promise<void>): Promise<void> {
    setBusy(true);
    setError(null);
    try {
      await action();
      onLeft();
    } catch (failure) {
      // 401: the session ended while the page was open, so there is nothing left to show here.
      if (failure instanceof ApiError && failure.status === 401) onLeft();
      else setError(describeError(failure));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section>
      <p>Logged in as {user.email}</p>
      {error && <p role="alert">{error}</p>}
      <p>
        <button type="button" disabled={busy} onClick={() => void run(logout)}>
          Log out
        </button>
      </p>
      {confirming ? (
        <div>
          <p>This deletes your account and everything saved in it. This cannot be undone.</p>
          <button type="button" disabled={busy} onClick={() => void run(deleteAccount)}>
            Yes, delete everything
          </button>{" "}
          <button type="button" disabled={busy} onClick={() => setConfirming(false)}>
            Cancel
          </button>
        </div>
      ) : (
        <p>
          <button type="button" onClick={() => setConfirming(true)}>
            Delete my account
          </button>
        </p>
      )}
    </section>
  );
}
