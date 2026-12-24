import {
  History,
  ListChecks,
  MessageCircle,
  ShieldCheck,
  TriangleAlert,
  type LucideIcon,
} from "lucide-react";
import { useEffect, useState } from "react";

import {
  dueCheckins,
  getHealth,
  getProfile,
  getReactions,
  getRoutine,
  type Category,
  type DueCheckin,
  type Item,
  type Report,
  type User,
} from "../api/client";
import { Brand } from "../components/brand";
import { statusText } from "../components/labels";
import { Account } from "./account";
import { Ask } from "./ask";
import { CheckinScreen } from "./checkin";
import { HistoryScreen } from "./history";
import { Profile } from "./profile";
import { ReactionScreen } from "./reaction";
import { Results, type SearchRequest } from "./results";
import { RoutineScreen } from "./routine";
import { SafetyFlow } from "./safety-flow";

type View =
  | { name: "safety"; next?: SearchRequest }
  | { name: "profile"; next?: SearchRequest }
  | { name: "ask" }
  | { name: "routine" }
  | { name: "search"; request: SearchRequest }
  | { name: "reaction"; itemId: string | null; waiting?: Report }
  | { name: "checkin"; checkin: DueCheckin }
  | { name: "history" };

const TABS: { view: View; label: string; icon: LucideIcon }[] = [
  { view: { name: "safety" }, label: "Safety check", icon: ShieldCheck },
  { view: { name: "ask" }, label: "Ask", icon: MessageCircle },
  { view: { name: "routine" }, label: "My routine", icon: ListChecks },
  { view: { name: "history" }, label: "History", icon: History },
];

type Props = {
  user: User;
  onLeft: () => void;
};

/** Everything after login. "Having a reaction?" is on every screen (D-14). */
export function SignedIn({ user, onLeft }: Props) {
  const [view, setView] = useState<View>({ name: "safety" });
  const [due, setDue] = useState<DueCheckin[]>([]);
  const [waiting, setWaiting] = useState<Report | null>(null);
  const [testing, setTesting] = useState<Item | null>(null);
  const [noProfile, setNoProfile] = useState(false);
  const [hasAgent, setHasAgent] = useState(false);

  useEffect(() => {
    // Not every AI can be an agent. Without one there is no "Ask" page.
    getHealth().then(
      (health) => setHasAgent(health.agent),
      () => setHasAgent(false),
    );
  }, []);

  useEffect(() => {
    document.documentElement.scrollTop = 0; // a new page starts at the top
    // Banners only: if one cannot load, it simply shows next time.
    dueCheckins().then(setDue, () => setDue([]));
    getReactions().then(
      (reports) => setWaiting(reports.find((report) => report.question_waiting) ?? null),
      () => setWaiting(null),
    );
    getRoutine().then(
      ({ items }) => setTesting(items.find((item) => item.status === "PATCH_TESTING") ?? null),
      () => setTesting(null),
    );
    getProfile().then(
      ({ profile }) => setNoProfile(profile === null),
      () => setNoProfile(false),
    );
  }, [view]);

  function openQuestion(): void {
    setView({ name: "reaction", itemId: null, waiting: waiting ?? undefined });
  }

  /** The chat just saved a report: load its question. Without it, the warning signs are shown. */
  function openNewQuestion(): void {
    const show = (report?: Report) => setView({ name: "reaction", itemId: null, waiting: report });
    getReactions().then(
      (reports) => show(reports.find((report) => report.question_waiting)),
      () => show(),
    );
  }

  function findAnother(category: Category, replacesItemId: string | null): void {
    setView({ name: "search", request: { mode: "REPLACE", category, replacesItemId } });
  }

  const next = view.name === "safety" || view.name === "profile" ? view.next : undefined;
  const backToSearch = next ? () => setView({ name: "search", request: next }) : null;

  return (
    <>
      <header className="topbar">
        <div className="topbar-row">
          <Brand />
          <nav aria-label="Main">
            <ul>
              {TABS.filter((tab) => hasAgent || tab.view.name !== "ask").map(
                ({ view: target, label, icon: Icon }) => (
                  <li key={label}>
                    <button
                      type="button"
                      aria-current={view.name === target.name ? "page" : undefined}
                      onClick={() => setView(target)}
                    >
                      <Icon aria-hidden="true" size={20} /> {label}
                    </button>
                  </li>
                ),
              )}
            </ul>
          </nav>
          <button
            type="button"
            className="reaction-button"
            onClick={() => setView({ name: "reaction", itemId: null })}
          >
            <TriangleAlert aria-hidden="true" size={18} /> Having a reaction?
          </button>
          <Account user={user} onProfile={() => setView({ name: "profile" })} onLeft={onLeft} />
        </div>
      </header>
      <main>
        {view.name !== "reaction" && waiting && (
          <p className="banner">
            A safety question about your reaction is waiting.{" "}
            <button type="button" onClick={openQuestion}>
              Answer the safety question
            </button>
          </p>
        )}
        {/* Not on the reaction page: a warning sign may just have stopped this product. */}
        {view.name !== "routine" && view.name !== "reaction" && testing && (
          <p className="banner">
            {testing.label}: {statusText(testing)}
          </p>
        )}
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
          <SafetyFlow
            onHaveRoutine={() => setView({ name: "routine" })}
            onScratch={() => setView({ name: "search", request: { mode: "SCRATCH" } })}
            onProfile={noProfile ? () => setView({ name: "profile" }) : null}
            onBackToSearch={backToSearch}
          />
        )}
        {view.name === "profile" && (
          <>
            <Profile />
            <p>
              <button type="button" onClick={backToSearch ?? (() => setView({ name: "routine" }))}>
                {backToSearch ? "Back to my search" : "Go to my routine"}
              </button>
            </p>
          </>
        )}
        {view.name === "ask" && (
          <Ask
            onSafetyCheck={() => setView({ name: "safety" })}
            onQuestion={openNewQuestion}
            onProfile={() => setView({ name: "profile" })}
            onReaction={() => setView({ name: "reaction", itemId: null })}
            onSearch={() => setView({ name: "routine" })}
            onStarted={() => setView({ name: "routine" })}
          />
        )}
        {view.name === "routine" && (
          <RoutineScreen
            onSearch={findAnother}
            onScratch={() => setView({ name: "search", request: { mode: "SCRATCH" } })}
            onReaction={(itemId) => setView({ name: "reaction", itemId })}
          />
        )}
        {view.name === "search" && (
          <Results
            request={view.request}
            onSafetyCheck={() => setView({ name: "safety", next: view.request })}
            onQuestion={openQuestion}
            onProfile={() => setView({ name: "profile", next: view.request })}
            onStarted={() => setView({ name: "routine" })}
          />
        )}
        {view.name === "reaction" && (
          <ReactionScreen
            key={view.waiting?.id}
            itemId={view.itemId}
            waiting={view.waiting ?? null}
            onFindAnother={findAnother}
            onDone={() => setView({ name: "routine" })}
          />
        )}
        {view.name === "checkin" && (
          <CheckinScreen
            checkin={view.checkin}
            onOpenReaction={(itemId) => setView({ name: "reaction", itemId })}
            onFindAnother={findAnother}
            onDone={() => setView({ name: "routine" })}
          />
        )}
        {view.name === "history" && <HistoryScreen />}
      </main>
    </>
  );
}
