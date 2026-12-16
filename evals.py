import os, psycopg
import search
import requests, answers
from embeddings import OLLAMA_URL

DATABASE_URL = os.getenv("DB_URL", "postgresql://user:password@localhost:5432/mydb")

CASES = (
    ("How long does the AI analysis take?", 59),
    ("What confidence score did the analysis give?", 111),
    ("What instructions does the app give while recording a video?", 36),
    ("What does the planning manager do?", 216),
    ("Can weekly video proof be rolled up into monthly?", 233),
    ("What are the three product offerings?", 244),
    ("What problems do existing construction tools have?", 255),
    ("What is the capital of France?", None),
)

def eval_retrieval(conn, meeting_id, k=3):
    found = refused = 0
    for q,sec in CASES:
        hits = search.search(conn, q, meeting_id, k)
        if sec is None:
            ok = not hits
            refused += ok
        else:
            ok = any(start<=sec<=end for start, end, *_ in hits)
            found+=ok
        print("PASS" if ok else "FAIL", q)
    pos = sum(1 for _, s in CASES if s is not None)
    print(f"recall@{k}: {found}/{pos} no-answer: {refused}/{len(CASES)-pos}")


JUDGE = (
    "Decide if the answer is supported by the excerpts. "
    "Ignore timestamps like [01:23]. "
    "First write one short sentence of reasoning, then on the last line write VERDICT: YES or VERDICT: NO."
)

def judge(hits, answer_text):
    excerpts = "\n".join(text for _,_, text, _ in hits)
    r = requests.post(f"{OLLAMA_URL}/api/chat", json={
        "model": "llama3.2:3b",
        "messages": [
            {"role":"system", "content": JUDGE},
            {"role":"user", "content": f"Excerpts:\n{excerpts}\n\nAnswer:\n{answer_text}"}
        ],
        "stream": False,
        "options":{"temperature":0}
    })
    r.raise_for_status()
    return "YES" in r.json()["message"]["content"].strip().splitlines()[-1].upper()

def eval_answers(conn, meetingId):
    good = 0
    for q, sec in CASES:
        hits = search.search(conn, q, meetingId)
        res = answers.answer(q, hits)
        if sec is None:
            ok = res["answer"] == "I don't know"
        else:
            ok = judge(hits, res["answer"])
        good+=ok
        print("PASS" if ok else "FAIL", q, "-> ", res["answer"][:80])
    print(f"faithfulness: {good}/{len(CASES)}")


import agents

ACTION_CASES = [
    ([{"start": 12, "text": "Rahul, can you fix the login bug by 2026-12-20?"},
      {"start": 18, "text": "Sure, I'll fix the login bug."},
      {"start": 40, "text": "Priya will send the weekly report to the client."},
      {"start": 55, "text": "Nice weather today."}], 2),
    ([{"start": 0, "text": "In this demo the field engineer will be able to upload videos."},
      {"start": 9, "text": "The planning manager can review and accept the weekly report."}], 0),
    ([{"start": 5, "text": "Let's sync next week."},
      {"start": 11, "text": "Amit, please share the API docs with the team today."}], 1),
]


def eval_action_items():
    exact = 0
    for segs, expected in ACTION_CASES:
        got = len({c["function"]["arguments"].get("task", "").lower() for c in agents.extract(segs)})
        exact += got == expected
        print("PASS" if got == expected else "FAIL", f"expected {expected}, got {got}")
    print(f"action items exact: {exact}/{len(ACTION_CASES)}")

if __name__ == "__main__":
    with psycopg.connect(DATABASE_URL) as conn:
        meeting_id = conn.execute(
            "SELECT id FROM meetings WHERE title = 'demo.mp4' ORDER BY created_at DESC LIMIT 1"
        ).fetchone()[0]
        eval_retrieval(conn, meeting_id)
        eval_answers(conn, meeting_id)
        eval_action_items()
