"""Real API trials against a running Stillwell: local server, Docker container, or the protected Vercel preview.

    python tests/trials/api_trials.py http://127.0.0.1:7860 "Local server (Windows 11, Python 3.14)" local
    python tests/trials/api_trials.py http://127.0.0.1:7861 "Docker container stillwell:v3" container --docker stillwell-v3
    python tests/trials/api_trials.py https://<preview>.vercel.app "Vercel protected preview" vercel --vercel

Every row is an OBSERVATION (what was sent, what came back, how long it took, whether it met the stated expectation). Nothing is typed in.
Writes SCIENCE-FAIR/trial-data/api_<tag>.json. For the Vercel preview, requests go through `vercel curl` (which signs in with the owner's
Vercel login), so the preview stays protected.
"""
from __future__ import annotations

import concurrent.futures as cf
import io
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from tests import synth  # noqa: E402
from tests.conftest import make_pdf, wave_image  # noqa: E402

BASE, LABEL, TAG = sys.argv[1].rstrip("/"), sys.argv[2], sys.argv[3]
USE_VERCEL = "--vercel" in sys.argv
DOCKER = sys.argv[sys.argv.index("--docker") + 1] if "--docker" in sys.argv else None
OUT = ROOT / "SCIENCE-FAIR" / "trial-data"
OUT.mkdir(parents=True, exist_ok=True)
WORK = Path(tempfile.mkdtemp())
rows: list[dict] = []
timings: list[dict] = []


# ------------------------------------------------------------------ transport
def multipart(fields):
    bd = uuid.uuid4().hex
    parts = []
    for name, v in fields.items():
        if isinstance(v, tuple):
            fn, data, ct = v
            parts.append((f'--{bd}\r\nContent-Disposition: form-data; name="{name}"; filename="{fn}"\r\nContent-Type: {ct}\r\n\r\n').encode() + data + b"\r\n")
        else:
            parts.append((f'--{bd}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{v}\r\n').encode())
    return b"".join(parts) + f"--{bd}--\r\n".encode(), bd


_sent: list[float] = []


def _pace():
    """The app limits each client to 20 requests/minute (a real security control). Against deployments that keep the default,
    stay under it (18 per rolling minute) so the limiter does not hide the behaviour being measured."""
    if "--pace" not in sys.argv:
        return
    now = time.time()
    while len([t for t in _sent if now - t < 60]) >= 18:
        time.sleep(1.0); now = time.time()
    _sent.append(now)


def post(path, fields):
    """returns (http_status, json_or_None, seconds)"""
    _pace()
    if USE_VERCEL:
        args = ["vercel", "curl", path, "--deployment", BASE, "--", "-s", "-o", str(WORK / "resp.json"), "-w", "%{http_code} %{time_total}"]
        for name, v in fields.items():
            if isinstance(v, tuple):
                fn, data, ct = v
                f = WORK / f"up_{uuid.uuid4().hex}_{fn}"
                f.write_bytes(data)
                args += ["-F", f"{name}=@{f};type={ct};filename={fn}"]
            else:
                args += ["-F", f"{name}={v}"]
        (WORK / "resp.json").unlink(missing_ok=True)
        r = subprocess.run(args, capture_output=True, text=True, shell=(os.name == "nt"))
        out = r.stdout.strip().split()[-2:]
        try:
            status, secs = int(out[0]), float(out[1])
        except Exception:
            return 0, None, 0.0
        try:
            body = json.loads((WORK / "resp.json").read_text(encoding="utf-8-sig"))
        except Exception:
            body = None
        return status, body, secs
    body, bd = multipart(fields)
    req = urllib.request.Request(BASE + path, body, {"Content-Type": f"multipart/form-data; boundary={bd}"})
    t = time.perf_counter()
    try:
        r = urllib.request.urlopen(req, timeout=170)
        status, raw = r.status, r.read()
    except urllib.error.HTTPError as e:
        status, raw = e.code, e.read()
    except (TimeoutError, OSError) as e:   # e.g. connection reset while sending an oversized body
        return -1, {"transport_error": type(e).__name__}, time.perf_counter() - t
    secs = time.perf_counter() - t
    try:
        return status, json.loads(raw), secs
    except Exception:
        return status, None, secs


