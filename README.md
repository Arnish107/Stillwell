# Stillwell

An experimental, research-only web app built around the supplied notebook `parkinson-s-fusion (8).ipynb` (authoritative). It looks at two things and can combine them:

1. **Voice.** A 10-second sustained "ahhh" is recorded in the browser and sent to the server, which converts it to MP3 (the whole recording, nothing trimmed) and passes it to the notebook pipeline. The pipeline finds the steadiest 0.2-second voiced window, measures 13 jitter, shimmer and noise features with Praat, applies the notebook's log transform and the saved `StandardScaler`, and classifies with a logistic regression.
2. **Hand movement.** A photograph or scan of a wave drawn in **blue colored pencil or crayon on plain white paper** is converted to a lossless RGB PNG and passed to the notebook's image pipeline (one resize to 224x224, MobileNetV2 scaling, MobileNetV2 classifier).
3. **Combined output.** `fused = w * P_voice + (1 - w) * P_drawing`, only when both inputs were analysed. **`w` is read from `models/fusion_config.json`**, selected by notebook 8's validation grid search; it is currently **0.0, so the voice does not change the combined output** and the app says so.

**It is not a diagnostic device and makes no clinical claims.** The combined method was only evaluated by pairing recordings and drawings from different people. Read [MODEL-EVALUATION.md](MODEL-EVALUATION.md) and [MODEL-CARD.md](MODEL-CARD.md) before drawing any conclusion from its output.

## Status at a glance

| Part | State |
|---|---|
| Notebook port (`backend/fusion_core.py`) | done; the production functions are tested against the notebook's own functions (window choice identical, features equal to 1e-12, `predict_person` outputs equal, fusion equals w and 1-w from the saved file) |
| Voice model | logistic regression, 13 features, **C = 0.03** (the notebook's recorded value), trained once. 7-person test set: accuracy 73.8% (one recording above the always-"Parkinson's" baseline of 71.4%), balanced accuracy 79.2%. Leave-people-out over all 32 people: accuracy 70.6% (the baseline there is 75.4%), balanced accuracy 71.6% |
| Drawing model | MobileNetV2, 94.8% on its 174-image test split; 28% of test drawings have a near-identical training image; no person ids exist, so no person-level test is possible |
| Combined output | 95.6% on a **simulated** paired test, identical to the drawing alone (**+0.00 points**: fusion was not shown to improve accuracy). Not a test on paired data from the same people |
| Frontend (React, TypeScript, Vite, Tailwind), 9 pages | typecheck, lint, build clean; 0 axe violations on every page and assessment step |
| End-to-end time (10 timed requests each) | mean 2.7 s locally (max 3.0), 3.0 s in the container (max 3.4), 6.6 s on Vercel (max 7.7); target 30 s met in every trial. Details: `SCIENCE-FAIR/PROCESSING-TIMES.md` |
| Real tests | `SCIENCE-FAIR/APP-TRIALS.csv`: every trial with expected vs observed behaviour; browser trials in Edge and Chrome only |
| Docker | `stillwell:v3` built, verified and scanned; `v2.1`, `v2` and `v1` kept |
| Vercel | protected preview of v3: https://stillwell-66m1a9wvq-webworkscollective887-6611s-projects.vercel.app |

## What changed from version 1

The 22-feature neural network, the 9-second trim, the middle-3-seconds extraction and the independent-only results are gone. Their code, models, tests and documents are preserved in `backups/v1/` (nothing was deleted). The old model files were moved out of `models/` so they cannot be loaded by accident (a test asserts this).

## Run locally

```powershell
python -m venv .venv ; .\.venv\Scripts\python -m pip install -r requirements-dev.txt
cd frontend ; npm ci ; npm run build ; cd ..
.\.venv\Scripts\python -m uvicorn backend.main:app --port 7860     # http://127.0.0.1:7860
```
Front-end development with hot reload: `cd frontend; npm run dev` (proxies `/api` to port 7860). Requires `ffmpeg` with libmp3lame on PATH.

## Tests and checks

```powershell
.\.venv\Scripts\python -m pytest tests -q          # 40 backend tests incl. notebook parity
cd frontend ; npm run typecheck ; npm run lint ; npm run build
```
Results, browser testing, accessibility, timings and what was NOT tested are in [TEST-REPORT.md](TEST-REPORT.md).

## Train the models (once, offline; the app never trains)

```powershell
pip install -r requirements-train.txt
# datasets: voice CSV is in data/ (public UCI copy); the drawing dataset needs Kaggle (about 5 GB, cached in %USERPROFILE%\.cache\kagglehub)
$env:KAGGLE_USERNAME = "<your username>" ; $env:KAGGLE_KEY = "<a NEW key>"
.\.venv\Scripts\python training\train_fusion.py --kaggle                 # or: --csv data\parkinsons.data --wave-root <...\YOLODatasetFull\YOLODatasetFull>
.\.venv\Scripts\python training\evaluation_extras.py --wave-root <...>   # extra analyses
.\.venv\Scripts\python training\make_evaluation_md.py                    # regenerates MODEL-EVALUATION.md from the saved results
```
`train_fusion.py` reproduces the notebook's cells 0-8 and exports `voice_logreg.joblib`, `voice_scaler.joblib`, `voice_feature_columns.json`, `wave_model.keras`, `preprocessing_config.json`, `fusion_config.json` and `model_metadata.json`. It documents its one deviation: the scaler is fitted inside each cross-validation fold (the notebook fitted it on all training rows first).

**About C.** Deployed: **C = 0.03**, the value the notebook's recorded run selected; it reproduces the notebook's recorded voice test result exactly (73.8% accuracy, 79.2% balanced accuracy). In this environment the notebook's own cells (and this project's corrected selection) pick C = 0.01 instead, because a newer scikit-learn assigns cross-validation folds differently; the two are almost tied (0.7550 against 0.7558) and differ by one test recording out of 42. The C = 0.01 model and its results are preserved in `backups/v2-C0.01/`. Change it with `train_fusion.py --C 0.01 --reuse-wave`.

