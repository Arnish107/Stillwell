# Implementation plan (version 2: notebook fusion pipeline)

Version 1's plan and findings are preserved in `backups/v1/IMPLEMENTATION-PLAN.md`. This document covers the update that makes `parkinson-s-fusion (7).ipynb` the authoritative implementation.

## 1. What the notebook is, and what was ported

| Notebook cell | Content | Production counterpart |
|---|---|---|
| 0-2 | seeds; voice CSV (13 `FEATURE_COLS`); person-level 70/10/20 split; log `prep`; `StandardScaler`; `LogisticRegression` (balanced), C by `StratifiedGroupKFold` | `training/train_fusion.py` (+ `backend/fusion_core.prep`) |
| 3-5 | wave images (classes 1 and 3), `load()` (decode, **one** resize, MobileNetV2 scaling), 80/10/10 split, MobileNetV2 + GAP + Dropout + Dense | `training/train_fusion.py`, `backend/fusion_core.load` |
| 6-8 | random same-class pairing; validation grid search for the weight (`best_w`, saved to `fusion_config.json`); paired accuracy | `training/train_fusion.py` (`fusion_evaluation`) |
| 9-12 | `read_voiced_segment`, `praat_features`, `extract_voice_features`, `best_window` (`CLIP_SECONDS = 0.2`), `load_recording` | `backend/fusion_core.py` |
| 13 | `predict_person(image_path, audio_path, w)` returning `vf, pv, pw, fused, odd`; ipywidgets UI | `FusionModels.predict_person` (same return values); widgets dropped |

Not ported on purpose: `!pip`/`%pip` lines, `kagglehub` downloads, `imageio_ffmpeg`, `ipywidgets`, `display()`, `/kaggle/working` paths, `save_best_clip` (a notebook debugging helper).

## 2. Deviations from the notebook (all documented, none change the mathematics)

| # | Deviation | Why | Proof it is safe |
|---|---|---|---|
| 1 | FFmpeg called through a safe wrapper (list arguments, forced `mp3` demuxer, `-protocol_whitelist file`, `-map 0:a:0 -vn -sn -dn`, timeout, no stdin) | security of untrusted uploads | decoded samples are identical (`-ac 1 -ar 44100 -f f32le`); feature parity test |
| 2 | `best_window` computes the shimmer/jitter score first and runs the full 13-feature calculation only for windows that would become the new best | the notebook's search takes about 11 s per recording; the target is 30 s end to end | a window can only be chosen if its score beats the current best, so the choice is identical; a test compares the chosen start time with the notebook's own function on 4 recordings (equal) |
| 3 | The scaler is fitted inside each CV fold when choosing C | the notebook scaled all training rows before cross-validating (preprocessing leakage) | reported with both selections in `model_metadata.json` and MODEL-EVALUATION.md |
| 4 | Wave split on indices instead of arrays | to keep file paths for the near-duplicate audit | same `train_test_split` arguments give the same partition |
| 5 | Models and scaler are loaded from files; `predict_person` takes the model bundle | never train at request time | parity test passes |
| 6 | Margin trim (`crop_to_drawing`, on by default, switchable) before the PNG is written | training pictures are tight crops; whole pages collapse accuracy (measured) | only removes blank margin; pixels copied unchanged; tested; effect measured |

## 3. Architecture

```
Browser (React)                                  FastAPI (port 7860 / $PORT)
 MediaRecorder 10 s  --webm/mp4/ogg-->  POST /api/analyze  (multipart: recording, drawing, page, rotate, crop)
 photo / PNG / JPEG / PDF  (<= 4 MB; big photos shrunk in the browser)
                                         read with size caps, sniff real file signatures
                                         recording: FFmpeg decode -> checks (duration, silence, clipping) -> ONE MP3 of the whole recording
                                         drawing:  PDF render / image decode -> blank check -> optional margin trim -> lossless RGB PNG
                                         voice: notebook path  best_window -> Praat 13 features -> log -> scaler -> logistic regression -> pv, odd
                                         drawing: notebook load() (single resize) -> MobileNetV2 -> pw
                                         fused = w*pv + (1-w)*pw   (w from fusion_config.json; only if both present)
                                         temp folder deleted (success or failure)
  also: GET /api/health, /api/model-info, POST /api/preview/drawing, /api/openapi.json; everything else serves the built SPA
```
Models load once in a background thread at start-up. Missing artifacts give a 503 with a plain message, never a made-up result. Concurrency: 2 simultaneous jobs, per-request temp folders, an in-memory rate limiter.

## 3a. Frontend changes
Voice screens use the specified instruction text; "first nine seconds" wording removed everywhere. Drawing step: white-paper-and-blue-pencil notice, materials, six drawing steps, seven photography requirements, camera capture, 4 MB limit with in-browser shrinking, preview, three-item confirmation. One combined request replaces two. Results: voice, hand movement and combined outputs, unusual-measurement (`odd`) warning, and the explicit "tested only on different people" statement. Research page rewritten and fed live from `/api/model-info`.

## 4. Training and artifacts
`training/train_fusion.py` ran once. Outputs in `models/`: `voice_logreg.joblib`, `voice_scaler.joblib`, `voice_feature_columns.json`, `wave_model.keras`, `preprocessing_config.json`, `fusion_config.json`, `model_metadata.json` (with SHA-256 hashes). The notebook carried no saved artifacts, only recorded printouts; those printouts were used as a cross-check (voice split counts and drawing test accuracy reproduced exactly; C differs for a documented reason).

## 5. Safeguards for the model swap
- Version 1 models, code, tests, docs, screenshots: `backups/v1/` (hashes recorded). Old files were moved out of `models/`; a test asserts the loader refuses the old artifacts.
- Docker images `stillwell:v1` and `stillwell:v2` (C = 0.01) and the earlier image were not deleted; `stillwell:v2.1` (C = 0.03, hand-set 0.4/0.6 weights) was also kept; the current image is `stillwell:v3` (notebook 8: C = 0.03, validation-selected weight).
- The Vercel project and URL for v1 are unchanged until the new preview is deployed and checked.

## 6. Outstanding items for the project owner
1. Done at the project owner's decision: C = 0.03 (the notebook's recorded value) is deployed as model v2.1.0 (`train_fusion.py --C 0.03 --reuse-wave`; the drawing model was not retrained). The C = 0.01 version is preserved in `backups/v2-C0.01/`.
2. Revoke the exposed Kaggle key.
3. Confirm the drawing dataset's licence before sharing `models/wave_model.keras`.
4. Collect paired voice and drawing data from the same people before claiming anything about fusion.
