from fastapi import FastAPI, UploadFile, HTTPException
import psycopg, os, transcribe, tempfile, shutil
from pgvector.psycopg import register_vector
from pgvector import Vector
import chunking, embeddings
import search, answers
from pydantic import BaseModel
from uuid import UUID
from datetime import date
import agents
from contextlib import asynccontextmanager

class AskRequest(BaseModel):
    question: str

DATABASE_URL = os.getenv("DB_URL", "postgresql://user:password@localhost:5432/mydb")

def create_db_and_tables():
    with psycopg.connect(DATABASE_URL) as conn:
        currPath = os.path.dirname(__file__)
        filePath = os.path.join(currPath, './schema.sql')
        with open(filePath, 'r') as f:
            text = f.read()
            conn.execute(text)

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield

app = FastAPI(lifespan=lifespan)


@app.get("/")
def read_root():
    return {"Hello": "World"}


@app.get("/health")
def health():
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute('SELECT 1')
    return { 'Status': 'ok'}

def save_meeting(conn, title, segments):
    meeting_id = conn.execute(
        "INSERT INTO MEETINGS (title) values (%s) RETURNING id", (title,)
    ).fetchone()[0]
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT into segments (meeting_id, start_sec, end_sec, meeting_text) values (%s, %s, %s, %s)",
            [(meeting_id, s['start'], s['end'], s['text']) for s in segments],
        )
    return meeting_id

def save_chunks(conn, meeting_id, chunks, vectors):
    with conn.cursor() as curr:
        curr.executemany(
            "INSERT INTO chunks (meeting_id, start_sec, end_sec, chunk_text, embedding) values (%s, %s, %s, %s, %s)",
            [(meeting_id, c['start'], c['end'], c['text'], Vector(v)) for c,v in zip(chunks, vectors)],
        )

def save_action_items(conn, meeting_id, calls):
    seen = set()
    rows = []
    for c in calls:
        if c['function']['name'] != 'create_action_item':
            continue
        a = c['function']['arguments']
        task = (a.get('task') or "").strip()
        if not task or task.lower() in seen:
            continue
        seen.add(task.lower())
        try:
            due = date.fromisoformat(a['due_date'])
        except (KeyError, ValueError, TypeError):
            due = None
        try:
            sec = float(a['source_sec'])
        except (KeyError, ValueError, TypeError):
            sec = None
        rows.append((meeting_id, task, a.get("owner"), due, sec,))
    conn.cursor().executemany(
        "INSERT INTO action_items (meeting_id, task, owner, due_date, source_sec) VALUES (%s, %s, %s, %s, %s)",
        rows,
    )
    return len(rows)

@app.post("/meetings")
def audio_upload(file: UploadFile):
    suffix = os.path.splitext(file.filename)[1]
    # delete_on_close=False: Windows locks open temp files, so close before transcribe reopens by name
    with tempfile.NamedTemporaryFile(suffix=suffix, delete_on_close=False) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp.close()
        try:
            segments = transcribe.transcribe(tmp.name)
        except Exception:
            raise HTTPException(400, "Could not read the file as audio or video")
        if not segments:
            raise HTTPException(400, "No speech found in the file")
        chunks = chunking.chunking_segments(segments=segments)
        vectors = embeddings.embed(["search_document: " + c['text'] for c in chunks])
    calls = agents.extract(segments)
    with psycopg.connect(DATABASE_URL) as conn:
        register_vector(conn)
        meeting_id = save_meeting(conn, file.filename, segments)
        save_chunks(conn, meeting_id, chunks, vectors)
        res = save_action_items(conn, meeting_id, calls)
    return {"meeting_id": meeting_id, "segments": len(segments), "chunks": len(chunks), "action_items": res}

@app.post("/meetings/{meetingId}/ask")
def ask(meetingId: UUID, body: AskRequest):
    with psycopg.connect(DATABASE_URL) as conn:
        hits = search.search(conn, body.question, meeting_id=meetingId)
    return answers.answer(body.question, hits)


@app.get("/meetings/{meetingId}/action-items")
def list_action_items(meetingId: UUID):
    with psycopg.connect(DATABASE_URL) as conn:
        rows = conn.execute(
            "SELECT task, owner, due_date, source_sec from action_items WHERE meeting_id=%s ORDER BY source_sec",
            (meetingId, ),
        ).fetchall()
    return [
        {"task": t, "owner": o , "due_date": d, "time": answers.fmt(s) if s is not None else None}
        for t,o,d,s in rows
    ]
