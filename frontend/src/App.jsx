import { useEffect, useMemo, useRef, useState } from "react";
import "./app.css";

function GilbertLogo() {
  return (
    <div className="logo">
      <span className="logoDot" />
      <span className="logoText">Gilbert</span>
    </div>
  );
}

function Landing({ onStart }) {
  return (
    <div className="centerWrap">
      <div className="heroCard">
        <GilbertLogo />
        <h1>Hi, I’m Gilbert.</h1>
        <p className="muted">Your personal IT companion.</p>

        <button className="primaryBtn" onClick={onStart}>
          Start a chat
        </button>

        <p className="tiny muted">
          Paste rough technician notes → get a clean, professional update.
        </p>
      </div>
    </div>
  );
}

function Chat() {
  const [messages, setMessages] = useState(() => [
    {
      role: "assistant",
      content:
        "Hey — I’m Gilbert. Paste your technician notes or ask a question, and I’ll format a clean ticket update.",
    },
  ]);
  const [input, setInput] = useState("");
  const [isTyping, setIsTyping] = useState(false);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isTyping]);

  const canSend = useMemo(() => input.trim().length > 0 && !isTyping, [input, isTyping]);

  async function handleSend() {
    if (!canSend) return;

    const userText = input.trim();
    setInput("");

    setMessages((prev) => [...prev, { role: "user", content: userText }]);
    setIsTyping(true);

    try {
      const res = await fetch("http://127.0.0.1:8000/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: userText }),
      });

      if (!res.ok) {
        const text = await res.text();
        throw new Error(`Backend error ${res.status}: ${text}`);
      }

      const data = await res.json();

      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: data.output || "No output returned." },
      ]);
    } finally {
      setIsTyping(false);
    }
  }

  function handleKeyDown(e) {
    // Enter sends, Shift+Enter = newline
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  }

  return (
    <div className="appShell">
      <header className="topBar">
        <GilbertLogo />
        <button
          className="ghostBtn"
          onClick={() =>
            setMessages([
              {
                role: "assistant",
                content:
                  "Fresh chat. Paste your technician notes or ask a question, and I’ll help you out.",
              },
            ])
          }
        >
          Clear chat
        </button>
      </header>

      <main className="chatArea">
        {messages.map((m, idx) => (
          <div key={idx} className={`msgRow ${m.role}`}>
            <div className={`bubble ${m.role}`}>
              <p>{m.content}</p>
            </div>
          </div>
        ))}

        {isTyping && (
          <div className="msgRow assistant">
            <div className="bubble assistant">
              <div className="dots">
                <span />
                <span />
                <span />
              </div>
            </div>
          </div>
        )}

        <div ref={bottomRef} />
      </main>

      <footer className="composer">
        <div className="composerInner">
          <textarea
            className="input"
            placeholder="Ask Gilbert… (press Enter to send)"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            rows={1}
          />
          <button className="sendBtn" onClick={handleSend} disabled={!canSend}>
            Send
          </button>
        </div>
        <p className="tiny muted">Tip: paste raw notes — Gilbert will format them.</p>
      </footer>
    </div>
  );
}

export default function App() {
  const [started, setStarted] = useState(false);
  return started ? <Chat /> : <Landing onStart={() => setStarted(true)} />;
}