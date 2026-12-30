import { useState } from "react";

import type { Chat } from "../api/client";
import { formatDate } from "./labels";

type Props = {
  /** null: the list could not be loaded. */
  chats: Chat[] | null;
  openId: string | null;
  busy: boolean;
  onOpen: (id: string) => void;
  onDelete: (id: string) => void;
};

/** The saved chats, closed until the user wants them. Deleting takes a second click. */
export function ChatList({ chats, openId, busy, onOpen, onDelete }: Props) {
  const [confirming, setConfirming] = useState<string | null>(null);
  if (!chats) return <p className="small">We could not load your chats. You can still ask.</p>;
  return (
    <details className="chats">
      <summary>Your chats ({chats.length})</summary>
      {chats.length === 0 && <p className="small">Your chats will be listed here.</p>}
      <ul>
        {chats.map(({ id, title, used_at }) => (
          <li key={id}>
            <button
              type="button"
              className="chat-title"
              disabled={busy}
              aria-current={id === openId ? "true" : undefined}
              onClick={() => onOpen(id)}
            >
              <span>{title}</span> <span className="small">{formatDate(used_at)}</span>
            </button>
            {confirming === id ? (
              <>
                <button
                  type="button"
                  className="danger"
                  disabled={busy}
                  onClick={() => {
                    setConfirming(null);
                    onDelete(id);
                  }}
                >
                  Yes, delete this chat
                </button>
                <button type="button" onClick={() => setConfirming(null)}>
                  Cancel
                </button>
              </>
            ) : (
              <button
                type="button"
                className="danger"
                disabled={busy}
                aria-label={`Delete the chat ${title}`}
                onClick={() => setConfirming(id)}
              >
                Delete
              </button>
            )}
          </li>
        ))}
      </ul>
    </details>
  );
}
