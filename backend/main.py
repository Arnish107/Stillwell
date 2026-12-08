"""Stillwell API + static frontend. Run: uvicorn backend.main:app --host 0.0.0.0 --port 7860"""
from __future__ import annotations

import asyncio
import logging
import shutil
import tempfile
import threading
import time
from contextlib import asynccontextmanager, contextmanager
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

from . import config
from .audio_processing import prepare_recording
from .errors import ScreeningError, ServiceUnavailable
from .fusion_core import FusionModels
from .image_processing import check_has_drawing, crop_to_drawing, load_drawing, make_preview_data_url, save_png
from .security import RateLimit, SecurityHeaders
from .validation import read_capped, sniff_audio, sniff_document

log = logging.getLogger("stillwell")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


# ------------------------------- response schemas -------------------------------
class Scores(BaseModel):
    comparison_class: float
    parkinson_associated: float


class OddFeature(BaseModel):
    feature: str
    z: float


class VoiceResult(BaseModel):
    classification: str  # parkinson_associated | comparison_class
    scores: Scores       # logistic-regression probabilities; NOT clinical probabilities
    features: dict[str, float]
    odd_features: list[OddFeature]  # |z| > 3 against the training distribution
    audio: dict


class WaveResult(BaseModel):
    classification: str
    scores: Scores
    image: dict


class FusedResult(BaseModel):
    classification: str
    scores: Scores
    voice_weight: float
    wave_weight: float
    modality_excluded: str | None  # "voice" if the validation search gave it zero weight, "drawing" likewise
    contributions: dict            # {class: {"voice": w*P_voice, "drawing": (1-w)*P_drawing}}: what each input added to each fused score
    how_chosen: str
    note: str


class ApiErrorBody(BaseModel):
    code: str
    message: str


class AnalysisResult(BaseModel):
    voice: VoiceResult | None
    wave: WaveResult | None
    fused: FusedResult | None  # only when BOTH inputs were processed
    errors: dict[str, ApiErrorBody | None]
    model: dict
    timings_s: dict[str, float]
    analysed_at: str


class DrawingPreview(BaseModel):
    page_count: int
    page: int
    width: int
    height: int
    cropped: bool
    image_data_url: str


class ErrorResponse(BaseModel):
    error: ApiErrorBody


# ------------------------------- app state -------------------------------
fusion = FusionModels(config.MODEL_DIR)
state = {"loading": True, "started": time.time(), "load_error": None}
_jobs = asyncio.Semaphore(config.MAX_CONCURRENT_JOBS)


def _load_models() -> None:
    try:
        fusion.load()
        log.info("models loaded")
    except FileNotFoundError:
        state["load_error"] = "artifacts_missing"
        log.warning("model artifacts not found; assessments are unavailable")
    except Exception:
        state["load_error"] = "load_failed"
        log.exception("models failed to load")
    state["loading"] = False


@asynccontextmanager
async def lifespan(app: FastAPI):
    config.TMP_ROOT.mkdir(parents=True, exist_ok=True)
    for p in config.TMP_ROOT.iterdir():  # leftovers from a crashed run hold user data: clear on start
        shutil.rmtree(p, ignore_errors=True)
    threading.Thread(target=_load_models, daemon=True, name="model-loader").start()
    yield


app = FastAPI(title="Stillwell screening API", version="2.0.0",
              description="Experimental research screening. Not a medical device; not a diagnosis.",
              docs_url=None, redoc_url=None, openapi_url="/api/openapi.json", lifespan=lifespan)
app.add_middleware(RateLimit)
app.add_middleware(SecurityHeaders)


@app.exception_handler(ScreeningError)
async def _screening_error(_: Request, exc: ScreeningError):
    return JSONResponse({"error": {"code": exc.code, "message": exc.message}}, status_code=exc.status)


@app.exception_handler(Exception)
async def _unhandled(_: Request, exc: Exception):
    log.error("unhandled %s", type(exc).__name__)  # type only: no content, no traceback to the client
    return JSONResponse({"error": {"code": "internal_error", "message": "Something went wrong on our side. Please try again."}}, status_code=500)


@contextmanager
def request_dir():
    config.TMP_ROOT.mkdir(parents=True, exist_ok=True)
    d = Path(tempfile.mkdtemp(prefix="req-", dir=config.TMP_ROOT))
    try:
        yield d
    finally:
        shutil.rmtree(d, ignore_errors=True)  # success and failure


async def _slot():
    try:
        await asyncio.wait_for(_jobs.acquire(), timeout=config.QUEUE_WAIT_S)
    except asyncio.TimeoutError:
        raise ServiceUnavailable("busy", "The service is busy right now. Please try again in a minute.")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _label(p) -> str:
    return "parkinson_associated" if int(np.argmax(p)) == 1 else "comparison_class"


