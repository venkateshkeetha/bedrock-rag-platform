import json
import pathlib
from rag import embed, cosine

TOP_K = 4

EVAL_SET = [
    ("Why does my video get blurry when my wifi dips and then sharpen again?", "adaptive_bitrate_streaming.txt"),
    ("How do popular shows load quickly by being stored near my house?", "content_delivery_network.txt"),
    ("What technology stops people from copying movies they paid to watch?", "digital_rights_management.txt"),
    ("Why do I need an extra box next to my TV to get channels?", "set-top_box.txt"),
    ("How does a signal from space reach a dish on a roof?", "satellite_television.txt"),
    ("Can I pick a film and watch it any time instead of a schedule?", "video_on_demand.txt"),
]

records = json.loads(pathlib.Path("data/index.json").read_text(encoding="utf-8"))

hits = 0
reciprocal_ranks = []

for question, expected in EVAL_SET:
    q_vec = embed(question)
    ranked = sorted(records, key=lambda r: cosine(q_vec, r["embedding"]), reverse=True)

    rank = None
    for position, r in enumerate(ranked[:TOP_K], start=1):
        if r["source"] == expected:
            rank = position
            break

    if rank:
        hits += 1
        reciprocal_ranks.append(1 / rank)
    else:
        reciprocal_ranks.append(0)

    status = f"found at rank {rank}" if rank else "MISSED"
    print(f"{status:<18} {question}")

print(f"\nHit rate @{TOP_K}: {hits}/{len(EVAL_SET)}")
print(f"Mean reciprocal rank: {sum(reciprocal_ranks) / len(reciprocal_ranks):.2f}")