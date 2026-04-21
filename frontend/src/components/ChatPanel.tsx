import { FormEvent, useState } from "react";

import type { ChatMessage } from "../types";

interface ChatPanelProps {
  messages: ChatMessage[];
  warnings: string[];
  isPending: boolean;
  onSend: (message: string) => Promise<void> | void;
}

export function ChatPanel({ messages, warnings, isPending, onSend }: ChatPanelProps) {
  const [message, setMessage] = useState("");

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = message.trim();
    if (!trimmed || isPending) {
      return;
    }
    setMessage("");
    await onSend(trimmed);
  }

  return (
    <section className="chat-panel">
      <div className="panel-header">
        <div>
          <h3>Agent Chat</h3>
          <p className="subtle">Ask for analysis, cleaning, charts, or exports.</p>
        </div>
        <span className="pill">{isPending ? "Thinking..." : "Ready"}</span>
      </div>

      <div className="message-list">
        {messages.length === 0 ? (
          <div className="message assistant">
            Coba prompt seperti: `buat chart top 10 country by revenue` atau `hapus baris
            customer_id kosong lalu export ke xlsx`.
          </div>
        ) : (
          messages.map((entry, index) => (
            <div className={`message ${entry.role}`} key={`${entry.role}-${index}`}>
              <strong>{entry.role === "user" ? "You" : "Agent"}</strong>
              <p>{entry.content}</p>
            </div>
          ))
        )}
      </div>

      {warnings.length > 0 ? (
        <div className="warning-stack">
          {warnings.map((warning) => (
            <div className="inline-warning" key={warning}>
              {warning}
            </div>
          ))}
        </div>
      ) : null}

      <form className="chat-form" onSubmit={handleSubmit}>
        <textarea
          rows={4}
          value={message}
          onChange={(event) => setMessage(event.target.value)}
          placeholder="Ask the agent to analyze, clean, chart, or export the dataset..."
        />
        <button type="submit" disabled={isPending || !message.trim()}>
          {isPending ? "Sending..." : "Send"}
        </button>
      </form>
    </section>
  );
}