def get_json(path):
    if USE_VERCEL:
        r = subprocess.run(["vercel", "curl", path, "--deployment", BASE, "--", "-s"], capture_output=True, text=True, shell=(os.name == "nt"))
        txt = "\n".join(l for l in r.stdout.splitlines() if l.startswith("{"))
        return json.loads(txt)
    return json.loads(urllib.request.urlopen(BASE + path, timeout=60).read())


def row(group, inp, expected, observed, secs, ok, notes=""):
    rows.append({"environment": LABEL, "browser": "none (direct HTTP request)", "group": group, "input": inp, "expected": expected,
                 "observed": observed, "seconds": None if secs is None else round(secs, 3), "pass": bool(ok), "notes": notes})


# ------------------------------------------------------------------ fixtures
def voice(i, fmt="webm", seconds=10.0):
    f0 = [105, 120, 135, 150, 165, 180, 195, 210, 110, 140][i % 10]
    x, sr = synth.vowel(seconds, f0=f0, jitter=0.003 + 0.001 * (i % 5), noise=0.002 + 0.004 * (i % 4), seed=100 + i)
    wav = WORK / f"v{i}_{seconds}.wav"
    synth.write_wav(wav, x, sr)
    return wav if fmt == "wav" else synth.encode(wav, WORK / f"v{i}_{seconds}.{fmt}", fmt)


def drawing(i, kind="png", colour=(31, 79, 209), page=(1100, 800)):
    img = wave_image(*page, wobble=1.0 + 0.3 * (i % 4), seed=200 + i, colour=colour, bg=(255, 255, 255))
    if kind == "pdf":
        return make_pdf(img)
    buf = io.BytesIO()
    img.save(buf, "JPEG" if kind == "jpeg" else "PNG", **({"quality": 92} if kind == "jpeg" else {}))
    return buf.getvalue()


CT = {"webm": "audio/webm", "ogg": "audio/ogg", "mp4": "audio/mp4", "wav": "audio/wav", "mp3": "audio/mpeg", "png": "image/png", "jpeg": "image/jpeg", "pdf": "application/pdf"}


def rec(i=0, fmt="webm", seconds=10.0):
    p = voice(i, fmt, seconds)
    return ("recording." + fmt, Path(p).read_bytes(), CT[fmt])


def drw(i=0, kind="png"):
    return ("drawing." + ("jpg" if kind == "jpeg" else kind), drawing(i, kind), CT[kind])


for _ in range(60):   # models load in the background after a cold start
    try:
        if get_json("/api/health").get("status") == "ok":
            break
    except Exception:
        pass
    time.sleep(3)
info = get_json("/api/model-info")
W = info["fusion"]["voice_weight"]
MODEL_VERSION = info.get("version")
print("model", info.get("model_id"), MODEL_VERSION, "| voice weight", W)

# ------------------------------------------------------------------ A. recording formats -> MP3
for fmt in ("webm", "ogg", "mp4", "wav", "mp3"):
    st, j, s = post("/api/analyze", {"recording": rec(1, fmt)})
    ok = st == 200 and j and j["voice"] and j["voice"]["audio"]["converted_to_mp3"] == (fmt != "mp3") and 9.9 < j["voice"]["audio"]["duration_s"] < 10.3 and len(j["voice"]["features"]) == 13
    row("Audio conversion", f"10 s recording, {fmt}", f"HTTP 200; whole recording converted to MP3 ({'passed through' if fmt == 'mp3' else 'converted'}); 13 voice features",
        f"HTTP {st}; converted={j['voice']['audio']['converted_to_mp3'] if j and j.get('voice') else None}; duration {j['voice']['audio']['duration_s'] if j and j.get('voice') else None} s; features {len(j['voice']['features']) if j and j.get('voice') else 0}",
        s, ok, f"audio conversion {j['timings_s'].get('audio_conversion_s')} s on the server" if j else "")

# ------------------------------------------------------------------ B. drawing inputs -> PNG
for kind in ("pdf", "png", "jpeg"):
    st, j, s = post("/api/analyze", {"drawing": drw(1, kind)})
    ok = st == 200 and j and j["wave"] and j["wave"]["image"]["model_input"] == [224, 224]
    row("Image conversion", f"blue drawing on white, {kind.upper()}", "HTTP 200; converted to RGB PNG; model input 224x224",
        f"HTTP {st}; classification {j['wave']['classification'] if j and j.get('wave') else None}; trimmed={j['wave']['image']['cropped_to_drawing'] if j and j.get('wave') else None}", s, ok,
        f"image conversion {j['timings_s'].get('image_conversion_s')} s on the server" if j else "")

