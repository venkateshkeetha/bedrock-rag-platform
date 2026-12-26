import sys
from search import retrieve

question = " ".join(sys.argv[1:])
best = {}
for score, r in retrieve(question, top_k=500):
    best.setdefault(r["source"], score)

for source, score in sorted(best.items(), key=lambda pair: -pair[1]):
    print(f"{score:.3f}  {source}")