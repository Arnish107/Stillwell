# Test report (version 4 redesign; model version 3.0: notebook 8 pipeline, C = 0.03, validation-selected fusion weight)

Run 2026-12-06/07 on Windows 11 (Python 3.14.4, Node 24, TensorFlow 2.22, Microsoft Edge/Chromium driven by Playwright), then in Docker (Debian, Python 3.12, TensorFlow 2.20) and on a Vercel preview. Everything listed as passing was actually run. Section 10 lists what was **not** tested. The version 1 report is preserved in `backups/v1/TEST-REPORT.md`.

## 0b. Version 6 (final release) verification, 2026-12-09

Everything below was executed; nothing is assumed.

| Check | Result |
|---|---|
| Browser suite (Chrome + Playwright WebKit, desktop and mobile emulation, axe, reduced motion, full assessment flow, new results page) | 264 of 264 checks passed |
| `pytest tests` | 42 passed |
| Frontend typecheck, lint | clean |
| Prediction parity (3 identical MP3 + PNG pairs): local Windows server vs the earlier baseline | identical (outputs, labels, fusion weight 0.0) |
| Same pairs: Docker `stillwell:v6` vs `v5` | identical; production vs v6 container identical; production vs Windows baseline: labels equal, largest numeric difference 5.2e-13 (platform floating point) |
| Backend and model files (16 SHA-256 hashes) vs the pre-redesign baseline | all match: no model, weight, threshold, preprocessing or backend change |
| API trials (41) | container 41/41; Vercel protected preview 39 pass, 1 fail, 1 not testable (the empty-POST case returns 404 through `vercel curl`; identical in earlier Vercel runs) |
| Mean end-to-end time, 10 requests | container 3.0 s (max 3.4); Vercel 6.8 s (max 8.6) |
| Temporary files after all runs | 0 folders left |
| Trivy on the v6 image | 74 Critical/High, 0 with a fix available (unchanged baseline) |
| Live production (`https://stillwell-ten.vercel.app`) | health ok; full real assessment in Chrome with the supplied recording and drawing completed and showed the result page; the signed-out preview address still redirects to the Vercel login (protection unchanged) |
| Demo video | 1920x1080, 30 fps, H.264 + AAC, 32.2 s, loudness -16.3 LUFS; frames inspected at 27 points across the video; subtitles and narration timed from the speech engine's own word timings |

Not verified: a physical phone or real Safari; a human viewing of the video with sound (the video was checked by extracting frames and measuring audio, not by listening); long-term hosting.

## 0a. Version 5: green and beige, simpler result page, production

Frontend only; section 0 describes version 4.

| Check | Observed |
|---|---|
| Typecheck, lint, build | clean |
| Backend tests; backend and model file hashes | 42 passed; unchanged |
| Browser checks, Chrome and Playwright WebKit | 244 of 244 passed |
| `stillwell:v5` | predictions identical to the v3 container; 41 of 41 API trials, mean 3.1 s; Trivy 74 Critical/High, 0 fixable |
| Production `https://stillwell-ten.vercel.app` (public) | JS and CSS match the tested build; three MP3 + PNG pairs give the same voice, drawing and combined scores as before (8.1 to 9.6 s); drawing-to-result run in Chrome and WebKit with no console errors |

## 0. Version 4: visual redesign (frontend only)

Sections 1 to 10 below describe version 3. The server code, models and fusion file are unchanged (16 files, identical SHA-256 before and after).

| Check | Observed |
|---|---|
| Typecheck, lint, build, `npm audit` | clean; 0 vulnerabilities |
| Backend tests | 42 passed |
| Same three MP3 + PNG pairs, old app vs new | identical on the local server; v3 and v4 containers identical to each other (they differ from Windows only past the 12th decimal of the voice measurements); voice, drawing and combined scores on the Vercel preview equal the old app's |
| Browser checks (`tests/trials/redesign_check.mjs`) | 236 of 236 passed: Chrome and Playwright WebKit 27.2, desktop 1366x860 and emulated mobile 390x844; 146 of 146 in Chrome against the v4 container |
| What those cover | all pages (sideways scroll, clipped text, console errors), story stage buttons, companion placement and off switch, reduced motion. Chrome: axe, countdown, 10 s auto-stop, playback, retry, voice + drawing, voice only. Both engines: PDF and large photo uploads, bad file. **Recording was not exercised in WebKit** |
| Animation library made to throw | homepage renders complete, stage buttons work, no page errors |
| Lighthouse, local server with gzip, mobile / desktop | performance: home 99 / 100, assessment 94 / 100, research 99 / 100; accessibility, best practices, SEO 100. Without compression mobile was 73 to 85; the Vercel preview sends Brotli |
| Docker `stillwell:v4` API trials | 41 of 41 (test rate limit 1000/min); mean 3.0 s, max 3.4 s; temporary folder empty |
| Trivy, `stillwell:v4` | 74 Critical/High (36 distinct), 0 fixable, as in v3 |
| Vercel preview `https://stillwell-icvh2zqn9-webworkscollective887-6611s-projects.vercel.app` | signed-out requests 302 to Vercel login; live JS and CSS byte-identical to the tested build; API trials 39 passed, 1 not testable, 1 "failed" (empty request: a real empty POST returns the correct 400, so this is the test tool); mean 8.9 s, 7.4 to 10.7 s (slower than the 6.6 s measured for v3; cause not investigated) |