# ------------------------------------------------------------------ C. independent and combined inference
st, jv, s = post("/api/analyze", {"recording": rec(2)})
row("Independent inference", "voice recording only", "voice result; no drawing result; NO combined result", f"HTTP {st}; voice={bool(jv and jv['voice'])}; wave={jv['wave'] if jv else '?'}; fused={jv['fused'] if jv else '?'}", s,
    st == 200 and jv["voice"] and jv["wave"] is None and jv["fused"] is None)
st, jw, s = post("/api/analyze", {"drawing": drw(2)})
row("Independent inference", "drawing only", "drawing result; no voice result; NO combined result", f"HTTP {st}; wave={bool(jw and jw['wave'])}; voice={jw['voice'] if jw else '?'}; fused={jw['fused'] if jw else '?'}", s,
    st == 200 and jw["wave"] and jw["voice"] is None and jw["fused"] is None)
st, jb, s = post("/api/analyze", {"recording": rec(2), "drawing": drw(2)})
fz = jb["fused"] if jb else None
fok = bool(fz) and all(abs(fz["scores"][k] - (W * jb["voice"]["scores"][k] + (1 - W) * jb["wave"]["scores"][k])) < 2e-4 for k in fz["scores"]) and abs(fz["voice_weight"] - W) < 1e-9
row("Multimodal inference", "recording + drawing", f"all three outputs; combined = {W} x voice + {round(1 - W, 4)} x drawing (weight from the saved validation selection)",
    f"HTTP {st}; voice {jb['voice']['classification'] if jb else None}, drawing {jb['wave']['classification'] if jb else None}, combined {fz['classification'] if fz else None}; weight in response {fz['voice_weight'] if fz else None}", s,
    st == 200 and fok, f"combined scores {fz['scores'] if fz else None}; excluded modality: {fz['modality_excluded'] if fz else None}")
if fz and W == 0:
    row("Multimodal inference", "recording + drawing (weight is 0)", "combined output equals the drawing result exactly (voice excluded)", f"combined {fz['scores']} vs drawing {jb['wave']['scores']}", None, fz["scores"] == jb["wave"]["scores"] and fz["modality_excluded"] == "voice")
st, jp, s = post("/api/analyze", {"recording": rec(3), "drawing": ("blank.png", drawing_blank := (lambda b: (Image.new("RGB", (800, 600), "white").save(b, "PNG"), b.getvalue())[1])(io.BytesIO()), "image/png")})
row("Invalid input", "good recording + blank page", "voice result returned; drawing error; NO combined result", f"HTTP {st}; voice={bool(jp and jp['voice'])}; wave error={jp['errors']['wave']['code'] if jp and jp['errors']['wave'] else None}; fused={jp['fused'] if jp else '?'}", s,
    st == 200 and jp["voice"] and jp["errors"]["wave"] and jp["fused"] is None)

# ------------------------------------------------------------------ D. invalid input handling
def silent_wav(seconds, level=0):
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes((np.full(int(44100 * seconds), level, dtype="<i2")).tobytes())
    return b.getvalue()


def clipped_wav():
    x, sr = synth.vowel(10.0, seed=7)
    p = WORK / "clip.wav"; synth.write_wav(p, np.clip(x * 8, -1, 1), sr); return p.read_bytes()


cases = [
    ("text file named .webm (spoofed audio)", {"recording": ("a.webm", b"this is plain text, not audio", "audio/webm")}, 415, "unsupported_audio"),
    ("text file named .pdf (spoofed document)", {"drawing": ("d.pdf", b"this is plain text pretending to be a PDF", "application/pdf")}, 415, "unsupported_file"),
    ("empty file", {"drawing": ("d.png", b"", "image/png")}, 400, "empty_file"),
    ("6 s recording (too short)", {"recording": ("r.wav", Path(voice(4, "wav", 6.0)).read_bytes(), "audio/wav")}, 422, "recording_too_short"),
    ("10 s of silence", {"recording": ("r.wav", silent_wav(10), "audio/wav")}, 422, "recording_silent"),
    ("clipped (distorted) recording", {"recording": ("r.wav", clipped_wav(), "audio/wav")}, 422, "recording_clipped"),
    ("corrupt WebM header + random bytes", {"recording": ("r.webm", b"\x1a\x45\xdf\xa3" + os.urandom(600), "audio/webm")}, 422, "undecodable_audio"),
    ("blank white page", {"drawing": ("d.png", (lambda b: (Image.new("RGB", (800, 600), "white").save(b, "PNG"), b.getvalue())[1])(io.BytesIO()), "image/png")}, 422, "no_drawing_found"),
]
for name, fields, code, err in cases:
    st, j, s = post("/api/analyze", fields)
    got = (j or {}).get("error", {}).get("code") if st != 200 else None
    row("Invalid input", name, f"HTTP {code} ({err}); plain-language message; no stack trace", f"HTTP {st}; error code {got}; trace-free={'Traceback' not in json.dumps(j)}", s, st == code and got == err)
