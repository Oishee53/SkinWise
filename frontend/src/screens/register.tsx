import { useState, type FormEvent } from "react";

import { describeError, register, type AdultAgeBand, type User } from "../api/client";

type Props = {
  band: AdultAgeBand;
  onRegistered: (user: User) => void;
  onLogin: () => void;
};

export function Register({ band, onRegistered, onLogin }: Props) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(event: FormEvent): Promise<void> {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      onRegistered(await register(email, password, band));
    } catch (failure) {
      setError(describeError(failure));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="card" onSubmit={(event) => void submit(event)}>
      <h2>Create your account</h2>
      <p>
        <label>
          Email
          <input
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
          />
        </label>
      </p>
      <p>
        <label>
          Password
          <input
            type="password"
            autoComplete="new-password"
            required
            aria-describedby="password-hint"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />
        </label>
      </p>
      <p id="password-hint">Use 10 to 200 characters.</p>
      {error && <p role="alert">{error}</p>}
      <button type="submit" disabled={busy}>
        {busy ? "Creating account…" : "Create account"}
      </button>
      <p>
        <button type="button" onClick={onLogin}>
          I already have an account
        </button>
      </p>
    </form>
  );
}
