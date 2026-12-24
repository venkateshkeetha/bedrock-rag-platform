import json
import boto3
import math

session = boto3.Session(profile_name="myproject-profile",region_name="us-east-2")
client = session.client(service_name="bedrock-runtime")

EMBED_MODEL = "amazon.titan-embed-text-v2:0"

def embed(text):
    body = json.dumps({"inputText": text, "dimensions": 256, "normalize": True})
    response = client.invoke_model(modelId=EMBED_MODEL, body=body)
    return json.loads(response["body"].read())["embedding"]

def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    return dot / (norm_a * norm_b)

q = embed("How do CDNs make websites load faster?")
similar = embed("Content delivery networks cache copies of content close to users.")
unrelated = embed("The recipe calls for two cups of flour and a pinch of salt.")

print("vector length:", len(q))
print("similar:  ", round(cosine(q, similar), 3))
print("unrelated:", round(cosine(q, unrelated), 3))

    