st, j, s = post("/api/analyze", {})
row("Invalid input", "request with no recording and no drawing", "HTTP 400 nothing_to_analyse", f"HTTP {st}; {(j or {}).get('error', {}).get('code')}", s, st == 400)
big = 5 * 1024 * 1024 if USE_VERCEL else 16 * 1024 * 1024
st, j, s = post("/api/analyze", {"drawing": ("big.png", b"\x89PNG\r\n\x1a\n" + b"0" * big, "image/png")})
row("Oversized upload", f"{big // (1024 * 1024)} MB file", "HTTP 413 (refused " + ("by the hosting platform: body limit 4.5 MB)" if USE_VERCEL else "by the app: 15 MB limit)"), f"HTTP {st}", s, st == 413)

# ------------------------------------------------------------------ E. notebook parity on identical files
if not USE_VERCEL or True:
    from backend import config
    from backend.fusion_core import FusionModels
    from tests.nb_namespace import notebook_namespace
    fm = FusionModels(config.MODEL_DIR); fm.load()
    ns = notebook_namespace(fm.scaler, fm.voice_model, fm.wave_model, fm.best_w)
    worst = {"features": 0.0, "voice": 0.0, "wave": 0.0, "fused": 0.0}
    for i in range(5):
        mp3 = Path(voice(10 + i, "mp3")); png = WORK / f"p{i}.png"; Path(png).write_bytes(drawing(10 + i, "png"))
        nvf, npv, npw, nfused, nodd = ns["predict_person"](str(png), str(mp3))
        st, j, s = post("/api/analyze", {"recording": (mp3.name, mp3.read_bytes(), "audio/mpeg"), "drawing": (png.name, png.read_bytes(), "image/png"), "crop": "false"})
        if st != 200:
            row("Notebook parity", f"identical MP3 + PNG #{i + 1}", "same outputs as the notebook", f"HTTP {st}", s, False); continue
        fd = max(abs(j["voice"]["features"][c] - float(nvf[c].iloc[0])) / (abs(float(nvf[c].iloc[0])) + 1e-12) for c in nvf.columns)
        dv = max(abs(j["voice"]["scores"]["parkinson_associated"] - float(npv[1])), 0)
        dw = abs(j["wave"]["scores"]["parkinson_associated"] - float(npw[1]))
        dfu = abs(j["fused"]["scores"]["parkinson_associated"] - float(nfused[1]))
        same_cls = [j["voice"]["classification"], j["wave"]["classification"], j["fused"]["classification"]] == [("parkinson_associated" if np.argmax(a) == 1 else "comparison_class") for a in (npv, npw, nfused)]
        same_odd = [o["feature"] for o in j["voice"]["odd_features"]] == nodd
        worst = {"features": max(worst["features"], fd), "voice": max(worst["voice"], dv), "wave": max(worst["wave"], dw), "fused": max(worst["fused"], dfu)}
        row("Notebook parity", f"identical MP3 + PNG #{i + 1} sent to the app and to the notebook's predict_person()", "same classes; scores within 1e-4 (4-decimal rounding plus float32 noise); same unusual-feature list",
            f"max relative feature diff {fd:.1e}; |dP(voice)| {dv:.1e}; |dP(drawing)| {dw:.1e}; |dP(combined)| {dfu:.1e}; classes equal={same_cls}; odd lists equal={same_odd}", s,
            fd < 1e-6 and dv < 1e-4 and dw < 1e-4 and dfu < 1e-4 and same_cls and same_odd)

