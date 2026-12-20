import pathlib


def chunk_text(text, max_chars=3000, overlap=200):
    if overlap >= max_chars:
        raise ValueError("overlap must be smaller than max_chars")
    chunks = []
    start = 0
    while start < len(text):
        end = start + max_chars
        chunks.append(text[start:end])
        if end >= len(text):
            break
        start = end - overlap
    return chunks


if __name__ == "__main__":
    total = 0
    for path in sorted(pathlib.Path("data").glob("*.txt")):
        text = path.read_text(encoding="utf-8")
        chunks = chunk_text(text)
        total += len(chunks)
        print(f"{path.name}: {len(text):,} chars -> {len(chunks)} chunks")
    print(f"Total chunks: {total}")