def _scores(p) -> dict:
    return {"comparison_class": round(float(p[0]), 4), "parkinson_associated": round(float(p[1]), 4)}


# ------------------------------- API -------------------------------
@app.get("/api/health", tags=["status"])
def health():
    """Readiness of the models and the audio tooling. Exposes no configuration."""
    ffmpeg_ok = shutil.which("ffmpeg") is not None
    status = "loading" if state["loading"] else ("ok" if fusion.available and ffmpeg_ok else "degraded")
    reason = state["load_error"]
    return {"status": status, "voice": {"available": fusion.voice_available, "reason": reason},
            "wave": {"available": fusion.wave_available, "reason": reason}, "audio_tools": ffmpeg_ok}


@app.get("/api/model-info", tags=["status"])
def model_info():
    """Versions, datasets, evaluation recorded at training time, and the fusion weights."""
    return {**fusion.info(), "disclaimer": "Research prototype. Metrics describe experimental performance, not clinical effectiveness."}


def _error_body(exc: ScreeningError) -> dict:
    return {"code": exc.code, "message": exc.message}


@app.post("/api/analyze", response_model=AnalysisResult,
          responses={400: {"model": ErrorResponse}, 422: {"model": ErrorResponse}, 503: {"model": ErrorResponse}}, tags=["assessment"])
async def analyze(recording: UploadFile | None = File(None), drawing: UploadFile | None = File(None),
                  page: int = Form(0), rotate: int = Form(0), crop: bool = Form(True)):
    """One recording (any browser format, converted to MP3) and/or one drawing (PDF, PNG or JPEG, converted to PNG).

    Runs the notebook pipeline. The fused result exists only when BOTH inputs were processed; a failure in one input never
    fabricates a combined result and never hides the other input's own result.
    """
    if state["loading"]:
        raise ServiceUnavailable("loading", "The assessment service is still starting. Please try again in a few seconds.")
    if not fusion.available:
        raise ServiceUnavailable("model_unavailable", "The assessment is not available right now.")
    if recording is None and drawing is None:
        raise ScreeningError("nothing_to_analyse", "Please provide a recording, a drawing, or both.", 400)

    audio_bytes = audio_kind = doc_bytes = doc_kind = None
    if recording is not None:
        audio_bytes = await read_capped(recording, config.MAX_AUDIO_BYTES, "recording")
        audio_kind = sniff_audio(audio_bytes[:16])
        if audio_kind is None:
            raise ScreeningError("unsupported_audio", "That file does not look like an audio recording we can read.", 415)
    if drawing is not None:
        doc_bytes = await read_capped(drawing, config.MAX_DOC_BYTES, "file")
        doc_kind = sniff_document(doc_bytes[:16])
        if doc_kind is None:
            raise ScreeningError("unsupported_file", "Please upload a PDF, PNG or JPEG file.", 415)

    def work():
        out = {"voice": None, "wave": None, "fused": None, "errors": {"voice": None, "wave": None}, "timings_s": {}}
        tm: dict[str, float] = {}      # per-stage timings (seconds), reported in timings_s
        t_all = time.perf_counter()
        first_exc: ScreeningError | None = None
        pv = pw = None
        with request_dir() as d:
            if audio_bytes is not None:
                t = time.perf_counter()
                try:
                    raw = d / "upload.bin"
                    raw.write_bytes(audio_bytes)
                    t_conv = time.perf_counter()
                    prepared = prepare_recording(raw, audio_kind, d)           # -> complete MP3
                    tm["audio_conversion_s"] = time.perf_counter() - t_conv
                    vf, pv, odd, z = fusion.voice_scores(prepared.mp3_path, tm)   # notebook voice path
                    out["voice"] = {
                        "classification": _label(pv), "scores": _scores(pv),
                        "features": {c: float(v) for c, v in vf.iloc[0].items()},
                        "odd_features": [{"feature": c, "z": round(float(zz), 2)} for c, zz in zip(fusion.feature_cols, z) if c in odd],
                        "audio": {"duration_s": prepared.duration_s, "level_dbfs": prepared.rms_dbfs, "clipped_fraction": prepared.clipped_fraction,
                                  "converted_to_mp3": prepared.converted, "source_format": prepared.source_container,
                                  "analysed_window_s": 0.2,
                                  "note": "The model analyses the steadiest 0.2 s voiced window it finds in the whole recording."}}
                except ScreeningError as exc:
                    out["errors"]["voice"] = _error_body(exc); first_exc = first_exc or exc; pv = None
                out["timings_s"]["voice"] = round(time.perf_counter() - t, 2)
            if doc_bytes is not None:
                t = time.perf_counter()
                try:
                    t_img = time.perf_counter()
                    img, _ = load_drawing(doc_bytes, doc_kind, page, rotate)
                    info = check_has_drawing(img)
                    cropped = False
                    if crop:
                        img, ci = crop_to_drawing(img); cropped = ci["cropped"]
                    png = d / "drawing.png"
                    save_png(img, png)                                         # -> RGB PNG, colours preserved
                    tm["image_conversion_s"] = time.perf_counter() - t_img
                    pw = fusion.wave_scores(png, tm)                           # notebook load() + MobileNetV2
                    out["wave"] = {"classification": _label(pw), "scores": _scores(pw),
                                   "image": {"width": img.width, "height": img.height, "model_input": [224, 224], "cropped_to_drawing": cropped, **info}}
                except ScreeningError as exc:
                    out["errors"]["wave"] = _error_body(exc); first_exc = first_exc or exc; pw = None
                out["timings_s"]["wave"] = round(time.perf_counter() - t, 2)
            if pv is not None and pw is not None:                              # weighted late fusion, only with both inputs
                t_fuse = time.perf_counter()
                w = fusion.best_w
                fused = w * pv + (1 - w) * pw
                tm["fusion_s"] = time.perf_counter() - t_fuse
                out["fused"] = {"classification": _label(fused), "scores": _scores(fused), "voice_weight": w, "wave_weight": round(1 - w, 10),
                                "modality_excluded": fusion.fusion_cfg.get("modality_excluded"),
                                "contributions": {"comparison_class": {"voice": round(float(w * pv[0]), 4), "drawing": round(float((1 - w) * pw[0]), 4)},
                                                  "parkinson_associated": {"voice": round(float(w * pv[1]), 4), "drawing": round(float((1 - w) * pw[1]), 4)}},
                                "how_chosen": str(fusion.fusion_cfg.get("how_chosen", "")),
                                "note": "Weighted late fusion of the two outputs. Not a calibrated probability and not a measure of severity."}
        tm["server_total_s"] = time.perf_counter() - t_all
        out["timings_s"].update({k: round(v, 4) for k, v in tm.items()})
        if out["voice"] is None and out["wave"] is None and first_exc is not None:
            raise first_exc
        return out

    await _slot()
    try:
        result = await asyncio.wait_for(run_in_threadpool(work), timeout=config.REQUEST_TIMEOUT_S)
    except asyncio.TimeoutError:
        raise ScreeningError("processing_timeout", "Processing took too long. Please try again.", 504)
    finally:
        _jobs.release()
    return {**result, "model": {"model_id": fusion.meta.get("model_id"), "version": fusion.meta.get("version")}, "analysed_at": _now()}


