import psycopg
from pgvector import Vector
from pgvector.psycopg import register_vector
import embeddings

MAX_DIST = 0.45

def search(conn, question, meeting_id, k = 3):
    register_vector(conn)
    q = Vector(embeddings.embed(["search_query: " + question])[0])
    return conn.execute(
        "SELECT start_sec, end_sec, chunk_text, embedding <=> %s as distance FROM chunks WHERE meeting_id = %s AND embedding <=> %s < %s ORDER BY distance LIMIT %s",
        (q, meeting_id, q, MAX_DIST, k),
    ).fetchall()

if __name__ ==  "__main__":
    from main import DATABASE_URL
    with psycopg.connect(DATABASE_URL) as conn:
        for start, end, text, dist in search(conn, "How long does AI analysis take?", "bad1b6c4-3777-474b-8b14-15fe57e93ff4"):
            print(f"[{start:.0f}s - {end:.0f}s] dist = {dist:.3f} text = {text[:80]}")
