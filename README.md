# Meeting Copilot

Ask questions about your meeting recordings and get answers that cite the exact moment in the meeting.

Meeting Copilot transcribes recordings with Whisper, stores timestamped transcript chunks as embeddings in Postgres (pgvector), and answers questions with retrieval-augmented generation. An agent extracts action items and turns them into calendar or Jira entries, and an evaluation harness tracks retrieval and answer quality.

## Status

Work in progress.

- [x] FastAPI service with Postgres + pgvector
- [x] Transcription with Whisper, with segment timestamps
- [x] Chunking and embeddings in pgvector
- [x] Question answering with timestamp citations
- [x] Action-item agent with tool calling
- [x] Evaluation harness (retrieval recall@k, answer faithfulness, action-item extraction)

## Stack

Python, FastAPI, PostgreSQL + pgvector, faster-whisper, Ollama (OpenAI optional), Docker Compose

## Run locally

Requires Docker, Git LFS, Ollama and Python 3.12+.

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

# 4. Pull the embedding and chat models (~7 GB total; Ollama must be running: `ollama serve`)
ollama pull nomic-embed-text
ollama pull llama3.2:3b
ollama pull qwen2.5:7b

# 5. Start the API
uvicorn main:app --reload
```

The model lives in `faster-whisper-base/`, which is in `.gitignore`, so a fresh clone of this repo does not include it. Step 3 is required.

Check that the API can reach the database:

```bash
curl localhost:8000/health
# {"Status":"ok"}
```

Upload a recording (audio or video). It is transcribed, split into ~45-second chunks, and embedded with `nomic-embed-text`. `qwen2.5:7b` reads the timestamped transcript and calls a `create_action_item` tool once per task. The meeting, segments, chunks and action items are stored in one transaction. A file that cannot be decoded as audio or video, or that has no speech, returns `400` and nothing is stored:

```bash
curl -F "file=@demo.mp4" localhost:8000/meetings
# {"meeting_id":"...","segments":50,"chunks":8,"action_items":0}
```

Ask a question about that meeting. The question is embedded, the closest chunks within a distance threshold are retrieved, and `llama3.2:3b` answers from those chunks only. Sources come from the retrieved chunks, so every answer carries its timestamps:

```bash
curl -X POST localhost:8000/meetings/<meeting_id>/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "How long does AI analysis take?"}'
# {"answer":"According to the excerpt [00:45], ...",
#  "sources":[{"time":"00:45","text":"..."},{"time":"01:46","text":"..."}]}
```

If nothing in the meeting is close enough to the question, the API answers "I don't know" with no sources and skips the LLM call.

List the action items extracted from a meeting, in the order they were said:

```bash
curl localhost:8000/meetings/<meeting_id>/action-items
# [{"task":"fix the login bug","owner":"Rahul","due_date":"2026-12-20","time":"00:12"}, ...]
```

Tool-call arguments from the model are validated before they are saved: duplicate tasks are dropped, and a `due_date` that is not a real `YYYY-MM-DD` date is stored as empty instead of failing the upload.

## Evaluation

`evals.py` measures each stage separately against small hand-labelled sets, so a bad score points at the stage that caused it. It needs the demo recording uploaded once (`curl -F "file=@demo.mp4" localhost:8000/meetings`):

```bash
python evals.py
```

| Eval | What it checks | Score |
|---|---|---|
| Retrieval recall@3 | For 7 questions, a chunk containing the labelled timestamp is in the top 3 results | 7/7 |
| No-answer | A question the meeting does not cover retrieves nothing, so `/ask` says "I don't know" | 1/1 |
| Answer faithfulness | An LLM judge checks that every fact in each answer is stated in the retrieved excerpts | 6/8 |
| Action items | The extractor returns exactly the labelled number of tasks on 3 short transcripts | 3/3 |

Findings:

- The retrieval distance threshold (`MAX_DIST` in `search.py`) was tuned from these results: correct chunks sit at cosine distance up to 0.43, and an off-topic question's closest chunk is at 0.52, so the threshold is 0.45. It was tuned on the same questions it is scored on, so recall@3 here is optimistic.
- The judge answers with one sentence of reasoning before its verdict. A one-word YES/NO judge rejected all 7 correct answers. The judge was checked on a planted wrong answer, which it rejects.
- Of the 2 faithfulness failures, one is a real hallucination (the model invents a third product offering) and one is the 3B judge rejecting a correct answer.
- Action-item extraction moved from `llama3.2:3b` to `qwen2.5:7b`. The 3B model turned product-demo narration ("the planning manager can review...") into action items: it scored 2/3 here and produced 4 false tasks on the demo recording. `qwen2.5:7b` scores 3/3 and produces none. Answers and the judge still use `llama3.2:3b`.

## Configuration

| Variable | Default |
|---|---|
| `DB_URL` | `postgresql://user:password@localhost:5432/mydb` |
| `DB_PORT` | `5432` (host port for Docker Postgres; change if 5432 is taken, and update `DB_URL` to match) |
| `OLLAMA_URL` | `http://localhost:11434` |
