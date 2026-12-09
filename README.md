# Meeting Copilot

Ask questions about your meeting recordings and get answers that cite the exact moment in the meeting.

Meeting Copilot transcribes recordings with Whisper, stores timestamped transcript chunks as embeddings in Postgres (pgvector), and answers questions with retrieval-augmented generation. An agent extracts action items and turns them into calendar or Jira entries, and an evaluation harness tracks retrieval and answer quality.

## Status

Work in progress.

- [x] FastAPI service with Postgres + pgvector
- [x] Transcription with Whisper, with segment timestamps
- [ ] Chunking and embeddings in pgvector
- [ ] Question answering with timestamp citations
- [ ] Action-item agent with tool calling
- [ ] Evaluation harness (retrieval recall@k, answer faithfulness)

## Stack

Python, FastAPI, PostgreSQL + pgvector, faster-whisper, Ollama (OpenAI optional), Docker Compose

## Run locally

Requires Docker, Git LFS and Python 3.12+.

```bash
# 1. Start Postgres with pgvector
docker compose up -d

# 2. Install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 3. Download the Whisper model (~140 MB)
git lfs install
git clone https://huggingface.co/Systran/faster-whisper-base

# 4. Start the API
uvicorn main:app --reload
```

The model lives in `faster-whisper-base/`, which is in `.gitignore`, so a fresh clone of this repo does not include it. Step 3 is required.

Check that the API can reach the database:

```bash
curl localhost:8000/health
# {"Status":"ok"}
```

Upload a recording (audio or video) to transcribe it and store its segments:

```bash
curl -F "file=@demo.mp4" localhost:8000/meetings
# {"meeting_id":"...","segments":50}
```

## Configuration

| Variable | Default |
|---|---|
| `DB_URL` | `postgresql://user:password@localhost:5432/mydb` |
| `DB_PORT` | `5432` (host port for Docker Postgres; change if 5432 is taken, and update `DB_URL` to match) |
