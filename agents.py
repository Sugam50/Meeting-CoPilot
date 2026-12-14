import requests
from embeddings import OLLAMA_URL

TOOLS = [{
    "type": "function",
    "function": {
        "name": "create_action_item",
        "description": "Save one task that someone in the meeting agreed to do.",
        "parameters": {
            "type": "object",
            "properties": {
                "task": {"type":"string","description": "what has to be done"},
                "owner": {"type":"string", "description": "who will do it"},
                "due_date":{"type":"string", "description": "YYYY-MM-DD, only if a date is stated"},
                "source_sec":{"type":"number", "description":"Seconds value from the [Ns] label of the line where the task is said"}
            },
            "required": ["task", "source_sec"],
        },
    },
}]

SYSTEM = (
    "You read meeting transcripts and extract action items. "
    "An action item is a concrete task that a specific person explicitly commits to "
    "or is explicitly asked to do, usually with words like 'can you', 'please', 'I will', 'by Friday'. "
    "These are NOT action items: describing how a product or feature works, demo narration, "
    "'you will be able to', general plans, or things that already happened. "
    "Call create_action_item once per real task. "
    "If there are none, do not call any tool and reply 'No action items'."
)

def extract(segments):
    transcript = "\n".join(f"[{s["start"]:.0f}s]  {s['text']}" for s in segments)
    r = requests.post(f"{OLLAMA_URL}/api/chat", json={
        "model": "llama3.2:3b",
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": transcript}
        ],
        "tools": TOOLS,
        "stream": False,
        "options": {"temperature":0}
    })
    r.raise_for_status()
    return r.json()["message"].get("tool_calls", [])

if __name__ == "__main__":
    sample = [
        {"start": 12, "text": "Rahul, can you fix the login bug by 2026-12-20?"},
        {"start": 18, "text": "Sure, I'll fix the login bug."},
        {"start": 40, "text": "Priya will send the weekly report to the client."},
        {"start": 55, "text": "Nice weather today."},
    ]
    for call in extract(sample):
        print(call["function"]["name"], call["function"]["arguments"])
