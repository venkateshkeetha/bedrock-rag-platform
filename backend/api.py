import json

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from rag import answer_stream
from search import MIN_SCORE, NOT_COVERED, ask_question, format_sources, retrieve

app = FastAPI(title="Bedrock RAG API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class AskRequest(BaseModel):
    question: str


def sse(event, data):
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@app.post("/ask")
def ask(req: AskRequest):
    return ask_question(req.question)
    
@app.post("/ask/stream")
def ask_stream(req: AskRequest):
    matches = retrieve(req.question)
    chunks = [r for _, r in matches]
    covered = matches[0][0] >= MIN_SCORE

    def generate():
        if not covered:
            yield sse("token", NOT_COVERED)
            yield sse("done", "")
            return
        yield sse("sources", format_sources(matches))
        try:
            for token in answer_stream(req.question, chunks):
                yield sse("token", token)
        except Exception as exc:
            yield sse("error", str(exc))
        yield sse("done", "")

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache"},
    )