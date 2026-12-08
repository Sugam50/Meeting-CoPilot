# Meeting Copilot

Ask questions about your meeting recordings and get answers that cite the exact moment in the meeting.

Meeting Copilot transcribes recordings with Whisper, stores timestamped transcript chunks as embeddings in Postgres (pgvector), and answers questions with retrieval-augmented generation. An agent extracts action items and turns them into calendar or Jira entries, and an evaluation harness tracks retrieval and answer quality.

## Status

Work in progress.

- [x] FastAPI service with Postgres + pgvector
- [ ] Transcription with Whisper, with segment timestamps
- [ ] Chunking and embeddings in pgvector
- [ ] Question answering with timestamp citations
- [ ] Action-item agent with tool calling
- [ ] Evaluation harness (retrieval recall@k, answer faithfulness)

## Stack

Python, FastAPI, PostgreSQL + pgvector, faster-whisper, Ollama (OpenAI optional), Docker Compose

## Run locally

Requires Docker and Python 3.11+.

```bash
# 1. Start Postgres with pgvector
docker compose up -d

# 2. Install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 3. Start the API
uvicorn main:app --reload
```

Check that the API can reach the database:

```bash
curl localhost:8000/health
# {"Status":"ok"}
```

## Configuration

| Variable | Default |
|---|---|
| `DB_URL` | `postgresql://user:password@localhost:5432/mydb` |
