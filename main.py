from fastapi import FastAPI
import psycopg
import os 

DATABASE_URL = os.getenv("DB_URL", "postgresql://user:password@localhost:5432/mydb")

app = FastAPI()

@app.get("/")
def read_root():
    return {"Hello": "World"}


@app.get("/health")
def health():
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute('SELECT 1')
    return { 'Status': 'ok'}