**Credentials.** The Kaggle key that was in the original scripts was exposed in plain text and was used once, with the owner's permission, to download the drawing dataset. **Please revoke it** at kaggle.com and create a new one.

## Deployment

- **Docker:** `docker build -t stillwell:v3 .` then `docker run --read-only --tmpfs /tmp:rw,size=256m,uid=1000 --cap-drop ALL --security-opt no-new-privileges --memory 2g -p 7860:7860 stillwell:v3` (tested).
- **Vercel:** a protected preview on the Beta container runtime (free Hobby plan): `https://stillwell-66m1a9wvq-webworkscollective887-6611s-projects.vercel.app` (sign in to the owner's Vercel account to open it; unauthenticated requests are redirected to login). Verified through the live URL: model v3.0.0 (C = 0.03, voice weight 0.0) loads, all three outputs return, a 5 MB upload is refused (413), analysis takes a mean of 6.6 s (max 7.7 s over 10 requests), and after four minutes idle the container needs 12.6-14.0 s to load the models (3 trials; `SCIENCE-FAIR/PROCESSING-TIMES.md`). Request bodies over **4.5 MB are refused by the platform**, so uploads are limited to 4 MB and the browser shrinks oversized photos before sending. `Dockerfile.vercel` is a copy of `Dockerfile` that selects the container runtime (keep them in sync). Redeploy with `vercel deploy`; do **not** use `--prod` without also protecting production. Earlier previews were left in place. The current preview adds the "not validated on outside recordings" voice note; the timings above were measured on the preview before it (same models and server code).
- **Hugging Face Docker Spaces** now need a paid PRO subscription, so they were not used.

No secrets are needed at runtime.

## Layout

```
backend/     FastAPI app; fusion_core.py is the port of the notebook
training/    offline training and evaluation scripts (never run by the app)
models/      the trained artifacts the app loads
frontend/    React app (built into frontend/dist and served by FastAPI)
reference/   the supplied notebook, unmodified (tests execute its functions)
backups/v1/  version 1 code, models, tests and documents, preserved
original/    the three original Colab scripts, credentials redacted
tests/       pytest suite and synthetic-signal helpers
reports/     screenshots, timings and analysis outputs
docs/        API reference
```

Documents: [MODEL-EVALUATION](MODEL-EVALUATION.md), [MODEL-CARD](MODEL-CARD.md), [TEST-REPORT](TEST-REPORT.md), [SECURITY-REVIEW](SECURITY-REVIEW.md), [IMPLEMENTATION-PLAN](IMPLEMENTATION-PLAN.md), [DESIGN-BRIEF](DESIGN-BRIEF.md), [CREDITS](CREDITS.md), [docs/API.md](docs/API.md).
