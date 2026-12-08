# Security and privacy review (version 2)

Scope: this repository as built, the container image and the Vercel preview. Self-review by the author, **not** an independent audit or penetration test. The version 1 review is preserved in `backups/v1/SECURITY-REVIEW.md`; everything in it that still applies is repeated here.

## 1. Review of the new notebook
| Item in the notebook | Risk | Production handling |
|---|---|---|
| `subprocess.run([FFMPEG, "-i", path ...])` on a user file, no forced format, no protocol restriction, no timeout | a crafted file could steer FFmpeg into other demuxers/protocols; hangs | list-form arguments (no shell), demuxer forced to MP3 for the notebook pipeline and chosen from the real file signature for the upload, `-protocol_whitelist file`, `-map 0:a:0 -vn -sn -dn` (only the first audio stream is decoded), 40 s timeout, no stdin. Decoded samples are identical to the notebook's |
| `imageio_ffmpeg` fallback, `kagglehub`, `ipywidgets`, `IPython.display`, `tempfile.TemporaryDirectory` uploads | extra dependencies and attack surface; Kaggle network calls | not used in production code (checked by grep); `kagglehub` and PyYAML are in `requirements-train.txt` only (`pip-audit`: no known vulnerabilities) |
| Notebook's `save_best_clip` writes to `/kaggle/working` | path assumptions | not ported |
| `except Exception: continue` inside the window search | hides errors | kept, as it only skips unusable windows (same behaviour); real failures end as plain-language 422 errors |
| Pickled `joblib` scaler and model | loading a pickle runs code if the file is malicious | artifacts are produced by this project's training script and checked into the repository with SHA-256 hashes in `model_metadata.json`; never load model files from users. Same for `.keras` |

## 2. Controls in place (unchanged from v1 unless noted)
| Area | Control | Evidence |
|---|---|---|
| Upload type | magic-byte detection (audio: WebM, Ogg, MP4, WAV, MP3; documents: PDF, PNG, JPEG); filenames and content types ignored | `test_invalid_inputs_get_structured_errors` |
| Size | streamed read with hard caps (12 MB audio, 15 MB drawings; the interface and Vercel allow 4 MB) | `test_oversize_upload_rejected`, 413 from Vercel on a 5 MB file |
| Documents | encrypted PDFs refused, 10 pages, page and render size bounded, pixel cap 40 MP, PDF parsed in memory (no scripts) | tests |
| Audio | duration from decoded samples, silence and clipping rejected, never padded or repaired; **no processing is applied** (no noise reduction, normalisation or pitch correction) | tests |
| Temporary files | per-request folder, removed in `finally` on success and failure; start-up clears leftovers; folder empty after every API test, including failures and 8 parallel requests; no files left in the container | tests |
| Resource use | 2 concurrent analyses, 120 s request limit, 20 requests/minute per client (in memory) | tests |
| Errors | structured JSON; global handler logs only the exception type | no tracebacks in responses |
| Headers | CSP (no remote scripts, fonts or frames), `Permissions-Policy: microphone=(self)`, `nosniff`, `Referrer-Policy: no-referrer`, HSTS, `no-store` on API responses | `test_security_headers_and_no_store` |
| Retention and privacy | no database, accounts, cookies, analytics or local storage; recordings and drawings are processed in memory and a temp folder and deleted; results exist only in the browser; **not used for training** | code review; privacy page matches behaviour |
| Browser-side shrinking (new) | oversized photos are re-encoded in the user's own browser (canvas) before upload so they fit 4 MB; colours kept; PDFs are never altered | visible notice to the user |
| Secrets | none at runtime; none in the repository (grep); the Kaggle key from the original scripts exists nowhere in the project (see section 4) | grep |
| Old models | version 1 artifacts moved out of `models/` (backed up with hashes); loader requires the 7 new files and refuses the old ones | `test_old_artifacts_cannot_be_loaded_by_accident` |

## 3. Dependency and image scans
- **Python (shipped set):** the exact 69-package Linux/py3.12 set the image installs was resolved and audited: **no known vulnerabilities** (`pip-audit`). Training extras (kagglehub, PyYAML): none. `npm audit`: 0 vulnerabilities (production and development).
- **Container image `stillwell:v3` (Trivy, 6 December 2026, Debian 13, Critical and High only):** **74 findings = 36 distinct CVEs, none with a fix available**, none in ffmpeg and none in Python packages (identical to v2.1 and the rebuilt v2). An earlier v2 build had reused a cached `apt-get upgrade` layer and showed 494 findings (420 fixable); a `--no-cache --pull` rebuild removed every fixable one, which is why the `apt-get upgrade` step exists and why the image should be rebuilt periodically. The remaining 74 are unpatched Debian packages (util-linux, libxml2, libexpat, libsqlite3, openssl, libtiff and similar). `stillwell:v1` had 393 findings (71 distinct) at its last scan, almost all ffmpeg.
- **ffmpeg exposure** is still the most security-relevant surface because it parses untrusted uploads. Reductions: forced demuxers, only the first audio stream decoded, no filters or network protocols, timeouts, non-root user, and the option to run with `--read-only --cap-drop ALL --security-opt no-new-privileges` (tested; the app works under those flags). These reduce but do not remove the risk.

## 4. Credentials
- The Kaggle username and API key hard-coded in the original scripts were exposed in plain text. With the owner's explicit permission the key was used once, from a process environment variable and without being written to any file or log, to download the drawing dataset. It is **still exposed in the owner's original files**; **the owner must revoke it at kaggle.com** and create a new one if Kaggle access is needed. Training reads `KAGGLE_USERNAME` / `KAGGLE_KEY` from the environment only.
- The Vercel CLI wrote a short-lived token file when linking the project; it was deleted. Nothing in the repository or image contains a token. `.env*` and `.vercel` are excluded from images and from uploads.

## 5. Vercel deployment
The preview is behind **Vercel Authentication** (verified: unauthenticated requests are redirected to login). Only preview deployments are used; a `--prod` deployment would be public unless protection is extended to it, and was not made. Platform request limit 4.5 MB. Runtime logs on Vercel are shared across in-flight requests; the app logs only method, path and status, never content. Vercel, as host, may keep ordinary connection records (see the privacy page).

## 6. Residual risks
1. Recordings and drawings are health-related data. They travel over HTTPS and exist briefly in memory and in a temp folder on the server; the hosting provider may log IP, URL and time.
2. In-memory rate limiting resets on restart and is per instance.
3. `style-src 'unsafe-inline'` is allowed (inline style attributes); script execution is not.
4. No authentication beyond Vercel's protection; anyone who can sign in to the owner's Vercel account can use it. Keep it that way until privacy, security and ethics review is done.
5. Unpatched Debian CVEs (section 3) and any future ffmpeg parser bug. Rebuild with `--no-cache --pull` and rescan regularly.
6. Not reviewed for HIPAA, GDPR or any medical regulation; no compliance is claimed.
7. The wave model gives a confident answer for any line drawing (no out-of-distribution check), and the voice model's `|z| > 3` warning does not prevent an answer. These are correctness limits, not security ones, but a hostile image can force a classification.

## 7. Recommended before any wider use
Independent review; privacy impact assessment; ethics/IRB review for human-subject data; periodic image rebuilds and scans; a written retention and incident process; restrict access.
