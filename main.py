from fastapi import FastAPI, UploadFile
import psycopg, os, transcribe, tempfile, shutil
from pgvector.psycopg import register_vector
from pgvector import Vector
import chunking, embeddings
import search, answers
from pydantic import BaseModel
from uuid import UUID

class AskRequest(BaseModel):
    question: str

DATABASE_URL = os.getenv("DB_URL", "postgresql://user:password@localhost:5432/mydb")

app = FastAPI()

def create_db_and_tables():
    with psycopg.connect(DATABASE_URL) as conn:
        currPath = os.path.dirname(__file__)
        filePath = os.path.join(currPath, './schema.sql')
        with open(filePath, 'r') as f:
            text = f.read()
            conn.execute(text)

@app.on_event("startup")
def on_startup():
    create_db_and_tables()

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


@app.post("/meetings")
def audio_upload(file: UploadFile):
    suffix = os.path.splitext(file.filename)[1]
    # delete_on_close=False: Windows locks open temp files, so close before transcribe reopens by name
    with tempfile.NamedTemporaryFile(suffix=suffix, delete_on_close=False) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp.close()
        segments = transcribe.transcribe(tmp.name)
        chunks = chunking.chunking_segments(segments=segments)
        vectors = embeddings.embed(["search_document: " + c['text'] for c in chunks])
    with psycopg.connect(DATABASE_URL) as conn:
        register_vector(conn)
        meeting_id = save_meeting(conn, file.filename, segments)
        save_chunks(conn, meeting_id, chunks, vectors)
    return {"meeting_id": meeting_id, "segments": len(segments), "chunks": len(chunks)}

@app.post("/meetings/{meetingId}/ask")
def ask(meetingId: UUID, body: AskRequest):
    with psycopg.connect(DATABASE_URL) as conn:
        hits = search.search(conn, body.question, meeting_id=meetingId)
    return answers.answer(body.question, hits)
