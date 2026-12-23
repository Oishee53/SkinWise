import { CircleUserRound } from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { ApiError, deleteAccount, describeError, logout, type User } from "../api/client";

type Props = {
  user: User;
  /** Called after the user has logged out or deleted the account. */
  onProfile: () => void;
  onLeft: () => void;
};

/** The account menu in the top bar: who is logged in, profile, log out, delete. */
export function Account({ user, onProfile, onLeft }: Props) {
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  const toggle = useRef<HTMLButtonElement>(null);
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) {
      setConfirming(false); // opening the menu again starts with the safe choices
      return;
    }
    const closeOutside = (event: PointerEvent) => {
      if (!box.current?.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener("pointerdown", closeOutside);
    return () => document.removeEventListener("pointerdown", closeOutside);
  }, [open]);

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
    <div
      className="account"
      ref={box}
      onKeyDown={(event) => {
        if (event.key !== "Escape" || !open) return;
        setOpen(false);
        toggle.current?.focus();
      }}
    >
      <button
        type="button"
        ref={toggle}
        className="icon-button"
        aria-label="Account menu"
        aria-expanded={open}
        onClick={() => setOpen((now) => !now)}
      >
        <CircleUserRound aria-hidden="true" size={24} />
      </button>
      {open && (
        <section className="account-panel" aria-label="Account">
          <p className="small">
            Logged in as <strong>{user.email}</strong>
          </p>
          {error && <p role="alert">{error}</p>}
          <button
            type="button"
            onClick={() => {
              setOpen(false);
              onProfile();
            }}
          >
            My skin profile
          </button>
          <button type="button" disabled={busy} onClick={() => void run(logout)}>
            Log out
          </button>
          {confirming ? (
            <>
              <p>This deletes your account and everything saved in it. This cannot be undone.</p>
              <button
                type="button"
                className="danger"
                disabled={busy}
                onClick={() => void run(deleteAccount)}
              >
                Yes, delete everything
              </button>
              <button type="button" disabled={busy} onClick={() => setConfirming(false)}>
                Cancel
              </button>
            </>
          ) : (
            <button type="button" className="danger" onClick={() => setConfirming(true)}>
              Delete my account
            </button>
          )}
        </section>
      )}
    </div>
  );
}