Not tested: real Safari, Firefox, a physical phone or camera, real voices, screen readers, people with tremor, and the live preview in a signed-in browser.

## 1. Requirement-by-requirement evidence

| Requirement (from the update brief) | Result | Evidence |
|---|---|---|
| Countdown and automatic recording stop | pass | real MediaRecorder with a fake microphone: recording began 3.1 s after the click, stopped by itself after 10.008 s; server received 9.96 s |
| 10-second recording duration | pass | decoded duration 9.96-10.0 s in every browser run; server rejects under 9.5 s |
| MP3 conversion of the whole recording | pass | `test_every_browser_format_becomes_a_complete_mp3` (WebM, Ogg, MP4, WAV pass through FFmpeg; MP3 passes through untouched); MP3 duration equals the recording within 0.25 s |
| No manual trimming | pass | `test_nothing_is_trimmed...`: a 1 kHz marker at 0.5 s **and** one at 9.4 s both survive into the MP3 |
| Internal voiced-segment selection (`best_window`, 0.2 s) | pass | the chosen window start equals the notebook's own `best_window` on 4 different synthetic voices |
| All 13 acoustic features | pass | `test_extracted_features_equal_the_notebooks` (equal to 1e-12); API returns 13 |
| Logarithmic preprocessing, scaler, logistic regression | pass | `predict_person` matches the notebook's own `predict_person` (voice scores 1e-9, features 1e-12) |
| Blue colour preserved, PNG conversion | pass | `test_blue_ink_on_white_survives_every_step_unchanged`: pixel-identical through decode, `save_png` and read-back; background stays (255,255,255); blue stays blue after the model's scaling |
| MobileNetV2 inference, image resized once | pass | `load()` equals the notebook's `load()` bit for bit; no other resize in the path (margin trim is a crop, not a resize) |
| Independent outputs plus fusion with the saved weight | pass | `fused == w*pv + (1-w)*pw` with w read from `fusion_config.json` (currently 0.0): 1e-12 (function) and 2e-4 (API, 4-decimal rounding) |
| Out-of-distribution warnings (`odd`) | pass | API returns `odd_features` with z-scores; test checks \|z\| > 3 and names; UI shows a warning; summary lists them |
| No combined result if one input fails | pass | `test_a_bad_input_never_fabricates_a_combined_result`, `test_one_input_alone_never_produces_a_fused_result` |
| Invalid input handling | pass | spoofed files (415), empty, oversize (413), blank page, silent, clipped, corrupt, too short, both bad (422), nothing (400) |
| Temporary file deletion; concurrency | pass | temp folder is empty after every success and failure; 8 parallel analyses each return exactly their own result |
| Old artifacts cannot be loaded | pass | `test_old_artifacts_cannot_be_loaded_by_accident` |
| Application result equals notebook result on identical inputs | pass | `test_predict_person_matches_the_notebook`; deployed container and Vercel return the same scores as the local run on the same files |
| 30-second target | pass | median 2.7-3.0 s locally and in Docker; **7.4 s (max 7.9 s) on Vercel** |
| Mobile camera functionality | **partly** | the camera input (`capture="environment"`) is present and works as a normal file input; a real phone camera was **not** tested (section 10) |
| Safari, Chrome, Firefox | **partly** | Chromium (Edge) only; Safari and Firefox were not available (section 10) |

## 2. Backend tests: 42 passed

`python -m pytest tests -q` (2 min 21 s). 9 notebook-parity, 14 audio and image, 17 API tests.

- **Parity (`test_notebook_parity.py`)** executes the notebook's own function definitions straight from the `.ipynb` and compares: chosen window (4 voices), features, `predict_person` (`vf, pv, pw, fused, odd`), fusion arithmetic, `load()`, colour preservation.
- **Audio and images:** all browser formats, no trimming, MP3 passthrough, rejections, video+audio file uses only the audio stream, PDF rendering and rotation, PNG/JPEG decoding, transparency to white, blue-on-white fidelity, blank-page rejection, margin trim.
- **API:** health and model-info, both inputs, one input, one bad input, PDF and JPEG drawings, crop flag, invalid inputs, oversize, concurrency, security headers, missing artifacts (503), old artifacts refused, rate limiter.

