from fastapi import FastAPI, UploadFile
import psycopg
import os
import tempfile
import shutil
import transcribe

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

def save_meeting(title, segments):
    with psycopg.connect(DATABASE_URL) as conn:
        meeting_id = conn.execute(
            "INSERT INTO MEETINGS (title) values (%s) RETURNING id", (title,)
        ).fetchone()[0]
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT into segments (meeting_id, start_sec, end_sec, meeting_text) values (%s, %s, %s, %s)",
                [(meeting_id, s['start'], s['end'], s['text']) for s in segments],
            )
    return meeting_id

@app.post("/meetings")
def audio_upload(file: UploadFile):
    suffix = os.path.splitext(file.filename)[1]
    # delete_on_close=False: Windows locks open temp files, so close before transcribe reopens by name
    with tempfile.NamedTemporaryFile(suffix=suffix, delete_on_close=False) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp.close()
        segments = transcribe.transcribe(tmp.name)
    meeting_id = save_meeting(file.filename, segments)
    return {"meeting_id": meeting_id, "segments": len(segments)}
