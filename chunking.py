def chunking_segments(segments, max_sec=45):
    chunks = []
    current = []
    for s in segments:
        current.append(s)
        if current[-1]['end'] - current[0]['start'] >= max_sec:
            chunks.append(current)
            current = []
    if current:
        chunks.append(current)
    return [
        {"start": c[0]['start'], "end": c[-1]["end"], "text": " ".join(s["text"] for s in c)}
        for c in chunks
    ]
