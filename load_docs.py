import pathlib
import requests

TITLES = [
    "Streaming media",
    "Satellite television",
    "Content delivery network",
    "Video on demand",
    "Adaptive bitrate streaming",
    "Internet Protocol television",
    "Set-top box",
    "Digital rights management",
]

API_URL = "https://en.wikipedia.org/w/api.php"
HEADERS = {"User-Agent": "bedrock-rag-portfolio/0.1 (personal learning project)"}

out_dir = pathlib.Path("data")
out_dir.mkdir(exist_ok=True)

for title in TITLES:
    params = {
        "action": "query",
        "prop": "extracts",
        "explaintext": 1,
        "titles": title,
        "format": "json",
        "redirects": 1,
    }
    resp = requests.get(API_URL, params=params, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    pages = resp.json()["query"]["pages"]
    text = next(iter(pages.values()))["extract"]

    filename = title.lower().replace(" ", "_") + ".txt"
    (out_dir / filename).write_text(text, encoding="utf-8")
    print(f"Saved {filename}: {len(text):,} characters")
    