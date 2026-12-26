import { useState } from "react";
import "./App.css";

const STREAM_URL = "http://127.0.0.1:8000/ask/stream";

const EXAMPLES = [
  "How does adaptive bitrate streaming work?",
  "What is a CDN and why does it reduce latency?",
  "How does DRM protect content?",
  "Who won the 2018 World Cup?",
];

export default function App() {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  function handleEvent(message) {
    const lines = message.split("\n");
    const event = lines.find((l) => l.startsWith("event: "))?.slice(7);
    const dataLine = lines.find((l) => l.startsWith("data: "))?.slice(6);
    if (!event || dataLine === undefined) return;
    const data = JSON.parse(dataLine);

    if (event === "sources") {
      setResult((prev) => ({ ...prev, sources: data }));
    } else if (event === "token") {
      setResult((prev) => ({ ...prev, answer: prev.answer + data }));
    } else if (event === "error") {
      setError(data);
    }
  }

  async function handleAsk(text = question) {
    const q = text.trim();
    if (!q) return;
    setLoading(true);
    setError("");
    setResult({ answer: "", sources: [] });

    try {
      const res = await fetch(STREAM_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: q }),
      });
      if (!res.ok || !res.body) throw new Error(`Server returned ${res.status}`);

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const messages = buffer.split("\n\n");
        buffer = messages.pop();
        for (const message of messages) handleEvent(message);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app">
      <h1>Streaming Tech Q&A</h1>
      <p className="subtitle">Ask questions about streaming and TV technology.</p>

      <div className="ask-row">
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && handleAsk()}
          placeholder="e.g. How do CDNs reduce latency?"
        />
        <button onClick={() => handleAsk()} disabled={loading}>
          {loading ? "Thinking..." : "Ask"}
        </button>
      </div>

      <div className="examples">
        {EXAMPLES.map((ex) => (
          <button
            key={ex}
            className="chip"
            disabled={loading}
            onClick={() => {
              setQuestion(ex);
              handleAsk(ex);
            }}
          >
            {ex}
          </button>
        ))}
      </div>

      {error && <p className="error">Something went wrong: {error}</p>}

      {result && (
        <div className="card">
          <div className="answer">{result.answer}</div>
          {result.sources.length > 0 && <h3>Sources</h3>}
          {result.sources.map((s, i) => (
            <div className="source" key={i}>
              <div className="meta">
                [{i + 1}] {s.source} (chunk {s.chunk_id}, score {s.score})
              </div>
              <p>{s.text.slice(0, 200)}...</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}