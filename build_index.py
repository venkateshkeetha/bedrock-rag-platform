import json
import pathlib
from chunker import chunk_text
from rag import embed

records = []
for path in sorted(pathlib.Path("data").glob("*.txt")):
    text = path.read_text(encoding="utf-8")
    for i, chunk in enumerate(chunk_text(text)):
        records.append(
            {"source": path.name, "chunk_id": i, "text": chunk, "embedding": embed(chunk)}
        )
    print(f"Embedded {path.name}")

pathlib.Path("data/index.json").write_text(json.dumps(records), encoding="utf-8")
print(f"Saved {len(records)} chunks")