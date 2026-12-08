from fastapi import FastAPI
import psycopg
import os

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
