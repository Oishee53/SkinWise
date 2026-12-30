import { useEffect, useRef, useState } from "react";

import {
  ApiError,
  askAgent,
  describeError,
  type AgentReply,
  type EarlierLine,
} from "../api/client";
import { Problem, type Exits, type Failure } from "../components/problem";
import { SearchResults } from "../components/search-results";

/** What the API takes (backend: agent_service.py and api/agent.py). */
const MAX_MESSAGE = 500;
const MAX_EARLIER = 8;
const MAX_EARLIER_TEXT = 600;

const EXAMPLES = [
  "Find a cleanser under 1000 taka",
  "Find a sunscreen that goes with my products",
  "Build a whole routine for me",
];

const MORE = "Show me more of these";

type Turn = { question: string; reply?: AgentReply; error?: Failure };

type Props = Exits & {
  onReaction: () => void;
  /** The normal product search, for when the agent cannot answer. */
  onSearch: () => void;
  onStarted: () => void;
};

/** The answer with the products shown under it, so that "a cheaper one than that" is understood. */
function saidLine({ text, searches }: AgentReply): string {
  const shown = searches
    .flatMap((search) => search.recommendations)
    .map(({ product: { name, price_bdt } }) => name + (price_bdt ? ` (${price_bdt} taka)` : ""));
  // The end of a long answer goes first: without the names the agent forgets what it showed.
  const names = shown.length > 0 ? ` Shown: ${shown.join(", ")}.` : "";
  return (text.slice(0, Math.max(0, MAX_EARLIER_TEXT - names.length)) + names).slice(
    0,
    MAX_EARLIER_TEXT,
  );
}

function earlierLines(turns: Turn[]): EarlierLine[] {
  return turns
    .flatMap(({ question, reply }): EarlierLine[] =>
      reply
        ? [
            { role: "user", text: question },
            { role: "assistant", text: saidLine(reply) },
          ]
        : [],
    )
    .slice(-MAX_EARLIER);
}

/** Fixed text, so that nobody in danger is left with only "I cannot answer". */
function EmergencyLine() {
  return (
    <p className="small">
      If you have swelling of the face or lips, trouble breathing or an eye injury, go to the
      nearest hospital emergency department now.
    </p>
  );
}

/** "Ask SkinWise" (feature 26): the agent chooses its steps, the user chooses the product.
 * The chat lives only here: leaving the page forgets it, so no old product stays on offer. */
export function Ask({ onReaction, onSearch, onStarted, ...exits }: Props) {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const newest = useRef<HTMLLIElement>(null);

  useEffect(() => {
    // Shows the start of the newest question and answer, not the end of its cards.
    newest.current?.scrollIntoView?.({ block: "start" });
  }, [turns]);

  async function ask(message: string): Promise<void> {
    const question = message.trim();
    if (busy || !question) return;
    setBusy(true);
    setText("");
    setTurns([...turns, { question }]);
    try {
      const reply = await askAgent(question, earlierLines(turns));
      setTurns([...turns, { question, reply }]);
      if (reply.kind === "safety_question") exits.onQuestion();
    } catch (e) {
      const error = e instanceof ApiError ? e : describeError(e);
      setTurns([...turns, { question, error }]);
      setText((now) => now || question); // to send it again
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-label="Ask SkinWise">
      <h2>Ask SkinWise</h2>
      <p>
        Say what you are looking for. The agent looks at your routine, searches the shop and shows
        products that passed your safety answers. Its helper agents compare products for your
        concern and with what you already use.
      </p>
      <p className="small">
        What you type is sent to Groq, an AI service, so leave out your name and health details. The
        chat is not saved, but a message about a warning sign is kept as a reaction report. Answers
        are written by AI and can be wrong.
      </p>

      {turns.length === 0 && (
        <div className="stack">
          {EXAMPLES.map((example) => (
            <button key={example} type="button" onClick={() => void ask(example)}>
              {example}
            </button>
          ))}
        </div>
      )}

      <ol className="turns">
        {turns.map(({ question, reply, error }, index) => (
          <li key={index} ref={index === turns.length - 1 ? newest : undefined}>
            <p className="question">{question}</p>
            {error && (
              <>
                <Problem error={error} {...exits} />
                <EmergencyLine />
              </>
            )}
            {reply && (
              <>
                <div className="card">
                  <p className="lines">{reply.text}</p>
                  {reply.kind === "safety_question" && (
                    <button type="button" onClick={exits.onQuestion}>
                      Answer the safety question
                    </button>
                  )}
                  {reply.kind === "reaction" && (
                    <button type="button" className="danger" onClick={onReaction}>
                      Report a reaction
                    </button>
                  )}
                  {reply.kind === "health" && (
                    <button type="button" onClick={exits.onSafetyCheck}>
                      Open the safety check
                    </button>
                  )}
                  {reply.kind === "allergy" && (
                    <button type="button" onClick={exits.onProfile}>
                      Open my profile
                    </button>
                  )}
                  {reply.kind === "unavailable" && (
                    <button type="button" onClick={onSearch}>
                      Go to the product search
                    </button>
                  )}
                  {reply.steps.length > 0 && (
                    <div className="did small">
                      <h3 id={`did-${index}`}>What I did</h3>
                      <ol aria-labelledby={`did-${index}`}>
                        {reply.steps.map((step, number) => (
                          <li key={number}>{step}</li>
                        ))}
                      </ol>
                    </div>
                  )}
                </div>
                {reply.kind !== "safety_question" &&
                  reply.searches.every((search) => search.recommendations.length === 0) && (
                    <EmergencyLine />
                  )}
                {reply.searches.map((search) => (
                  <SearchResults
                    key={search.id}
                    search={{ ...search, failure_reason: null }} // the answer already says it
                    onStarted={onStarted}
                    {...exits}
                  />
                ))}
                {reply.more > 0 && index === turns.length - 1 && (
                  <button type="button" disabled={busy} onClick={() => void ask(MORE)}>
                    Show more ({reply.more} more passed your checks)
                  </button>
                )}
              </>
            )}
          </li>
        ))}
      </ol>
      <p role="status">{busy ? "SkinWise is working on it…" : ""}</p>

      <form
        className="ask-form"
        onSubmit={(event) => {
          event.preventDefault();
          void ask(text);
        }}
      >
        <label htmlFor="ask-text">Your question</label>
        <div className="ask-row">
          <input
            id="ask-text"
            type="text"
            autoComplete="off"
            maxLength={MAX_MESSAGE}
            value={text}
            onChange={(e) => setText(e.target.value)}
          />
          <button type="submit" disabled={busy || !text.trim()}>
            Send
          </button>
        </div>
      </form>
    </section>
  );
}
