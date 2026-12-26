import json
import re
import sys

from botocore.exceptions import ClientError

from rag import client, CHAT_MODEL
from search import retrieve, MIN_SCORE, NOT_COVERED

MAX_STEPS = 5
CHUNKS_PER_QUERY = 3
NO_RESULTS = "No relevant passages found."
UNGROUNDED = "I found related passages but could not produce an answer that cites them. Please try rephrasing."
MODEL_ERROR = "Something went wrong while generating the answer. Please try again."

SYSTEM = """You answer questions about streaming and TV technology using a document search tool.
Always search before answering. The search tool takes a list of queries: pass one short query per topic. For a comparison of A and B, pass two queries, one for A and one for B.
Write each query using the technical terms an encyclopedia article would use (for example 'adaptive bitrate streaming' or 'buffering'), not the user's casual wording. If a search finds nothing, try once more with different technical terms.
Answer only from the tool results, never from your own knowledge, and cite the source file names in square brackets like [file.txt] after each claim.
If the results do not cover the question, say so plainly."""

TOOL_CONFIG = {
    "tools": [
        {
            "toolSpec": {
                "name": "search_documents",
                "description": "Search the document collection about streaming and TV technology. Returns the most relevant passages with their source file names.",
                "inputSchema": {
                    "json": {
                        "type": "object",
                        "properties": {
                            "queries": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "One short search query per topic. For a comparison of A and B, pass two queries: one for A and one for B.",
                            }
                        },
                        "required": ["queries"],
                    }
                },
            }
        }
    ]
}


def search_documents(queries):
    if isinstance(queries, str):
        queries = [queries]
    found = {}
    for query in queries[:3]:
        for score, r in retrieve(query, top_k=CHUNKS_PER_QUERY):
            if score < MIN_SCORE:
                continue
            key = (r["source"], r["chunk_id"])
            if key not in found or score > found[key][0]:
                found[key] = (score, r)
    if not found:
        return NO_RESULTS
    return "\n\n".join(
        f"[{r['source']}] (score {score:.2f})\n{r['text']}" for score, r in found.values()
    )


TOOL_FUNCTIONS = {"search_documents": search_documents}


def clean(text):
    return re.sub(r"<thinking>.*?</thinking>", "", text, flags=re.DOTALL).strip()


def call_model(**kwargs):
    for _ in range(2):
        try:
            return client.converse(**kwargs)
        except ClientError as exc:
            if exc.response["Error"]["Code"] != "ModelErrorException":
                raise
    return None


def run_agent(question, verbose=True, trace=None):
    messages = [{"role": "user", "content": [{"text": question}]}]
    retrieved_sources = set()
    trace = trace if trace is not None else {}
    trace["queries"] = []
    trace["sources"] = retrieved_sources
    reminded = False

    for step in range(1, MAX_STEPS + 1):
        tool_config = dict(TOOL_CONFIG)
        if step == 1:
            tool_config["toolChoice"] = {"any": {}}

        request = dict(
            modelId=CHAT_MODEL,
            system=[{"text": SYSTEM}],
            messages=messages,
            toolConfig=tool_config,
            inferenceConfig={"maxTokens": 800, "temperature": 0},
        )
        response = call_model(**request)
        if response is None and "toolChoice" in tool_config:
            request["toolConfig"] = TOOL_CONFIG
            response = call_model(**request)
        if response is None:
            if verbose:
                print("guard: model produced an invalid tool call twice")
            return MODEL_ERROR

        message = response["output"]["message"]
        messages.append(message)

        if verbose:
            print(f"step {step}: stop_reason={response['stopReason']}")

        if response["stopReason"] != "tool_use":
            text = clean("".join(b["text"] for b in message["content"] if "text" in b))
            trace["raw"] = text
            if not retrieved_sources:
                if verbose:
                    print("guard: no passages were ever retrieved")
                return NOT_COVERED
            if not any(source in text for source in retrieved_sources):
                if not reminded:
                    reminded = True
                    if verbose:
                        print("guard: no citations, asking the model to add them")
                    messages.append(
                        {
                            "role": "user",
                            "content": [
                                {
                                    "text": "Rewrite your answer, citing the source file names in square brackets, like [file.txt], after each claim."
                                }
                            ],
                        }
                    )
                    continue
                if verbose:
                    print("guard: answer cites no retrieved source")
                return UNGROUNDED
            return text

        results = []
        for block in message["content"]:
            if "toolUse" not in block:
                continue
            call = block["toolUse"]
            trace["queries"].append(call["input"])
            if verbose:
                print(f"step {step}: {call['name']}({json.dumps(call['input'])})")
            func = TOOL_FUNCTIONS.get(call["name"])
            try:
                output = func(**call["input"]) if func else f"Unknown tool: {call['name']}"
            except Exception as exc:
                output = f"Tool error: {exc}"
            if output != NO_RESULTS:
                retrieved_sources.update(
                    re.findall(r"^\[([^\]]+\.txt)\]", output, flags=re.MULTILINE)
                )
            if verbose:
                print(f"   sources retrieved so far: {sorted(retrieved_sources)}")
            results.append(
                {"toolResult": {"toolUseId": call["toolUseId"], "content": [{"text": output}]}}
            )
        messages.append({"role": "user", "content": results})

    return "Stopped: reached the step limit without a final answer."


if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or "Compare satellite television with IPTV"
    print(run_agent(q))