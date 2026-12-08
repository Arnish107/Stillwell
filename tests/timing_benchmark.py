"""End-to-end timing through the real HTTP API (not a pytest test; run by hand).

    python tests/timing_benchmark.py http://127.0.0.1:7860 path/to/drawing.pdf "label" reports/timing_x.json

8 requests with different synthetic 10-second recordings plus a PDF drawing (after one warm-up request), then 4 voice-only and
4 drawing-only. Time = upload + the server's whole analysis; it excludes the 10 s of recording. Synthetic audio exercises the
pipeline; it says nothing about accuracy. For a protected Vercel preview, pass --vercel <deployment-url> to use `vercel curl`.
"""
import json, os, statistics, sys, tempfile, time, urllib.request, uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests.synth import encode, vowel, write_wav  # noqa: E402

base, pdf_path, label, out = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
pdf = Path(pdf_path).read_bytes()
d = Path(tempfile.mkdtemp()); blobs = []
for i, (f0, jit, noise) in enumerate([(110, .004, .002), (130, .006, .01), (160, .003, .02), (190, .01, .03), (220, .008, .01), (100, .002, .001), (145, .012, .05), (175, .005, .005)]):
    x, sr = vowel(10.0, f0=f0, jitter=jit, noise=noise, seed=40 + i)
    write_wav(d / f"{i}.wav", x, sr)
    blobs.append(encode(d / f"{i}.wav", d / f"{i}.webm", "webm").read_bytes())


def post(rec, drawing):
    bd = uuid.uuid4().hex
    parts = []
    if rec:
        parts.append((f'--{bd}\r\nContent-Disposition: form-data; name="recording"; filename="r.webm"\r\nContent-Type: audio/webm\r\n\r\n').encode() + rec + b"\r\n")
    if drawing:
        parts.append((f'--{bd}\r\nContent-Disposition: form-data; name="drawing"; filename="d.pdf"\r\nContent-Type: application/pdf\r\n\r\n').encode() + drawing + b"\r\n")
    body = b"".join(parts) + f"--{bd}--\r\n".encode()
    t = time.perf_counter()
    r = urllib.request.urlopen(urllib.request.Request(base + "/api/analyze", body, {"Content-Type": f"multipart/form-data; boundary={bd}"}), timeout=170)
    j = json.loads(r.read())
    return time.perf_counter() - t, j


res = {"both": [], "voice_only": [], "drawing_only": [], "server_voice_s": [], "server_wave_s": []}
post(blobs[0], pdf)
for b in blobs:
    t, j = post(b, pdf)
    res["both"].append(t); res["server_voice_s"].append(j["timings_s"]["voice"]); res["server_wave_s"].append(j["timings_s"]["wave"])
    assert j["fused"] is not None
for b in blobs[:4]:
    res["voice_only"].append(post(b, None)[0])
for _ in range(4):
    res["drawing_only"].append(post(None, pdf)[0])
summ = {k: {"n": len(v), "median_s": round(statistics.median(v), 2), "max_s": round(max(v), 2), "min_s": round(min(v), 2)} for k, v in res.items()}
summ["machine"] = label
summ["target_s"] = 30
Path(out).write_text(json.dumps(summ, indent=2))
print(json.dumps({k: (v["median_s"], v["max_s"]) for k, v in summ.items() if isinstance(v, dict)}))
