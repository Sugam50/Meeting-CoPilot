from faster_whisper import WhisperModel
import os

currPath = os.path.dirname(__file__)
modelPath = os.path.join(currPath, 'faster-whisper-base')

model = WhisperModel(modelPath, device="cpu", compute_type="int8")

def transcribe(path):
    segments, info = model.transcribe(path)
    result = []
    for s in segments:
        result.append({"start": s.start, "end": s.end, "text": s.text.strip()})
    return result
