import { useEffect, useState } from "react";

import { getMe, type AdultAgeBand, type User } from "./api/client";
import { Account } from "./screens/account";
import { AgeGate } from "./screens/age-gate";
import { Home } from "./screens/home";
import { Login } from "./screens/login";
import { Profile } from "./screens/profile";
import { Register } from "./screens/register";
import { SafetyFlow } from "./screens/safety-flow";

type Screen = { name: "age" } | { name: "register"; band: AdultAgeBand } | { name: "login" };

type State =
  | { kind: "loading" }
  // unavailable: the API could not say who is logged in. The age question needs no API, so it
  // is still shown (an under-18 visitor must always get the hospital instruction).
  | { kind: "anonymous"; screen: Screen; unavailable?: boolean }
  | { kind: "user"; user: User };

const START: State = { kind: "anonymous", screen: { name: "age" } };

export function App() {
  const [state, setState] = useState<State>({ kind: "loading" });

  useEffect(() => {
    getMe().then(
      (user) => setState(user ? { kind: "user", user } : START),
      () => setState({ kind: "anonymous", screen: { name: "age" }, unavailable: true }),
    );
  }, []);

  const show = (screen: Screen) => setState({ kind: "anonymous", screen });
  const signedIn = (user: User) => setState({ kind: "user", user });

  return (
    <main>
      <h1>SkinWise</h1>
      {state.kind === "loading" && <p>Loading…</p>}
      {state.kind === "anonymous" && state.unavailable && (
        <p role="alert">SkinWise is not available right now. Wait a minute and reload the page.</p>
      )}
      {state.kind === "user" && (
        <>
          <Account user={state.user} onLeft={() => setState(START)} />
          <SafetyFlow />
          <Profile />
        </>
      )}
      {state.kind === "anonymous" && state.screen.name === "age" && (
        <AgeGate
          onContinue={(band) => show({ name: "register", band })}
          onLogin={() => show({ name: "login" })}
        />
      )}
      {state.kind === "anonymous" && state.screen.name === "register" && (
        <Register
          band={state.screen.band}
          onRegistered={signedIn}
          onLogin={() => show({ name: "login" })}
        />
      )}
      {state.kind === "anonymous" && state.screen.name === "login" && (
        <Login onLoggedIn={signedIn} onBack={() => show({ name: "age" })} />
      )}
      <footer>
        <Home />
      </footer>
    </main>
  );
}
