import json
import pathlib
import sys
from rag import embed, cosine, answer

TOP_K = 4

records = json.loads(pathlib.Path("data/index.json").read_text(encoding="utf-8"))
question = " ".join(sys.argv[1:]) or "How does adaptive bitrate streaming work?"

q_vec = embed(question)
scored = sorted(
    ((cosine(q_vec, r["embedding"]), r) for r in records),
    key=lambda pair: pair[0],
    reverse=True,
)[:TOP_K]

print("Top matches:")
for score, r in scored:
    print(f"  {score:.3f}  {r['source']} (chunk {r['chunk_id']})")

print("\nAnswer:")
print(answer(question, [r for _, r in scored]))
