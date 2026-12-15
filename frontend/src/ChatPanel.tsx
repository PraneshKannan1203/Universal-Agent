import { FormEvent, useEffect, useRef, useState } from "react";
import { ArrowUp, Bot, Sparkles } from "lucide-react";

type Message = {
  role: "user" | "assistant";
  content: string;
};

type ChatStatus = {
  configured: boolean;
  model: string;
};

const suggestions = [
  "How does sentiment analysis work?",
  "What makes a useful research question?",
  "Summarize the difference between precision and recall.",
];

export default function ChatPanel() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [status, setStatus] = useState<ChatStatus | null>(null);
  const [checking, setChecking] = useState(true);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let active = true;
    fetch("/api/chat/status")
      .then(async (response) => {
        if (!response.ok) throw new Error("Unable to check AI chat configuration.");
        return response.json() as Promise<ChatStatus>;
      })
      .then((result) => {
        if (active) setStatus(result);
      })
      .catch((reason: unknown) => {
        if (active) setError(reason instanceof Error ? reason.message : "Unable to check AI chat configuration.");
      })
      .finally(() => {
        if (active) setChecking(false);
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, pending]);

  async function sendMessage(event: FormEvent) {
    event.preventDefault();
    const content = input.trim();
    if (!content || pending || !status?.configured) return;

    const nextMessages = [...messages, { role: "user" as const, content }];
    setMessages(nextMessages);
    setInput("");
    setError("");
    setPending(true);
    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages: nextMessages.slice(-20) }),
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || "The assistant could not answer.");
      setMessages([...nextMessages, { role: "assistant", content: payload.reply }]);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "The assistant could not answer.");
    } finally {
      setPending(false);
    }
  }

  return (
    <section className="chat-page">
      <div className="chat-heading">
        <div className="chat-heading-icon"><Sparkles size={20} /></div>
        <div>
          <p className="eyebrow">UNIVERSAL IQ ASSISTANT</p>
          <h2>Ask anything</h2>
          <span>General questions, research planning, and help understanding your results.</span>
        </div>
      </div>

      {status && !status.configured && (
        <div className="chat-setup" role="status">
          AI chat needs an OpenAI API key. Add <code>OPENAI_API_KEY</code> to your local
          <code> .env</code> file and restart the backend. The key is never sent to the browser.
        </div>
      )}
      {error && <div className="alert error" role="alert">{error}</div>}

      <div className="chat-card">
        <div className="chat-messages" ref={scrollRef} aria-live="polite">
          {messages.length === 0 && (
            <div className="chat-welcome">
              <div className="assistant-avatar"><Bot size={19} /></div>
              <div>
                <strong>Hello! I’m your Universal IQ assistant.</strong>
                <p>Ask a general question or get help planning a social intelligence search.</p>
              </div>
            </div>
          )}
          {messages.map((message, index) => (
            <div className={`chat-message ${message.role}`} key={`${index}-${message.role}`}>
              {message.role === "assistant" && <div className="assistant-avatar"><Bot size={17} /></div>}
              <div className="chat-bubble">{message.content}</div>
            </div>
          ))}
          {pending && (
            <div className="chat-message assistant">
              <div className="assistant-avatar"><Bot size={17} /></div>
              <div className="chat-bubble typing">Thinking…</div>
            </div>
          )}
          {checking && <div className="chat-config-check">Checking assistant configuration…</div>}
        </div>

        {messages.length === 0 && (
          <div className="chat-suggestions">
            {suggestions.map((suggestion) => (
              <button
                type="button"
                key={suggestion}
                disabled={!status?.configured}
                onClick={() => setInput(suggestion)}
              >
                {suggestion}
              </button>
            ))}
          </div>
        )}

        <form className="chat-composer" onSubmit={sendMessage}>
          <textarea
            value={input}
            onChange={(event) => setInput(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                event.currentTarget.form?.requestSubmit();
              }
            }}
            placeholder={status?.configured ? "Message Universal IQ…" : "Configure OPENAI_API_KEY to start chatting"}
            maxLength={4000}
            rows={2}
            disabled={!status?.configured || pending}
            aria-label="Message the AI assistant"
          />
          <button type="submit" disabled={!input.trim() || !status?.configured || pending} aria-label="Send message">
            <ArrowUp size={18} />
          </button>
        </form>
        <div className="chat-footnote">
          {status?.configured ? `Powered by ${status.model}. Chat history stays in this browser session.` : "Your provider key is kept on the backend."}
        </div>
      </div>
    </section>
  );
}
