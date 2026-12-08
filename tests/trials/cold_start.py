"""Cold-start measurements: seconds from process/container start (or first request after idle) until /api/health reports ok.

    python tests/trials/cold_start.py local     # uvicorn on 127.0.0.1:7870, 3 trials
    python tests/trials/cold_start.py container # docker run stillwell:v3, 3 trials
    python tests/trials/cold_start.py vercel <url> <idle_seconds>  # first request after idling, 3 trials
"""
import json, subprocess, sys, time, urllib.request, os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
mode = sys.argv[1]
res = []


def health(url):
    try:
        return json.loads(urllib.request.urlopen(url + "/api/health", timeout=2).read())
    except Exception:
        return None


for i in range(3):
    if mode == "local":
        t = time.perf_counter()
        p = subprocess.Popen([str(ROOT / ".venv/Scripts/python.exe"), "-m", "uvicorn", "backend.main:app", "--port", "7870", "--log-level", "warning"], cwd=ROOT,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env={**os.environ, "TF_CPP_MIN_LOG_LEVEL": "3"})
        first = None
        while True:
            h = health("http://127.0.0.1:7870")
            if h and first is None:
                first = time.perf_counter() - t
            if h and h["status"] == "ok":
                break
            time.sleep(0.1)
        res.append({"trial": i + 1, "server_accepting_requests_s": round(first, 2), "models_ready_s": round(time.perf_counter() - t, 2)})
        p.terminate(); p.wait(); time.sleep(2)
    elif mode == "container":
        name = f"stillwell-cold-{i}"
        subprocess.run(["docker", "rm", "-f", name], capture_output=True)
        t = time.perf_counter()
        subprocess.run(["docker", "run", "-d", "--name", name, "-p", "7871:7860", "--read-only", "--tmpfs", "/tmp:rw,noexec,nosuid,size=256m", "--cap-drop", "ALL",
                        "--security-opt", "no-new-privileges", "--memory", "3g", "stillwell:v3"], capture_output=True)
        first = None
        while True:
            h = health("http://127.0.0.1:7871")
            if h and first is None:
                first = time.perf_counter() - t
            if h and h["status"] == "ok":
                break
            time.sleep(0.1)
        res.append({"trial": i + 1, "server_accepting_requests_s": round(first, 2), "models_ready_s": round(time.perf_counter() - t, 2)})
        subprocess.run(["docker", "rm", "-f", name], capture_output=True)
    else:
        url, idle = sys.argv[2], int(sys.argv[3])
        time.sleep(idle)
        t = time.perf_counter()
        first = None
        while True:
            r = subprocess.run(["vercel", "curl", "/api/health", "--deployment", url, "--", "-s", "-m", "20"], capture_output=True, text=True, shell=True)
            line = next((l for l in r.stdout.splitlines() if l.startswith("{")), None)
            if line and first is None:
                first = time.perf_counter() - t
            if line and json.loads(line)["status"] == "ok":
                break
            time.sleep(0.3)
        res.append({"trial": i + 1, "idle_before_s": idle, "first_response_s": round(first, 2), "models_ready_s": round(time.perf_counter() - t, 2),
                    "note": "includes ~1-2 s of `vercel curl` CLI overhead per call"})
    print(res[-1], flush=True)
out = ROOT / "SCIENCE-FAIR" / "trial-data" / f"cold_{mode}.json"
out.write_text(json.dumps(res, indent=2))
