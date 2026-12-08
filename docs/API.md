# API reference (v2)

Machine-readable schema: `GET /api/openapi.json`. Interactive docs are disabled. All API responses carry `Cache-Control: no-store`. The old `/api/analyze/voice` and `/api/analyze/wave` endpoints were replaced by one combined endpoint (they now return 404).

Errors always look like:
```json
{ "error": { "code": "recording_too_short", "message": "The recording was 6.0 seconds long, but about 10 seconds are needed. ..." } }
```

| Status | Meaning |
|---|---|
| 400 | nothing to analyse, or a bad page/rotation |
| 413 | file too large (the platform also refuses bodies over 4.5 MB when hosted on Vercel) |
| 415 | not a recognised audio / document type |
| 422 | content could not be used (too short, silent, clipped, blank page, unreadable, no steady voiced stretch) |
| 429 | rate limited (`Retry-After: 60`) |
| 503 | models loading or missing; or the server is busy |
| 504 | processing timeout |

## GET /api/health
```json
{ "status": "ok|loading|degraded", "voice": {"available": true, "reason": null}, "wave": {"available": true, "reason": null}, "audio_tools": true }
```

## GET /api/model-info
Model id/version, the saved evaluation (voice split and test metrics, drawing split and test metrics, simulated fusion evaluation, preprocessing-leakage review), the fusion weights and the limitations list.

## POST /api/analyze
`multipart/form-data`. At least one of:

| Field | Type | Notes |
|---|---|---|
| `recording` | file | WebM, Ogg, MP4/M4A, WAV or MP3, up to 12 MB, decoded duration 9.5 to 12 s. Converted to **one MP3 of the whole recording** (an MP3 upload is passed through untouched). Nothing is trimmed; the notebook pipeline selects its own 0.2 s window |
| `drawing` | file | PDF (up to 10 pages), PNG or JPEG, up to 15 MB (4 MB when hosted on Vercel). Converted to a lossless RGB PNG |
| `page`, `rotate` | int | 0-based PDF page; clockwise 0/90/180/270 |
| `crop` | bool (default true) | trim blank paper around the drawing before the model sees it |

Pipeline: validate signature and size, decode with FFmpeg (first audio stream only), check duration/silence/clipping, convert to MP3, **notebook voice path** (`best_window` -> Praat 13 features -> log -> scaler -> logistic regression), render/decode drawing, blank-page check, optional margin trim, save PNG, **notebook image path** (`load()` -> MobileNetV2), weighted fusion if both succeeded, delete the request's temporary folder.

```json
{ "voice": { "classification": "parkinson_associated | comparison_class",
             "scores": {"comparison_class": 0.57, "parkinson_associated": 0.43},   // logistic-regression probabilities, not clinical
             "features": {"MDVP:Jitter(%)": 0.0023, "...": 0},                      // the 13 measurements
             "odd_features": [{"feature": "HNR", "z": 3.4}],                         // |z| > 3 against the training distribution
             "audio": {"duration_s": 9.96, "level_dbfs": -17.1, "clipped_fraction": 0, "converted_to_mp3": true, "source_format": "webm", "analysed_window_s": 0.2, "note": "..."} } | null,
  "wave":  { "classification": "...", "scores": {...}, "image": {"width": 963, "height": 963, "model_input": [224, 224], "ink_fraction": 0.02, "cropped_to_drawing": true} } | null,
  "fused": { "classification": "...", "scores": {...}, "voice_weight": 0.0, "wave_weight": 1.0, "modality_excluded": "voice" | "drawing" | null, "contributions": {...}, "how_chosen": "...", "note": "..." } | null,   // only when BOTH voice and wave were analysed; the weights are read from models/fusion_config.json (validation-selected by notebook 8's grid search), never hard-coded
  "errors": { "voice": {"code": "...", "message": "..."} | null, "wave": ... },
  "model": {"model_id": "stillwell-fusion", "version": "3.0.0"},
  "timings_s": {"audio_conversion_s": 0.4, "voice_features_s": 1.1, "voice_inference_s": 0.01, "image_conversion_s": 0.1, "drawing_inference_s": 0.3, "fusion_s": 0.0, "server_total_s": 2.1}, "analysed_at": "2026-12-06T12:00:00+00:00" }
```
If one input fails, the other input's own result is still returned, `fused` is `null`, and `errors` names the failure. If neither input could be analysed the response is the error of the first failure (HTTP 422).

## POST /api/preview/drawing
Fields: `file`, `page`, `rotate`, `crop` (as above). Returns `{page_count, page, width, height, cropped, image_data_url}`: a lossless PNG preview of exactly the picture that would be analysed. Rejects a blank page. Stores nothing.
