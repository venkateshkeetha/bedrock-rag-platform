# Streaming Tech Q&A: a RAG app on AWS Bedrock

Ask questions about streaming and TV technology and get answers grounded in a set of indexed Wikipedia articles, with the source passages shown and the answer streamed word by word.

I built this to get hands-on with the full retrieval-augmented generation (RAG) stack: chunking, embeddings, similarity search, grounded prompting, evaluation, an API, and a streaming React UI.

<!-- TODO: add a screenshot or short GIF of the app here, e.g. ![Demo](docs/demo.png) -->

## What it does

- Answers questions using only retrieved context, and cites sources like `[1]`.
- Shows the retrieved passages with their similarity scores.
- Streams the answer as it is generated (Server-Sent Events).
- Refuses to answer when the documents do not cover the question, instead of guessing.
- Includes a small retrieval evaluation (hit rate and mean reciprocal rank).

## Architecture

```mermaid
flowchart LR
    subgraph Indexing["Indexing (run once)"]
        direction LR
        W["Wikipedia articles"] --> C["Chunker"] --> E["Titan embeddings"] --> I[("index.json")]
    end
    subgraph Query["Query path (per question)"]
        direction LR
        R["React app"] -->|question| A["FastAPI"]
        A --> S["Retrieval"]
        S --> L["Bedrock LLM"]
        L -->|tokens| A
        A -->|"SSE stream"| R
    end
    I -.->|vectors| S
```

**Indexing:** eight Wikipedia articles are split into 1,000-character chunks with 200 characters of overlap (288 chunks). Each chunk is embedded with Amazon Titan Text Embeddings V2 (256 dimensions, normalized) and stored with its text and source in a JSON file.

**Query path:** the question is embedded with the same model and compared to every stored vector using cosine similarity. The top 4 chunks go into a grounded prompt, and the model answers using only that context. If the best match scores below 0.5, the model is not called and the app says the documents do not cover the question.

## Tech stack

| Layer | Choice |
|---|---|
| Frontend | React (Vite), plain `fetch` stream reader |
| Backend | Python, FastAPI, Uvicorn |
| Embeddings | Amazon Titan Text Embeddings V2 via Bedrock |
| Chat model | Amazon Nova Lite via Bedrock (`converse` and `converse_stream`) |
| Vector store | Flat JSON index with brute-force cosine search |
| Auth to AWS | AWS CLI login profile, no keys in code |

## Evaluation

Retrieval is tested with questions whose correct source article is known. A question counts as a hit if that article appears in the top 4 results.

| Question set | Hit rate @4 | MRR |
|---|---|---|
| 8 questions worded like the article titles | 8/8 | 1.00 |
| 6 questions in everyday, paraphrased wording | 5/6 | 0.83 |

The one miss was a question about shows being "stored near my house", which describes content delivery networks without using their vocabulary. This is a small test set, so these numbers show the pipeline works, not that it is production-grade.

Run it with `python eval.py` from `backend/`.

## Design decisions and trade-offs

- **Chunk size (1,000 characters, 200 overlap):** a starting point that keeps each chunk about one idea while overlap protects ideas that straddle a boundary. Chosen to be tuned against the eval set.
- **Flat JSON index instead of a vector database:** with 288 chunks, brute-force search is instant and easy to inspect. A production system would use an indexed store such as pgvector or OpenSearch for fast approximate search, incremental updates, and metadata filters.
- **Similarity threshold (0.5):** chosen by comparing top scores for in-scope and out-of-scope questions. It avoids paying for a model call that would only produce a guess.
- **Server-Sent Events for streaming:** one-directional streaming from server to browser is all this needs, and it is simpler than WebSockets. The frontend reads the stream with `fetch` because `EventSource` cannot send a POST body.
- **Nova Lite as the chat model:** the pipeline is model-agnostic through the `converse` API, so swapping in a Claude model is a one-line change once the account has completed Anthropic's use-case form.

## Run it locally

Prerequisites: Python 3.12 or newer, Node.js 20 or newer, AWS CLI v2.32 or newer, and an AWS account with Bedrock model access in `us-east-2`.

```bash
git clone https://github.com/venkateshkeetha/bedrock-rag-platform.git
cd bedrock-rag-platform

# Backend
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
aws login --profile myproject-profile      # the profile name used in backend/rag.py

cd backend
python load_docs.py                         # downloads the articles into data/
python build_index.py                       # embeds the chunks into data/index.json
uvicorn api:app --reload                    # API on http://127.0.0.1:8000
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev                                 # app on http://localhost:5173
```

## Project structure

```
backend/
  api.py            FastAPI app: /ask and /ask/stream
  search.py         retrieval, threshold, source formatting
  rag.py            Bedrock helpers: embeddings, answers, streaming
  chunker.py        text splitting
  load_docs.py      downloads source articles
  build_index.py    builds the vector index
  eval.py           retrieval evaluation
  ask.py            command-line version
frontend/           React chat UI
docs/               architecture notes
```

## Limitations and next steps

- Flat index; move to a vector database for scale and filtering.
- Retrieval struggles with heavily paraphrased questions. Ideas to test: query rewriting, hybrid keyword plus vector search, and reranking.
- The evaluation set is small and only measures retrieval, not answer faithfulness.
- The similarity threshold is hand-tuned on a few examples.
- No authentication, rate limiting, or deployment yet.
- Planned: an agent version that decides when and how to search using tool use.

## Data

Article text comes from Wikipedia and is licensed CC BY-SA 4.0. It is downloaded by the loader script and is not stored in this repository.