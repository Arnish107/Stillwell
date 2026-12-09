# Stillwell

**An experimental multimodal machine learning research platform for Parkinson's disease classification. It combines a sustained-vowel voice recording and a hand-drawn wave through weighted late fusion, and is built to be accessible, private and explicit about its limits.**

> **Live site:** https://stillwell-ten.vercel.app  ·  **Demo video:** [`demo/stillwell-demo.mp4`](demo/stillwell-demo.mp4)

![Stillwell logo](logo/stillwell-logo.png)

## Medical disclaimer

Stillwell is an **experimental research prototype. It is not a medical device and does not diagnose Parkinson's disease.** Its output can be wrong, and it neither confirms nor rules out the disease. It has not been tested in a clinical study or approved by any regulator. If you have symptoms that concern you, speak with a healthcare professional.

## What it does

1. **Voice.** The browser records 10 seconds of a sustained vowel. The server converts it, finds the steadiest 0.2-second voiced stretch, measures 13 jitter/shimmer/noise features with Praat, and classifies them (logistic regression).
2. **Drawing.** The user uploads a photo of a wave drawn in blue pencil or crayon on white paper. A MobileNetV2 classifier reads it.
3. **Result.** A weighted late-fusion step combines the two probabilities: `fused = w·P_voice + (1−w)·P_drawing`, with `w` read from [`models/fusion_config.json`](models/fusion_config.json). The result page shows **one** experimental result: the fused model score as a percentage (the server's value × 100, two decimals; experimental model output, not a clinically validated probability), the classification, and a one-sentence statement of what it was based on. Because the validated weight is currently `w = 0.0`, the result is driven by the drawing and the page says so. Voice-only submissions give no result.

Detailed methodology, fusion weights, validation results and limitations are on the site's *Research* page and in [`MODEL-CARD.md`](MODEL-CARD.md) and [`MODEL-EVALUATION.md`](MODEL-EVALUATION.md).

## Research objectives

- Can two cheap, non-invasive inputs (a phone recording and a pencil drawing) carry any signal associated with Parkinson's disease?
- Can such a pipeline be explained and delivered honestly: accessible, private (nothing is stored), and clear about its limits?

Headline findings, stated plainly: the drawing model scores 94.8% on its own test split (with a known near-duplicate caveat); the voice model is only modestly better than a trivial guess on a small, imbalanced dataset; and an outside test on 81 telephone recordings gave an AUC of 0.43, i.e. it did **not** generalise. Fusion was not shown to improve accuracy. See the evaluation documents for the numbers and caveats.

## Architecture

```mermaid
flowchart LR
    U[Browser: React + TypeScript UI] -->|voice recording + drawing photo| API[FastAPI backend]
    API --> VP[Voice pipeline<br/>FFmpeg → steadiest 0.2 s window → Praat 13 features → scaler]
    API --> DP[Drawing pipeline<br/>decode → crop → 224×224 → MobileNetV2 scaling]
    VP --> VC[Voice classifier<br/>logistic regression]
    DP --> DC[Drawing classifier<br/>MobileNetV2]
    VC --> F[Weighted late fusion<br/>weights from fusion_config.json]
    DC --> F
    F -->|one experimental result| U
```

Uploads are processed in a per-request temporary folder and deleted when the request ends; nothing is kept.

## Tech stack

React 19, TypeScript, Vite, Tailwind CSS 4, GSAP + Motion (animation) · FastAPI, Uvicorn · TensorFlow/Keras (MobileNetV2), scikit-learn, Praat-Parselmouth, NumPy/SciPy, Pillow, PyMuPDF · FFmpeg · Docker · Vercel · Playwright (browser tests), pytest. Fonts: Apfel Grotezk and Geist Mono (SIL OFL, self-hosted).

## Repository structure

```
backend/        FastAPI app (fusion_core.py is the port of the research notebook; security.py = headers, CSP, rate limit)
frontend/       React app (built to frontend/dist and served by FastAPI)
models/         trained artifacts the app loads (voice_logreg, scaler, wave_model.keras via Git LFS, fusion/preprocessing config)
training/       offline training and evaluation scripts (the app never trains)
reference/      the supplied research notebooks (7 and 8; notebook 8 is authoritative)
original/       the three original Colab scripts, credentials redacted
experiments/    voice re-training and outside-recording experiments (protocol, results, notebook; third-party data NOT included)
tests/          pytest suite, synthetic signal helpers, browser/API/parity trial scripts
reports/        trial data, performance timings, prediction-parity and container-scan outputs
docs/           API reference, project status, deployment notes, problems and solutions, figures, screenshots, AI usage
video/          scripts that record, narrate and edit the demo video
demo/           finished 32-second demo video, narration audio, subtitles
Dockerfile, Dockerfile.vercel, .vercelignore   deployment
```

## Run locally

Requirements: Python 3.12+, Node 20+, FFmpeg (with libmp3lame) on PATH.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
cd frontend; npm ci; npm run build; cd ..
.\.venv\Scripts\python -m uvicorn backend.main:app --port 7860     # http://127.0.0.1:7860
```
Front-end development with hot reload: `cd frontend; npm run dev`. No secrets are needed; see [`.env.example`](.env.example) for optional settings.

## Docker

```powershell
docker build -t stillwell:v6 .
docker run --read-only --tmpfs /tmp:rw,size=256m,uid=1000 --cap-drop ALL --security-opt no-new-privileges --memory 2g -p 7860:7860 stillwell:v6
```

## Model setup and datasets

The trained models are in `models/` (`wave_model.keras` is stored with **Git LFS**: run `git lfs install` before cloning, or `git lfs pull`). To re-train, install `requirements-train.txt` and run `training/train_fusion.py` with **your own** Kaggle credentials set in your shell (never in a file). Data sources:

| Data | Source | Licence |
|---|---|---|
| Voice features | Oxford Parkinson's Disease Detection Dataset (UCI), `data/parkinsons.data` | CC BY 4.0 |
| Wave drawings | Kaggle `cornelioac/parkinson-yolo-dataset` (not included; downloaded by the training script) | CC BY 4.0 |

Outside voice recordings used for one experiment are third-party data and are deliberately **not** in this repository. Details and all attributions: [`CREDITS.md`](CREDITS.md).

## Testing

```powershell
.\.venv\Scripts\python -m pytest tests -q            # 42 backend tests incl. notebook parity
cd frontend; npm run typecheck; npm run lint; npm run build
node tests/trials/redesign_check.mjs                  # browser suite (Chrome + WebKit via Playwright), see the script header
.\.venv\Scripts\python tests/trials/api_trials.py      # 41 API trials
```
Reports: [`TEST-REPORT.md`](TEST-REPORT.md) (functional, browser, accessibility, timing), [`SECURITY-REVIEW.md`](SECURITY-REVIEW.md), [`reports/performance/PROCESSING-TIMES.md`](reports/performance/PROCESSING-TIMES.md). Prediction parity before and after the redesign is checked with `tests/trials/redesign_parity.py`.

## Deployment

Production runs on Vercel (container runtime) from `Dockerfile.vercel`; `vercel deploy` makes a protected preview and `vercel promote` makes it public. Steps and findings: [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

## Model performance and limitations

See [`MODEL-EVALUATION.md`](MODEL-EVALUATION.md). In short: small, imbalanced voice data (32 people); drawing data from different people than the voice data, so the fused result was only evaluated on **simulated** pairings; no person-level test for drawings; the outside voice test did not generalise; no clinical validation. Nothing here supports a medical claim.

## Demo video

[`video/README.md`](video/README.md) explains how the 32-second demo was made. It is a real recording of the live application analysing a supplied recording and drawing; the narration is synthetic. The supplied input files are not stored in this repository.

## AI assistance and attribution

Large parts of the application, tests, documentation and video tooling were written with **Claude (Anthropic) via Claude Code**, directed and reviewed by the project owner. Narration uses Microsoft Edge's neural text-to-speech voice through the `edge-tts` package. Details and what was verified by running code: [`docs/AI-USAGE.md`](docs/AI-USAGE.md). Problems met and how they were solved: [`docs/PROBLEMS-AND-SOLUTIONS.md`](docs/PROBLEMS-AND-SOLUTIONS.md).

## Licence

No open-source licence has been chosen for the project's own code, so by default all rights are reserved by the author; you may read and run it for review. Third-party data, fonts and software keep their own licences and attributions, listed in [`CREDITS.md`](CREDITS.md).

## More documents

[`docs/PROJECT-STATUS.md`](docs/PROJECT-STATUS.md) · [`MODEL-CARD.md`](MODEL-CARD.md) · [`DESIGN-BRIEF.md`](DESIGN-BRIEF.md) · [`IMPLEMENTATION-PLAN.md`](IMPLEMENTATION-PLAN.md) · [`docs/API.md`](docs/API.md) · [`CREDITS.md`](CREDITS.md)
