"""Generate the narration, one clip per sentence, with word timings (used for subtitles).

Uses the free Microsoft Edge neural text-to-speech service through the `edge-tts` package (no account, key or payment).
Only the narration text below is sent to that service. Output: video/build/narration/*.mp3 and video/build/narration.json
    python video/narrate.py [voice] [rate]
"""
import asyncio, json, sys
from pathlib import Path
import edge_tts

SENTENCES = [
    "Introducing Stillwell, an accessible machine learning research platform for Parkinson’s disease classification.",
    "The assessment begins with a sustained vowel recording, followed by uploading a hand-drawn wave.",
    "Stillwell processes these inputs through its classification pipeline and displays an experimental assessment result.",
    "Designed with accessibility and affordability in mind, Stillwell explores non-invasive approaches to preliminary screening.",
    "It is a research prototype, not a medical diagnosis.",
]
VOICE = sys.argv[1] if len(sys.argv) > 1 else "en-US-AndrewNeural"
RATE = sys.argv[2] if len(sys.argv) > 2 else "+6%"
OUT = Path(__file__).parent / "build" / "narration"


async def one(i: int, text: str):
    comm = edge_tts.Communicate(text, VOICE, rate=RATE, boundary="WordBoundary")
    words, path = [], OUT / f"s{i + 1}.mp3"
    with open(path, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                words.append({"text": chunk["text"], "start": chunk["offset"] / 1e7, "end": (chunk["offset"] + chunk["duration"]) / 1e7})
    return {"text": text, "file": path.name, "words": words}


async def main():
    OUT.mkdir(parents=True, exist_ok=True)
    clips = [await one(i, s) for i, s in enumerate(SENTENCES)]
    (OUT.parent / "narration.json").write_text(json.dumps({"voice": VOICE, "rate": RATE, "clips": clips}, indent=1), encoding="utf-8")
    print("voice", VOICE, "rate", RATE)

asyncio.run(main())
