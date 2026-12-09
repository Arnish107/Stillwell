# Deployment history and final status

## Final status (checked 6 December 2026)

| Item | Value |
|---|---|
| Final preview URL | `https://stillwell-l6m54fvho-webworkscollective887-6611s-projects.vercel.app` |
| Environment | **Preview** (not production). `vercel inspect`: target `preview`, status Ready |
| Model | `stillwell-fusion` 3.0.0 (notebook 8). Voice weight 0.0, drawing weight 1.0, loaded from `models/fusion_config.json` |
| Authentication | **Vercel Authentication is on.** Unauthenticated `GET /`, `GET /api/health` and `POST /api/analyze` all returned HTTP 302 to Vercel's login. Tests were made through `vercel curl`, which signs in as the project owner |
| Local image | `stillwell:v3` (built with the same Dockerfile; Trivy: 74 Critical/High findings, 36 distinct CVEs, **0 fixable**, none in ffmpeg or Python packages) |
| Cost | Nothing was bought. Free Vercel Hobby plan; no external storage or database |

To open the preview, sign in to the owning Vercel account; the app cannot be opened anonymously.

## History, in order

1. **Local development.** FastAPI + React app built and tested on the development PC (Windows 11).
2. **Docker.** A Debian 13 / Python 3.12 image was built (`stillwell:v1`). TensorFlow was pinned to 2.20.0 because 2.22 has no Linux wheel. The image runs read-only, with all Linux capabilities dropped, `no-new-privileges`, a memory limit and a process limit, serving on port 7860. A first rebuild reused a cached `apt-get upgrade` layer and carried 494 vulnerability findings (420 fixable); a `--no-cache --pull` rebuild removed every fixable one.
3. **Hugging Face Docker Space (failed).** The first hosting attempt returned **HTTP 402 Payment Required**. No subscription was purchased, so this route was abandoned.
4. **Alternative hosting investigated.** Free options were compared; Vercel's container runtime (Beta) was chosen because it runs the existing Docker image, supports protected previews, and is available on the free plan.
5. **Vercel.** The project is named `stillwell`. Getting a container to run needed: a copy of the Dockerfile named `Dockerfile.vercel` (kept identical to `Dockerfile`), the project framework set to `container`, and `PORT=7860`. Early attempts 5 days ago ended in `Error` (one even tagged Production; it never served anything). The first working preview followed. **Production was never promoted.**
6. **Upload limit.** Vercel rejects request bodies over 4.5 MB, so uploads on this host are limited to 4 MB, and the browser shrinks oversized phone photos before sending.
7. **Model updates, each with its own image and preview.** `v1` (earlier model), `v2` (notebook 7, C = 0.01), `v2.1` (C = 0.03, weights set by hand 0.4/0.6), **`v3` (notebook 8: C = 0.03, validation-selected weight)**. Every earlier image and preview was kept. The previous model files are in `backups/` (v1, v2-C0.01, v2.1-C0.03-weights0.4).
8. **Deployment protection.** Vercel Authentication is enabled on previews. This was re-verified for the final URL (HTTP 302 for every unauthenticated request).

## Configuration that matters

| Setting | Value |
|---|---|
| Runtime | container (Beta), Debian 13, Python 3.12, TensorFlow 2.20.0, FFmpeg, Praat-Parselmouth, PyMuPDF |
| Port | 7860 (`PORT` env) |
| Model loading | Once, in a background thread at start-up from `models/` (7 files). `/api/health` reports `loading` until both models are ready, and the app returns a plain "not ready" message instead of an invented answer. Nothing is trained or downloaded at run time |
| Upload limits | Recording 12 MB; drawing 15 MB on a normal host, **4 MB on Vercel** (platform cap 4.5 MB per request) |
| Concurrency | At most 2 analyses at once (others wait up to 20 s); 20 requests per minute per client |
| Temporary files | Per-request folder in `/tmp/stillwell`, deleted at the end of each request; the container root file system is read-only |
| Secrets | None needed. `.env*`, `.vercel`, `data`, `backups`, `reference`, `reports`, `tests`, `training` and `docs` are excluded from the build context by `.dockerignore` / `.vercelignore` |
| Response headers | Security headers including a Content-Security-Policy are added by the server (`backend/security.py`) |

## Verification of the final build

- `stillwell:v3` loaded the seven model files and reported version 3.0.0 and voice weight 0.0 (`/api/model-info`).
- The same 5 real MP3/PNG pairs were scored by the notebook's own `predict_person` and by the running app: classes and unusual-feature lists equal, scores within 1e-4 (see `APP-TRIALS.csv`, group "Notebook parity").
- Through the protected preview: model info, a recording-plus-drawing request with all three outputs, voice-only and drawing-only requests, invalid inputs, a 5 MB upload (HTTP 413 from the platform), concurrency, and 10 timed requests. Results: `APP-TRIALS.csv`, `PROCESSING-TIMES.md`.
- Cold starts: `PROCESSING-TIMES.md`.

## What was not done

- No production deployment, no custom domain, no purchase, no change to other Vercel projects, no deletion of earlier images or deployments.
- The browser trials were run against the same image on `localhost`, not through the protected preview (a browser would need the owner's Vercel login). The preview was exercised through its HTTP API.