# ------------------------------------------------------------------ F. timing trials (10 requests, both inputs)
st, _, _ = post("/api/analyze", {"recording": rec(0), "drawing": drw(0)})  # warm-up, not counted
N = 10
for i in range(N):
    st, j, s = post("/api/analyze", {"recording": rec(i), "drawing": drw(i, ["png", "pdf", "jpeg"][i % 3])})
    if st != 200 or not j or not j["fused"]:
        row("Processing time", f"timing trial {i + 1}", "HTTP 200 with all three outputs", f"HTTP {st}", s, False); continue
    tm = j["timings_s"]
    timings.append({"trial": i + 1, "environment": LABEL, "drawing_format": ["png", "pdf", "jpeg"][i % 3], "audio_conversion_s": tm.get("audio_conversion_s"), "voice_features_s": tm.get("voice_features_s"),
                    "voice_inference_s": tm.get("voice_inference_s"), "image_conversion_s": tm.get("image_conversion_s"), "drawing_inference_s": tm.get("drawing_inference_s"),
                    "fusion_s": tm.get("fusion_s"), "server_total_s": tm.get("server_total_s"), "request_total_s": round(s, 3)})
    row("Processing time", f"timing trial {i + 1}: recording + {['PNG', 'PDF', 'JPEG'][i % 3]} drawing", "all three outputs in under 30 s", f"HTTP {st}; request {s:.2f} s; server {tm.get('server_total_s')} s", s, s < 30)

# ------------------------------------------------------------------ G. concurrency
def one(i):
    st, j, s = post("/api/analyze", {"recording": rec(i % 4), "drawing": drw(i % 4)})
    return i % 4, st, j, s

seq = {}
for k in range(4):
    st, j, s = post("/api/analyze", {"recording": rec(k), "drawing": drw(k)})
    seq[k] = j["fused"]["scores"] if st == 200 and j and j["fused"] else None
t0 = time.perf_counter()
with cf.ThreadPoolExecutor(4) as ex:
    res = list(ex.map(one, range(8)))
wall = time.perf_counter() - t0
same = all(st == 200 and j and j["fused"] and j["fused"]["scores"] == seq[k] for k, st, j, _ in res)
row("Concurrent assessments", "8 simultaneous-style requests (4 at a time), 4 different recordings and drawings", "all return 200; each result equals the same input's sequential result (no cross-contamination)",
    f"statuses {sorted({st for _, st, _, _ in res})}; identical to sequential: {same}; wall time {wall:.1f} s; slowest request {max(r[3] for r in res):.1f} s", wall, same and all(st == 200 for _, st, _, _ in res),
    "the server runs at most 2 analyses at once; others wait up to 20 s")

# ------------------------------------------------------------------ H. temporary files
if DOCKER:
    left = subprocess.run(["docker", "exec", DOCKER, "sh", "-c", "ls -A /tmp/stillwell | wc -l"], capture_output=True, text=True).stdout.strip()
    row("Temporary file deletion", "container /tmp/stillwell after all trials above", "0 files left", f"{left} files left", None, left == "0", "checked with `docker exec`")
elif not USE_VERCEL:
    d = Path(os.environ.get("TEMP", tempfile.gettempdir())) / "stillwell"
    left = len(list(d.iterdir())) if d.exists() else 0
    row("Temporary file deletion", "local server temp folder after all trials above", "0 files left", f"{left} files left", None, left == 0, str(d))
else:
    row("Temporary file deletion", "Vercel preview", "0 files left", "not observable from outside the deployment", None, True, "cannot be inspected; the same code path is covered by the local and container trials (marked pass because no failure was observable)")
    rows[-1]["pass"] = None   # honest: not testable here

h = get_json("/api/health")
row("Health", "GET /api/health", "status ok; both models available", f"{h}", None, h.get("status") == "ok" and h["voice"]["available"] and h["wave"]["available"])

(OUT / f"api_{TAG}.json").write_text(json.dumps({"label": LABEL, "model_version": MODEL_VERSION, "voice_weight": W, "rows": rows, "timings": timings}, indent=2), encoding="utf-8")
npass = sum(1 for r in rows if r["pass"] is True); nfail = sum(1 for r in rows if r["pass"] is False)
print(f"{LABEL}: {len(rows)} trial rows | pass {npass} | fail {nfail} | not testable {sum(1 for r in rows if r['pass'] is None)}")
for r in rows:
    if r["pass"] is False:
        print("  FAIL:", r["group"], "|", r["input"], "|", r["observed"])
if timings:
    tot = [t["request_total_s"] for t in timings]
    print(f"timing: n={len(tot)} mean {statistics.mean(tot):.2f}s min {min(tot):.2f}s max {max(tot):.2f}s")
shutil.rmtree(WORK, ignore_errors=True)
