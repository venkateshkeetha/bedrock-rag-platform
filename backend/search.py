import json
import pathlib
from rag import embed, cosine, answer

TOP_K = 4
MIN_SCORE = 0.5
NOT_COVERED = "I don't have information on that in my documents."

_records = json.loads(pathlib.Path("data/index.json").read_text(encoding="utf-8"))


def retrieve(question, top_k=TOP_K):
    q_vec = embed(question)
    scored = sorted(
        ((cosine(q_vec, r["embedding"]), r) for r in _records),
        key=lambda pair: pair[0],
        reverse=True,
    )
    return scored[:top_k]


def format_sources(matches):
    return [
        {
            "source": r["source"],
            "chunk_id": r["chunk_id"],
            "score": round(score, 3),
            "text": r["text"],
        }
        for score, r in matches
    ]


def ask_question(question):
    matches = retrieve(question)
    if matches[0][0] < MIN_SCORE:
        return {"answer": NOT_COVERED, "sources": []}
    text = answer(question, [r for _, r in matches])
    return {"answer": text, "sources": format_sources(matches)}