Failures during development (all fixed, none in the final run): a test fixture that wrote a constant DC offset and called it "silence" (the app correctly said "no steady voice"); a missing notebook copy path; my first Docker image reused cached system layers (see section 7).

## 3. Reproducing the notebook's training

| | Notebook's recorded output | This project |
|---|---|---|
| Voice split (recordings / people) | 135/18/42 and 22/3/7 | **identical** |
| Drawing split | 1387/173/174 | **identical** |
| Drawing test accuracy | 0.9482758641 | **0.9483** |
| Notebook's own voice cells run unmodified here | C = 0.03, test accuracy 0.738 | C = 0.01, test accuracy 0.714 (a different scikit-learn assigns CV folds differently). **Deployed with C = 0.03 at the project owner's decision: accuracy 73.81%, balanced accuracy 79.17%, exactly the notebook's recorded figures** |
| Paired test: voice / drawing / fused / difference | 73.81% / 95.51% / 95.51% / +0.00 pp (notebook 8's recorded run) | 73.81% / 95.57% / 95.57% / +0.00 pp |

### 3a. Cross-platform numerical agreement (found during the v2.1 check)
The same MP3 and PNG were passed to the model on Windows (TensorFlow 2.22) and inside the Linux container (TensorFlow 2.20): the **voice score is identical to 1e-14** (0.44206537935629 against 0.44206537935629); the **drawing score differs by about 5e-6** (0.427044 against 0.427039), so the combined score differs by about 3e-6 (0.43305239 against 0.43304947). That is ordinary float32 convolution noise between TensorFlow versions; the classification is the same. It is visible in the API only when a combined score sits within a few millionths of a 4-decimal rounding boundary: in one comparison the combined score printed as 0.4331 locally and 0.4330 in the container. Do not expect bit-identical drawing scores across platforms; expect agreement to about 1e-5.

## 4. Real browser, end to end (Edge, fake microphone playing a WAV file)

**Version 3 re-run (40 browser trials, Edge and Chrome, `SCIENCE-FAIR/APP-TRIALS.csv`): all passed.** Microphone permission denied (explanation and retry shown), three consecutive recordings per browser (recording began 3.1-3.4 s after pressing Begin; stopped automatically after 9.98-10.06 s), playback present, three complete assessments per browser (PNG, PDF, 4.2 MB phone-size JPEG shrunk in the browser; mean ink colour of the previewed drawing stayed blue), results page with three sections, contribution table and disclaimers, four invalid uploads refused with plain messages, five pages at four widths with no horizontal scrolling, no console errors. The fake microphone feeds a synthetic vowel, so this tests the interface and pipeline, not voice accuracy. The older v2.1 description follows.

Intro and consent; voice instructions (exact sentence checked in the page text); microphone preparation; countdown; recording; playback; drawing page (every required instruction, material, photography line and the limit text checked in the page text; blue reference stroke `#1f4fd1`; camera input present); upload of a **6.2 MB** photo, which the browser shrank to 1.2 MB with a notice; "Use this drawing" disabled until the three confirmations are ticked; review; analysis (4.1 s); results with voice, hand movement and combined sections and the 40/60 explanation. **Console errors: none.** Forbidden materials (graphite pencil, black pen, lined paper) are never recommended.

## 5. Accessibility and layout

- **axe-core (WCAG 2.2 A/AA + best practice): 0 violations** on 15 views: home, research, privacy, resources, and every assessment step (intro, voice prepare/ready/countdown/recording/done, drawing instructions, drawing preview, review, analysis, results).
- First Tab stop is the skip link; 375 px phone width shows no horizontal scrolling on the new drawing page. (Earlier v1 sweeps covered 375/768/1280/1440/1920 px on all pages; the layout shell is unchanged.)
- **Lighthouse (mobile emulation, local server):** `/`, `/research`, `/resources`, `/privacy`, `/symptoms`: **100 / 100 / 100 / 100** (performance, accessibility, best practices, SEO), LCP 0.9 s. `/assessment`: performance **84** (LCP 4.5 s, it loads the recorder and animation code), others 100. Target of 90+ on informational pages met; the assessment page was not in that target.
- Not done: screen-reader testing, testing with older adults or people with tremor.

## 6. Timing against the 30-second target

Time = upload + the server's whole analysis; excludes the 10 s recording and the countdown. Per environment: one uncounted warm-up, then 10 requests with different synthetic 10 s recordings and drawings (PNG, PDF and JPEG in rotation). Individual trials, per-stage figures and cold starts: `SCIENCE-FAIR/PROCESSING-TIMES.md` and `.csv`.

| Where | Mean total | Min | Max | Under 30 s |
|---|---|---|---|---|
| Local server (Windows, Python 3.14, TF 2.22) | 2.67 s | 2.25 s | 3.00 s | 10 of 10 |
| Docker container `stillwell:v3` on the same PC (hardened flags) | 3.01 s | 2.47 s | 3.43 s | 10 of 10 |
| Vercel protected preview (Hobby, Beta container runtime), via `vercel curl` | 6.60 s | 5.57 s | 7.72 s | 10 of 10 |

Server stages (container means): audio conversion 0.23 s, voice preprocessing + feature extraction 2.64 s, voice inference under 0.01 s, image conversion 0.05 s, drawing inference 0.08 s, fusion under 0.01 s. In the browser (Edge and Chrome, desktop and emulated mobile, against the container) the Analyze button to results took 3.6 to 4.1 s over 6 runs. **The 30 s engineering target was met in every measured trial in every environment.** Cold starts (process or container start to models loaded): local 5.0-5.4 s, container 3.6-5.2 s, **Vercel 12.6-14.0 s after 4 minutes idle** (3 trials; first response after 5.6-7.0 s, while `/api/health` honestly reports `loading`). A first request after idle therefore needs about 13 s of waiting plus about 7 s of analysis, an estimated 20 s; that combined case was not timed as one trial.

## 7. Docker

`stillwell:v3` built (Debian 13, Python 3.12, TensorFlow 2.20.0; `v2.1`, `v2` and `v1` are kept). Run with `--read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges --memory 3g --pids-limit 256`: `/api/model-info` reports version 3.0.0 and voice weight 0.0; 41 API trials passed; `/tmp/stillwell` was empty afterwards.

**Vulnerability scan (Trivy), `stillwell:v3`:** 74 Critical/High findings (36 distinct CVEs), **0 fixable**, 0 in ffmpeg, 0 in Python packages; identical to v2.1. Remaining items are unpatched Debian system packages.

## 8. Vercel protected preview

`https://stillwell-l6m54fvho-webworkscollective887-6611s-projects.vercel.app` (preview, status Ready; Vercel Authentication on). Unauthenticated `GET /`, `GET /api/health` and `POST /api/analyze` all returned HTTP 302 to Vercel's login. Through `vercel curl` (signed in as the owner): 41 API trial rows, 39 passed, **1 failed**, 1 not testable. The failure: an empty request (no fields) returned 404 instead of 400; with `vercel curl` no POST body is sent when there are no form fields, so this is most likely a test-harness artifact (the local server and container return 400 as designed), but it was **not** re-tested with a real empty POST and is left recorded as a failure. The not-testable row is temporary-file deletion, which cannot be inspected from outside the deployment. A 5 MB upload was refused (413) by the platform. Production was **not** promoted. Earlier previews (v1, v2, v2.1) still exist.

## 9. Frontend build

`tsc --noEmit` clean, `eslint` clean, `vite build` succeeds, `npm audit` 0 vulnerabilities.

## 10. Not tested, and limitations

- **Safari and Firefox:** not available on this machine. Safari records `audio/mp4`; the server decodes MP4 (tested with a generated file), but a real Safari recording was never tried.
- **A real phone camera and real photographs of blue pencil on white paper.** The camera input and the shrink path were exercised in Chromium with files only. Lighting, shadows, perspective and paper effects are untested.
- **Real human voices.** All voice tests use synthetic vowels (they exercise the pipeline; they say nothing about accuracy, and several synthetic voices produce unusual measurements).
- Real microphone start latency, screen readers, users with tremor, load testing on Vercel, behaviour after Vercel scales to zero beyond the single cold start measured.
- Vercel timing used `vercel curl` from the PC (includes network and CLI overhead); recordings were synthetic. Browser trials were not run through the protected preview (a browser would need the owner's login); they ran against the same image on localhost.
- **Browsers actually tested:** Microsoft Edge and Google Chrome (installed versions recorded in `SCIENCE-FAIR/APP-TRIALS.csv`), on Windows. Mobile runs are Chromium **emulation** (viewport, touch, user agent), not a physical phone.
- The browser countdown check relies on the measured 3.1-3.4 s delay before recording starts; the sampler for the on-screen digits captured only the last digit.
- The model results are research prototypes: see MODEL-EVALUATION.md for the (weak) voice result and the simulated fusion evaluation.
