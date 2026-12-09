"""Prediction parity: send identical MP3 + PNG files to a running Stillwell and record or compare every model output.

    python tests/trials/redesign_parity.py make    <fixtures_dir>
    python tests/trials/redesign_parity.py record  <fixtures_dir> <base_url> <out.json>
    python tests/trials/redesign_parity.py compare <before.json> <after.json>
All inputs are synthetic.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
CASES = [(11, 0.004, 0.004, 1.2, 5), (12, 0.012, 0.010, 4.0, 7), (13, 0.007, 0.006, 8.0, 9)]


def make(out):
    from tests import synth
    from tests.conftest import wave_image
    out.mkdir(parents=True, exist_ok=True)
    for i, (seed, jitter, noise, wobble, dseed) in enumerate(CASES, 1):
        x, sr = synth.vowel(10.5, f0=150, jitter=jitter, noise=noise, seed=seed)
        synth.write_wav(out / "tmp.wav", x, sr)
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(out / "tmp.wav"), "-b:a", "192k", str(out / f"case{i}.mp3")], check=True)
        wave_image(1100, 800, wobble=wobble, seed=dseed, colour=(31, 79, 209), bg=(255, 255, 255)).save(out / f"case{i}.png")
    (out / "tmp.wav").unlink()


def record(fix, base, out):
    import httpx
    results = {}
    for i in range(1, len(CASES) + 1):
        files = {"recording": (f"case{i}.mp3", (fix / f"case{i}.mp3").read_bytes(), "audio/mpeg"),
                 "drawing": (f"case{i}.png", (fix / f"case{i}.png").read_bytes(), "image/png")}
        r = httpx.post(base + "/api/analyze", files=files, timeout=180)
        r.raise_for_status()
        d = r.json()
        results[f"case{i}"] = {"errors": d["errors"], "model": d["model"],
                               "voice": d["voice"] and {"scores": d["voice"]["scores"], "features": d["voice"]["features"]},
                               "wave": d["wave"] and d["wave"]["scores"],
                               "fused": d["fused"] and {k: d["fused"][k] for k in ("scores", "classification", "voice_weight", "wave_weight")}}
    out.write_text(json.dumps(results, indent=1, sort_keys=True))
    print(f"recorded {len(results)} cases to {out.name}")


def compare(a, b):
    same = json.loads(a.read_text()) == json.loads(b.read_text())
    print("IDENTICAL" if same else "DIFFERENT")
    sys.exit(0 if same else 1)


if __name__ == "__main__":
    mode, args = sys.argv[1], sys.argv[2:]
    if mode == "make":
        make(Path(args[0]))
    elif mode == "record":
        record(Path(args[0]), args[1], Path(args[2]))
    else:
        compare(Path(args[0]), Path(args[1]))
