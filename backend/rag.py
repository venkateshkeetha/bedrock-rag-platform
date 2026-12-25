import json
import math
import boto3

session = boto3.Session(profile_name="myproject-profile", region_name="us-east-2")
client = session.client("bedrock-runtime")

EMBED_MODEL = "amazon.titan-embed-text-v2:0"
#CHAT_MODEL = "us.anthropic.claude-haiku-4-5-20251001-v1:0"
CHAT_MODEL = "us.amazon.nova-lite-v1:0"

def embed(text):
    body = json.dumps({"inputText": text, "dimensions": 256, "normalize": True})
    response = client.invoke_model(modelId=EMBED_MODEL, body=body)
    return json.loads(response["body"].read())["embedding"]


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    return dot / (norm_a * norm_b)

def _build_request(question, chunks):
    context = "\n\n".join(
        f"[{i + 1}] (source: {c['source']})\n{c['text']}" for i, c in enumerate(chunks)
    )
    system = "Answer using only the numbered context. If the context doesn't contain the answer, say you don't know. Cite sources like [1]."
    prompt = f"Context:\n{context}\n\nQuestion: {question}"
    return {
        "modelId": CHAT_MODEL,
        "system": [{"text": system}],
        "messages": [{"role": "user", "content": [{"text": prompt}]}],
        "inferenceConfig": {"maxTokens": 500, "temperature": 0},
    }


def answer(question, chunks):
    response = client.converse(**_build_request(question, chunks))
    return response["output"]["message"]["content"][0]["text"]


def answer_stream(question, chunks):
    response = client.converse_stream(**_build_request(question, chunks))
    for event in response["stream"]:
        if "contentBlockDelta" in event:
            yield event["contentBlockDelta"]["delta"].get("text", "")


