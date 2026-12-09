import os, requests

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")


def embed(text):
    r = requests.post(
        f"{OLLAMA_URL}/api/embed",
        json={ "model": "nomic-embed-text", "input": text}
    )
    r.raise_for_status()
    return r.json()['embeddings']

if __name__ == "__main__":
    vectors = embed(["hello world", "meeting about progress"])
    assert len(vectors) == 2
    assert len(vectors[0]) == 768
    print("ok", vectors[0][:3])
