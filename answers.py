import requests
from embeddings import OLLAMA_URL

SYSTEM = (
    "Answer the question using only the meeting excerpts provided. "
    "Cite the timestamp of every excerpt you use, like [01:23]. "
    "If the excerpts do not contain the answer, say you don't know."
)

def fmt(sec):
    return f"{int(sec)//60:02d}:{int(sec)%60:02d}"

def answer(question, hits = []):
    if not hits:
        return {
            "answer":"I don't know",
            "sources": [],
        }
    context = "\n\n".join(f"[{fmt(start)}] {text}" for start,end, text, dist in hits)
    prompt = (
        f"Excerpts:\n{context}\n\nQuestion: {question}"
    )
    r = requests.post(f"{OLLAMA_URL}/api/chat", json = {
        "model": "llama3.2:3b",
        "messages": [{"role":"system", "content": SYSTEM}, {"role": "user", "content": prompt}],
        "stream": False,
        "options": {"temperature": 0}
    })
    r.raise_for_status()
    return {
        "answer": r.json()["message"]["content"],
        "sources": [{"time": fmt(start), "text": text[:120]} for start, end, text, dist in hits],
    }

if __name__ == "__main__":
    import psycopg
    from main import DATABASE_URL
    from search import search
    q = "How long does AI analysis take?"
    q2 = "What is capital of france"
    with psycopg.connect(DATABASE_URL) as conn:
        hits = search(conn, q, "bad1b6c4-3777-474b-8b14-15fe57e93ff4")
        hits2 = search(conn, q2, "bad1b6c4-3777-474b-8b14-15fe57e93ff4")
    print(answer(q, hits))
    print(answer(q2, hits2))
