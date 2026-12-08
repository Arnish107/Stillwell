# Stillwell: everything for my part of the board (app, deployment, trials, problems)

Hey [partner's name],

This is one long message with everything from my side so you don't have to ask me for anything. It's organised with headings so you can jump around; the ZIP has all the actual files (diagrams, graphs, screenshots, raw trial data, reports). I've tried not to cut anything, and I've marked what's **untested / unverified** so we don't claim it on the board.

You're doing the ML part, so I've kept the model stuff to what you need to check consistency (section 10). My main stuff is the app, deployment, trials and problems.

**Two ground rules I stuck to:** (1) nothing here is made up. Every number comes from a trial I actually ran or a report the code generated, and the raw data is in the ZIP. (2) I keep **preliminary / earlier-version** results separate from the **final version (v3)** results, since the app changed a few times.

**Link to the latest app:** see section 11 (it's behind a Vercel login, so you'll need me for a live look; screenshots are in the ZIP).

---

## Quick facts (cheat sheet)

| Thing | Value |
|---|---|
| App name | Stillwell (research-only prototype, **not** a medical device) |
| Final version | v3 = model version 3.0.0, built from `parkinson-s-fusion (8).ipynb` |
| Inputs | 10 s "ahhh" recording to MP3, blue-pencil-on-white drawing to PNG |
| Outputs | voice result, drawing result, combined result (+ what each input contributed) |
| Fusion weight (from the notebook's validation search) | **voice 0.0, drawing 1.0**, so the voice does NOT change the combined result |
| Final trials | **176 recorded: 174 pass, 1 fail, 1 not testable** |
| Processing time (recording + drawing, 10 requests each) | local mean 2.67 s, Docker mean 3.01 s, Vercel mean 6.60 s (max 7.72 s) |
| 30 s target | **met in all 30 timed requests**; slowest Vercel cold start 14.0 s |
| Hosting | Docker image on a Vercel protected **preview** (free plan). Not production. Hugging Face was refused (HTTP 402) |
| Security scan (Trivy) | 74 Critical/High findings, 36 distinct CVEs, 0 fixable, 0 in ffmpeg or Python packages |
| Browsers actually tested | Microsoft Edge and Google Chrome on Windows only. Mobile = emulation. **No Safari, Firefox or real phone** |

## Table of contents
1. Application overview, technologies, functionality, assessment workflow
2. Architecture (frontend, backend, model integration, data processing)
3. How the notebook-8 model was integrated (MP3 and PNG in, results out)
4. Deployment (Docker, Hugging Face, Vercel, configuration)
5. Development iterations (v1, v2, v2.1, v3: what changed and why)
6. Application trials (preliminary vs final, every test, times, averages, pass/fail)
7. Problems faced and solutions (with reasoning)
8. Security and privacy
9. Engineering criteria: met vs unverified
10. Final model statistics (for consistency checks with your parts)
11. Application link and authentication
12. Figures and screenshots (what each one is)
13. Trifold content: paragraphs for application, deployment, trials, problems
14. Everything that is untested, incomplete or open
15. What is in the ZIP
- Appendix A: every API test case and its result in each environment
- Appendix B: every browser trial row
- Appendix C: per-stage processing-time tables

---

## 1. Application overview, technologies, functionality, assessment workflow

{{OVERVIEW}}

---

## 2. Architecture

**Frontend (what runs in the browser)**
- React + TypeScript, built with Vite, styled with Tailwind CSS. A single-page app with 9 pages (home, assessment, understanding Parkinson's, symptoms, diagnosis, treatment, resources, research, privacy) plus a 404 page.
- The assessment is a step flow: intro and consent, voice (prepare microphone, countdown, record, playback), drawing (instructions, upload, preview, confirmations), review, analysis, results.
- Recording uses the browser's own `getUserMedia` and `MediaRecorder`, a live waveform from the Web Audio API, a 3 s countdown, and an automatic stop at 10 s. Nothing is recorded before the participant presses Begin.
- Drawing input: camera capture (`capture="environment"` file input), image upload, or PDF upload. Oversized photos are shrunk in the browser before upload (only dimensions and JPEG quality, colours untouched) so they pass Vercel's 4.5 MB request limit. The browser shows a server-rendered preview of exactly what will be analysed.
- No data is stored in the browser between sessions; refreshing resets to the intro. The "Download summary" file is created in the browser and contains no name or identifier.

**Backend (what runs on the server)**
- Python FastAPI. Endpoints: `POST /api/analyze` (recording and/or drawing in one request), `POST /api/preview/drawing`, `GET /api/health`, `GET /api/model-info`; everything else serves the built web app.
- Modules: `audio_processing.py` (decode, checks, MP3), `image_processing.py` (PDF/image to RGB PNG, blank-page check, optional margin trim), `fusion_core.py` (the production port of the notebook), `security.py` (headers, rate limit), `validation.py` (real file type checks), `errors.py` (plain-language errors), `config.py` (all limits).
- Concurrency control: at most 2 analyses at once (others wait up to 20 s), 20 requests per minute per client.
- Models load once in a background thread at start-up from `models/` (7 files). `/api/health` reports `loading` until ready; if a model file is missing the app returns a plain "not available" message and never an invented result.

**Model integration (the notebook's pipeline)**: the app hands the notebook's pipeline an MP3 and a PNG; see section 3.

**Data processing (one request, step by step)**
1. Upload arrives (multipart). Size caps are enforced while reading.
2. Real file types are checked from the first bytes (not file names).
3. Recording: FFmpeg decode, duration/silence/clipping checks, encode whole recording to MP3 (nothing trimmed).
4. Drawing: PDF page rendered (PyMuPDF) or image decoded, converted to lossless RGB PNG, blank-page check, optional margin trim.
5. Voice: notebook's steadiest-0.2 s window, 13 Praat features, log transform, scaler, logistic regression. Drawing: notebook's single resize to 224x224, MobileNetV2 classifier.
6. Combined = w x voice + (1 - w) x drawing, only if both succeeded. If one input fails, the other's result is still returned and there is no combined result (never fabricated).
7. The request's temporary folder is deleted whether it succeeded or failed.

Diagrams: `02-figures/architecture-frontend-backend`, `audio-image-submission-pipeline`, `assessment-workflow` (PNG and SVG).

---

## 3. How the newest model (notebook 8) was integrated

{{INTEGRATION}}

---

## 4. Deployment

{{DEPLOYMENT}}

{{CONFIG}}

---

## 5. Development iterations (what changed between versions, and why)

Older versions are all preserved in `backups/` and as Docker images/previews; nothing was deleted (one scratch image excepted, see problem 16).

| Version | When | What it was | What changed and why |
|---|---|---|---|
| **v1** | about 1 to 2 Dec 2026 | First complete app. Voice: a 22-feature neural network (from the original `parselmouthconverterFinal.py`), recording trimmed to 9 s with a middle-3-seconds extraction. Drawing: a separate image model. Results shown **independently only**. | The baseline. Docker image built (4.53 GB) and a first protected Vercel preview deployed on 2 Dec. The v1 report says no Hugging Face deployment had been attempted yet; the Hugging Face attempt (refused with HTTP 402) came afterwards. |
| **v2** | 6 Dec 2026 | Notebook-7 pipeline: 13 voice features with log transform, scaler and logistic regression (**C = 0.01**, chosen by cross-validation here); MobileNetV2 drawing model; **combined output** with hand-set weights 0.4 voice / 0.6 drawing; new voice UI (3-2-1 countdown, recording starts at zero, automatic 10 s stop); whole recording converted to **MP3, no trimming**; drawing UI rewritten around plain white paper and blue pencil; new results page with three outputs; one combined API request; Docker moved to TensorFlow 2.20 | The notebook became authoritative. The 22-feature network, 9-second trim and independent-only results were removed (kept in `backups/v1`). |
| **v2.1** | 6 Dec 2026 (evening) | Same as v2 but **C = 0.03** (the notebook's own recorded value) | The project owner's decision after seeing that cross-validation here preferred 0.01 but the notebook printed 0.03 (the two are nearly tied). Voice model retrained once; drawing model reused. v2 kept in `backups/v2-C0.01`. |
| **v3 (final)** | 6 Dec 2026 (night) | Notebook 8: the fusion weight is now **selected by the notebook's validation grid search and read from `fusion_config.json`** (voice 0.0, drawing 1.0); results page explains which input contributed what and says the voice did not change the combined output; per-stage timing in the API; new instruction wording; 42 tests; this full trial series | Required by the final integration spec: no hard-coded 40/60, no manual adjustment, honest reporting when a modality is excluded. v2.1 kept in `backups/v2.1-C0.03-weights0.4` and as image `stillwell:v2.1` |

Version-to-version differences in measured behaviour (all preliminary except v3):

| Item | v1 | v2 | v2.1 | v3 (final) |
|---|---|---|---|---|
| Backend tests | 36 pass | not separately recorded here | 40 pass | 42 pass |
| Local server speed | voice request median 0.53 s (8 requests; voice-only, lighter model) | median 2.8 to 3.0 s (both inputs) | median 2.66 s (max 3.09) | mean 2.67 s (2.25 to 3.00) |
| Docker | 5.1 s start to models loaded | median about 3.0 s | median 2.97 s (max 3.47) | mean 3.01 s (2.47 to 3.43) |
| Vercel preview | voice 1.5 s, drawing 0.7 s (separate requests) | median 9.7 s (max 10.2) | median 7.36 s (max 7.87) | mean 6.60 s (5.57 to 7.72) |
| Trivy (Critical/High) | 393 findings (71 distinct CVEs, 315 were ffmpeg); 0 Python | 494 (420 fixable) on a stale-cache build, then 74 | 74 (36 distinct), 0 fixable | 74 (36 distinct), 0 fixable |
| Fusion | none (independent only) | 0.4 / 0.6 by hand | 0.4 / 0.6 by hand | **0.0 / 1.0 from validation search** |

(The v1 numbers describe a different, simpler pipeline, so they are not directly comparable to the later ones. The v2 and v2.1 rows come from their own reports in the ZIP; their sample sizes were 5 to 8 requests.)

---

## 6. Application trials

### 6.0 What was tested, in order (so you can describe the testing history)
1. **v1 (1 to 2 Dec): preliminary.** 36 backend tests; one real-browser run in Edge; axe-core and Lighthouse; Docker run; Trivy; first Vercel preview checks.
2. **v2 and v2.1 (6 Dec): preliminary.** Backend tests incl. parity with the notebook's own functions (40 pass); real-browser run; Docker and Vercel checks; timing (5 to 8 requests per environment).
3. **v3 (6 Dec, final): the full trial series** below, scripted and rerunnable, with raw data saved.

{{TRIALS}}

### 6.5 Per-stage processing times and individual trials (final, v3)

{{PROCESSING}}

### 6.6 Where every individual test is listed
- **Appendix A** below: every API test case (what was sent, what was expected, and the result in the local server, the container and the Vercel preview).
- **Appendix B** below: all 40 browser trial rows.
- `04-trial-data/APP-TRIALS.csv` in the ZIP: all 176 rows in the required column layout (trial number, device/environment, browser, input type, expected behaviour, observed behaviour, processing time, pass/fail, additional observations), and `raw-data/` for the JSON each run produced.

### 6.7 Preliminary results from earlier versions (kept for the record; not final)
- **v1 backend (36 tests):** browser formats, trimming (markers at 0.5 s kept, 9.4 s dropped), rejection of short/silent/clipped/corrupt audio, parity of the 22-feature extractor with the original code to 1e-9, scaler/column-order checks, wave preprocessing parity, PDF handling, API errors, concurrency (8 parallel requests each returned their own result), cleanup, security headers and the rate limiter.
- **v1 browser, accessibility and layout:** end-to-end run in Edge; 10 routes at 375, 768, 1280, 1440 and 1920 px with no horizontal overflow; keyboard check (skip link first); axe-core 0 violations on 9 pages and 11 assessment states; Lighthouse 100/100/100/100 on informational pages and performance 84 on the assessment page; 24 external links checked (20 scripted, 4 in a real browser).
- **v1 drawing model on simulated A4 PDFs:** 89.1% accuracy with margin trimming (whole page squashed was 57 to 66%).
- **v2.1 (40 tests):** same plus notebook parity (window choice identical on 4 synthetic voices, 13 features equal to 1e-12, `predict_person` outputs equal), blue ink pixel-identical through the pipeline, nothing trimmed from the MP3 (markers at 0.5 s and 9.4 s both survive), 8 parallel analyses each return their own result, old artifacts cannot be loaded. One Edge run: countdown 3.1 s, recording stopped itself at 10.008 s, a 6.2 MB photo shrunk to 1.2 MB, analysis 4.1 s, no console errors. axe 0 violations on 15 views. Lighthouse as above. Timing: local 2.66 s median (max 3.09), container 2.97 s (max 3.47), Vercel 7.36 s (max 7.87), 5 to 8 requests each.
- The axe, Lighthouse, `pip-audit` and `npm audit` results were **not repeated on v3**. Treat them as preliminary.

---

## 7. Problems faced and solutions (with reasoning)

Every row is a real problem from this project. "Why it mattered" and "How tested" are the reasoning behind each fix.

{{PROBLEMS}}

---

## 8. Security and privacy

{{SECURITY}}

**Security history across versions:** v1 Trivy found 393 Critical/High findings (71 distinct CVEs, 315 of them 35 ffmpeg CVEs repeated across nine packages); the one fixable item was removed and ffmpeg exposure was reduced by mapping only the first audio stream. A stale cache later gave 494 findings in a v2 build (420 fixable), fixed by rebuilding with no cache; since then every image (v2, v2.1, v3) shows 74 findings (36 distinct), none fixable, none in ffmpeg or Python.

---

## 9. Engineering criteria: met vs unverified

I used the requirements from the build spec as the criteria. If your board uses a different list, map it onto this one. "Evidence" points to the trial group in `APP-TRIALS.csv` or a report.

| Criterion | Status | Evidence / what is missing |
|---|---|---|
| Whole processing under **30 s** | **Met** | 30 of 30 timed requests (max 7.72 s); cold start max 14.0 s; first request after idle estimated about 20 s (not timed as one trial) |
| Microphone permission handled | **Met** (Edge, Chrome) | granted flow and denied flow (explanation plus retry) in both browsers |
| 3 s countdown, immediate recording at zero | **Met** (Edge, Chrome) | recording began 3.13 to 3.42 s after pressing Begin; screenshot of the countdown |
| 10 s continuous recording, automatic stop, playback, retry | **Met** | 6 recordings stopped after 9.98 to 10.06 s; playback present; Record again works |
| Convert to MP3 (whole recording, no trimming) | **Met** | 15/15 format conversions (WebM, Ogg, MP4, WAV, MP3) in 3 environments; marker test proves nothing is trimmed |
| Voice preprocessing and feature extraction identical to notebook | **Met** | parity 15/15; features agree to about 1e-14 relative |
| Drawing converted to PNG, colours preserved | **Met** | 9/9 conversions; ink stayed blue in the browser preview; pixel-identical test |
| PDF upload and conversion | **Met** | PDF trials in API and browser |
| Independent voice, independent drawing, combined inference | **Met** | 6/6 independent, 6/6 multimodal; voice-only and drawing-only give no combined result |
| Fusion weighting correct | **Met** | combined equals the saved weight times each score in every combined trial |
| Invalid input handling | **Met** except 1 recorded failure | 29/30; the failure is an empty request on Vercel (404 instead of 400), likely a test-tool artefact, not re-tested |
| Oversized files rejected | **Met** | 413 (platform on Vercel; app locally); 6 MB file refused in the browser |
| Temporary files deleted | **Met locally and in the container; unverifiable on Vercel** | 0 files left (2 of 3 checks; the Vercel one cannot be inspected) |
| Concurrency | **Met** (small scale) | 8 requests, 4 at a time, every result identical to its sequential result. Not a load test |
| Cold start | **Measured** | local 5.0 to 5.4 s, container 3.6 to 5.2 s, Vercel 12.6 to 14.0 s |
| Deployment authentication | **Met** | HTTP 302 for the page, health and analysis endpoints when not signed in |
| Responsiveness (mobile and desktop) | **Met in emulation** | 375, 768, 1280, 1920 px, 5 pages, no horizontal scroll; no real phone |
| Browser compatibility | **Partly** | only Edge and Chrome. Safari and Firefox **not tested** |
| Mobile camera capture | **Partly / unverified** | camera input is present and works as a file input; a real phone camera was never used |
| Results match the notebook on identical files | **Met** | 5 identical MP3/PNG pairs, same classes and unusual-feature lists, scores within 1e-4 |
| Real blue-pencil-on-white phone photos work well | **Unverified** | none were available; the training drawings are not blue on white |
| Real human voices work | **Unverified** | all voice tests used synthetic vowels |
| Accessibility (axe, Lighthouse) | **Preliminary only** | measured on v2.1; not repeated on v3; no screen-reader testing |
| Clinical usefulness | **Not claimed** | not a medical device; no clinical validation |

---

## 10. Final model statistics (check your parts against these)

{{MODELSTATS}}

---

## 11. Application link and authentication

{{LINK}}

---

## 12. Figures and screenshots (what each one is, and a suggested caption)

All in the ZIP. Figures are PNG (300 dpi) and SVG on white backgrounds with black, grey and one blue, so they print well and also work on a dark board. I made no ML architecture or training diagrams.

### Figures (`02-figures/`)
| File | What it shows | Suggested caption |
|---|---|---|
| `architecture-frontend-backend` | Browser, FastAPI server, notebook pipeline, FFmpeg, PyMuPDF, Praat, saved model files | "Stillwell sends one request from the browser to a server that converts the files and runs the research pipeline; nothing is stored." |
| `assessment-workflow` | The eight steps a participant goes through | "Assessment workflow: consent, voice, drawing, review, results." |
| `deployment-architecture` | Source project, Docker image, Vercel build, protected preview, signed-in owner, earlier versions kept | "The same Docker image was tested locally, then deployed to a login-protected Vercel preview." |
| `audio-image-submission-pipeline` | Recording to MP3 to voice result; photo or PDF to PNG to drawing result; combined result | "Both inputs are converted once and passed unchanged to the notebook's pipeline." |
| `processing-time-comparison` | Left: stacked per-stage time in each environment with min/mean/max of the total request. Right: slowest request and slowest cold start per environment against the 30 s line | "Measured processing time (10 requests per environment). Voice feature extraction dominates; every request and cold start finished under 30 s." |
| `functionality-test-results` | Pass/fail/not-testable counts per test group over all 176 trials | "176 recorded trials: 174 passed, 1 failed, 1 not testable." |

### Screenshots (`03-screenshots/`, taken from the final app at 2x resolution)
- Desktop (Edge): `desktop-01-homepage`, `02-assessment-intro`, `03-microphone-preparation`, `04-countdown`, `05-active-recording`, `06-recording-complete-playback`, `07-drawing-instructions`, `08-upload-and-preview`, `09-results-DEMONSTRATION`, `10-educational-resources`, `11-research-and-limitations`.
- Mobile layout: the same steps 01 to 09 with prefix `mobile-emulated-` (390 px wide at 3x). **These are a Chromium emulation, not photos from a real phone.** Please caption them "mobile layout (browser emulation)".
- The voice and drawing in all screenshots are **synthetic** (a computer-made vowel and a computer-drawn wave). The upload and results screenshots carry a black banner: "DEMONSTRATION: synthetic test voice and computer-generated drawing. Not a real person. Not a medical result." No real person's data is shown.

---

## 13. Trifold content (ready-to-use paragraphs for the application, deployment, trials and problems sections)

These are written in formal scientific style and use only the numbers above. The same text is in `01-trifold-paragraphs/TRIFOLD-CONTENT.md`. Trim as needed for space.

{{TRIFOLD}}

---

## 14. Everything untested, incomplete or open

{{UNVERIFIED}}

---

## 15. What is in the ZIP (STILLWELL-PARTNER-PACKAGE.zip)

```
00-MESSAGE-TO-PARTNER.md           this message
01-trifold-paragraphs/             TRIFOLD-CONTENT.md
02-figures/                        6 figures, PNG and SVG
03-screenshots/                    20 screenshots (11 desktop, 9 emulated mobile)
04-trial-data/                     APP-TRIALS.csv (176 rows), PROCESSING-TIMES.csv/.md,
                                   raw-data/ (JSON from every run + Trivy output),
                                   scripts/ (code that produced the data)
05-documentation/                  overview, deployment, problems and solutions, model evaluation,
                                   model card, test report, security review, API, README, plan,
                                   model-metadata/ (fusion_config.json, model_metadata.json, evaluation_extras.json)
06-preliminary-testing/            v2.1 test report, v2.1 model evaluation, v2.1 timing data,
                                   v1 test report and v2 test report (earlier, preliminary)
```

I haven't sent this to anyone but you. If anything here disagrees with your parts, tell me which number and I'll check it against the raw data.

---

# Appendix A: every API test case and its result

Each row is a distinct test; cells show passes/total in that environment (some tests ran several times per environment, for example one per audio format). "-" means the test was not run in that environment. Full rows with observed values: `APP-TRIALS.csv`.

{{APPX_A}}

# Appendix B: every browser trial row (Edge and Chrome, final app in the Docker container on localhost)

{{APPX_B}}

# Appendix C: per-stage processing times

See section 6.5 above (same tables) and `PROCESSING-TIMES.csv` in the ZIP.
