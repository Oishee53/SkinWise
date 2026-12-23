import { useEffect, useState } from "react";

import { dueCheckins, type DueCheckin, type User } from "../api/client";
import { Account } from "./account";
import { CheckinScreen } from "./checkin";
import { HistoryScreen } from "./history";
import { Profile } from "./profile";
import { ReactionScreen } from "./reaction";
import { Results, type SearchRequest } from "./results";
import { RoutineScreen } from "./routine";
import { SafetyFlow } from "./safety-flow";

type View =
  | { name: "safety" }
  | { name: "routine" }
  | { name: "search"; request: SearchRequest }
  | { name: "reaction"; itemId: string | null }
  | { name: "checkin"; checkin: DueCheckin }
  | { name: "history" };

const TABS: { view: View; label: string }[] = [
  { view: { name: "safety" }, label: "Safety check" },
  { view: { name: "routine" }, label: "My routine" },
  { view: { name: "history" }, label: "History" },
];

type Props = {
  user: User;
  onLeft: () => void;
};

/** Everything after login. "Having a reaction?" is on every screen (D-14). */
export function SignedIn({ user, onLeft }: Props) {
  const [view, setView] = useState<View>({ name: "safety" });
  const [due, setDue] = useState<DueCheckin[]>([]);

  useEffect(() => {
    // A banner only: if it cannot load, the check-in simply shows next time.
    dueCheckins().then(setDue, () => setDue([]));
  }, [view]);

  return (
    <>
      <Account user={user} onLeft={onLeft} />
      <p>
        <button
          type="button"
          className="reaction-button"
          onClick={() => setView({ name: "reaction", itemId: null })}
        >
          Having a reaction?
        </button>
      </p>
      <nav aria-label="Main">
        <ul>
          {TABS.map((tab) => (
            <li key={tab.label}>
              <button
                type="button"
                aria-current={view.name === tab.view.name ? "page" : undefined}
                onClick={() => setView(tab.view)}
              >
                {tab.label}
              </button>
            </li>
          ))}
        </ul>
      </nav>
      {view.name !== "checkin" &&
        due.map((checkin) => (
          <p key={checkin.id} className="banner">
            Time for a check-in: {checkin.item.label}.{" "}
            <button type="button" onClick={() => setView({ name: "checkin", checkin })}>
              Answer now
            </button>
          </p>
        ))}

      {view.name === "safety" && (
        <>
          <SafetyFlow
            onHaveRoutine={() => setView({ name: "routine" })}
            onScratch={() => setView({ name: "search", request: { mode: "SCRATCH" } })}
          />
          {/* The profile stays on the start screen: searches need it. */}
          <Profile />
        </>
      )}
      {view.name === "routine" && (
        <RoutineScreen
          onSearch={(category, replacesItemId) =>
            setView({ name: "search", request: { mode: "REPLACE", category, replacesItemId } })
          }
          onScratch={() => setView({ name: "search", request: { mode: "SCRATCH" } })}
          onReaction={(itemId) => setView({ name: "reaction", itemId })}
        />
      )}
      {view.name === "search" && (
        <Results
          request={view.request}
          onSafetyCheck={() => setView({ name: "safety" })}
          onStarted={() => setView({ name: "routine" })}
        />
      )}
      {view.name === "reaction" && (
        <ReactionScreen itemId={view.itemId} onDone={() => setView({ name: "routine" })} />
      )}
      {view.name === "checkin" && (
        <CheckinScreen
          checkin={view.checkin}
          onOpenReaction={(itemId) => setView({ name: "reaction", itemId })}
          onDone={() => setView({ name: "routine" })}
        />
      )}
      {view.name === "history" && <HistoryScreen />}
    </>
  );
}