@app.post("/api/preview/drawing", response_model=DrawingPreview, responses={422: {"model": ErrorResponse}}, tags=["assessment"])
async def preview_drawing(file: UploadFile = File(...), page: int = Form(0), rotate: int = Form(0), crop: bool = Form(True)):
    """Convert the upload to the RGB image that would be analysed (optionally trimmed of blank paper) and return a lossless preview. Stores nothing."""
    data = await read_capped(file, config.MAX_DOC_BYTES, "file")
    kind = sniff_document(data[:16])
    if kind is None:
        raise ScreeningError("unsupported_file", "Please upload a PDF, PNG or JPEG file.", 415)
    await _slot()
    try:
        def work():
            img, count = load_drawing(data, kind, page, rotate)
            check_has_drawing(img)
            cropped = False
            if crop:
                img, ci = crop_to_drawing(img); cropped = ci["cropped"]
            return img, count, cropped
        img, count, cropped = await asyncio.wait_for(run_in_threadpool(work), timeout=config.REQUEST_TIMEOUT_S)
    except asyncio.TimeoutError:
        raise ScreeningError("processing_timeout", "Processing took too long. Please try again.", 504)
    finally:
        _jobs.release()
    return {"page_count": count, "page": page, "width": img.width, "height": img.height, "cropped": cropped,
            "image_data_url": make_preview_data_url(img)}


@app.api_route("/api/{rest:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"], include_in_schema=False)
async def _api_404(rest: str):
    return JSONResponse({"error": {"code": "not_found", "message": "Unknown endpoint."}}, status_code=404)


# ------------------------------- frontend (single-page app) -------------------------------
@app.get("/{path:path}", include_in_schema=False)
async def spa(path: str):
    root = config.FRONTEND_DIR.resolve()
    if not root.exists():
        return JSONResponse({"error": {"code": "frontend_missing", "message": "Frontend has not been built."}}, status_code=404)
    target = (root / path).resolve()
    if path and target.is_file() and root in target.parents:
        headers = {"Cache-Control": "public, max-age=31536000, immutable"} if path.startswith("assets/") else {"Cache-Control": "no-cache"}
        return FileResponse(target, headers=headers)
    if "." in path.rsplit("/", 1)[-1]:  # a missing file (robots.txt, .map, ...) must 404, not return the app shell
        return JSONResponse({"error": {"code": "not_found", "message": "Not found."}}, status_code=404)
    return FileResponse(root / "index.html", headers={"Cache-Control": "no-cache"})
