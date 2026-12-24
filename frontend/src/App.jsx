import { useState } from "react";
import "./App.css";

const API_URL = "http://127.0.0.1:8000/ask";

export default function App() {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleAsk() {
    const q = question.trim();
    if (!q) return;
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const res = await fetch(API_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: q }),
      });
      if (!res.ok) throw new Error(`Server returned ${res.status}`);
      setResult(await res.json());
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
        <button onClick={handleAsk} disabled={loading}>
          {loading ? "Thinking..." : "Ask"}
        </button>
      </div>

      {error && <p className="error">Something went wrong: {error}</p>}

      {result && (
        <div className="card">
          <div className="answer">{result.answer}</div>
          <h3>Sources</h3>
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