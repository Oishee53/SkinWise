import { useEffect, useRef, useState } from "react";

import {
  ApiError,
  askAgent,
  deleteChat,
  describeError,
  listChats,
  openChat,
  type AgentReply,
  type Chat,
} from "../api/client";
import { ChatList } from "../components/chat-list";
import { Problem, type Exits, type Failure } from "../components/problem";
import { SearchResults } from "../components/search-results";

/** What the API takes (backend: agent_service.py and api/agent.py). */
const MAX_MESSAGE = 500;

const EXAMPLES = [
  "Find a cleanser under 1000 taka",
  "Find a sunscreen that goes with my products",
  "Build a whole routine for me",
];

/** The open chat, so that a reload opens it again. Only its id, and only for this tab. */
const OPEN_CHAT = "skinwise.chat";

const MORE = "Show me more of these";

type Turn = { question: string; reply?: AgentReply; error?: Failure };

type Props = Exits & {
  onReaction: () => void;
  /** The normal product search, for when the agent cannot answer. */
  onSearch: () => void;
  onStarted: () => void;
};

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
 * Every chat is saved (feature 34). The server marks products from before a new safety check. */
export function Ask({ onReaction, onSearch, onStarted, ...exits }: Props) {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [chatId, setChatId] = useState<string | null>(null);
  const [chats, setChats] = useState<Chat[] | null>([]);
  const [problem, setProblem] = useState<Failure | null>(null); // with the list, not a question
  const newest = useRef<HTMLLIElement>(null);

  useEffect(() => {
    // Shows the start of the newest question and answer, not the end of its cards.
    newest.current?.scrollIntoView?.({ block: "start" });
  }, [turns]);

  useEffect(() => {
    loadList();
    const last = sessionStorage.getItem(OPEN_CHAT);
    if (last) void open(last, true);
  }, []);

  function loadList(): void {
    listChats().then(setChats, () => setChats(null));
  }

  function remember(id: string | null): void {
    setChatId(id);
    if (id) sessionStorage.setItem(OPEN_CHAT, id);
    else sessionStorage.removeItem(OPEN_CHAT);
  }

  function startNew(): void {
    remember(null);
    setTurns([]);
    setProblem(null);
  }

  /** `quiet`: a remembered chat can be gone, or belong to another account. That is no error. */
  async function open(id: string, quiet = false): Promise<void> {
    setBusy(true);
    setProblem(null);
    try {
      const chat = await openChat(id);
      setTurns(chat.turns);
      remember(id);
    } catch (e) {
      if (quiet && e instanceof ApiError && e.status === 404) remember(null);
      else setProblem(e instanceof ApiError ? e : describeError(e));
    } finally {
      setBusy(false);
    }
  }

  async function remove(id: string): Promise<void> {
    setBusy(true);
    setProblem(null);
    try {
      await deleteChat(id);
      if (id === chatId) startNew();
    } catch (e) {
      setProblem(e instanceof ApiError ? e : describeError(e));
    } finally {
      setBusy(false);
      loadList();
    }
  }

  async function ask(message: string): Promise<void> {
    const question = message.trim();
    if (busy || !question) return;
    setBusy(true);
    setText("");
    setTurns([...turns, { question }]);
    try {
      const reply = await askAgent(question, chatId);
      setTurns([...turns, { question, reply }]);
      remember(reply.chat_id);
      loadList();
      if (reply.kind === "safety_question") exits.onQuestion();
    } catch (e) {
      const error = e instanceof ApiError ? e : describeError(e);
      setTurns([...turns, { question, error }]);
      if (e instanceof ApiError && e.status === 404) remember(null); // deleted somewhere else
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
        What you type is sent to Groq, an AI service, so leave out your name and health details.
        Your chats are saved in your account until you delete them. A message about a warning sign
        is also kept as a reaction report, even after that. Answers are written by AI and can be
        wrong.
      </p>

      <div className="chat-bar">
        <ChatList
          chats={chats}
          openId={chatId}
          busy={busy}
          onOpen={(id) => void open(id)}
          onDelete={(id) => void remove(id)}
        />
        {turns.length > 0 && (
          <button type="button" disabled={busy} onClick={startNew}>
            New chat
          </button>
        )}
      </div>
      <Problem error={problem} {...exits} />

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
                {reply.searches.some((search) => search.expired) && (
                  <p>
                    Your safety check or profile has changed since this answer, so its products
                    cannot be chosen any more.{" "}
                    <button type="button" disabled={busy} onClick={() => void ask(question)}>
                      Search again
                    </button>
                  </p>
                )}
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
