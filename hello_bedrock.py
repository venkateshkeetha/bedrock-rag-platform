import boto3

session = boto3.Session(profile_name="myproject-profile", region_name="us-east-2")
client = session.client("bedrock-runtime")

response = client.converse(
    modelId="us.anthropic.claude-haiku-4-5-20251001-v1:0",
    messages=[{"role": "user", "content": [{"text": "Explain RAG in two sentences."}]}],
)

print(response["output"]["message"]["content"][0]["text"])