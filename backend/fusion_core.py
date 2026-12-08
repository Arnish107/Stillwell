"""Production port of `parkinson-s-fusion (7).ipynb` (the authoritative implementation).

What is ported: FEATURE_COLS, prep(), praat_features(), best_window(), read_voiced_segment(), extract_voice_features(),
load() (image) and predict_person(). The mathematics, Praat parameters, window search, scoring rule and the 0.4 / 0.6
fusion are copied unchanged from the notebook (tests/test_notebook_parity.py executes the notebook's own functions and
compares).

What differs from the notebook, and only this:
  * no Jupyter widgets, Kaggle paths, pip magics or display() calls;
  * FFmpeg is called through `_ffmpeg_pcm()`: list-form arguments (no shell), forced MP3 demuxer, `-protocol_whitelist file`,
    only the first audio stream is mapped, a timeout, and no stdin. The decoded samples are identical to the notebook's
    (`-ac 1 -ar 44100 -f f32le`);
  * models and scaler are loaded once from saved artifacts instead of being trained in the process;
  * predict_person() takes the model bundle explicitly rather than reading notebook globals.

Do NOT add noise reduction, normalisation, pitch correction or any other processing before these functions.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import threading
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import parselmouth
from parselmouth.praat import call

from . import config
from .errors import ScreeningError, ServiceUnavailable

# ---------------------------------------------------------------- notebook constants (unchanged)
FEATURE_COLS = ["MDVP:Jitter(%)", "MDVP:Jitter(Abs)", "MDVP:RAP", "MDVP:PPQ", "Jitter:DDP",
                "MDVP:Shimmer", "MDVP:Shimmer(dB)", "Shimmer:APQ3", "Shimmer:APQ5", "MDVP:APQ",
                "Shimmer:DDA", "NHR", "HNR"]   # HNR must stay last (see prep)
CLIP_SECONDS = 0.2          # notebook setting; do not change without the project owner's approval
IMG = (224, 224)
# NOTE: the fusion weight is NOT a constant. Notebook 8 selects it by a validation grid search (best_w = weights[argmax(...)]);
# the result is saved in models/fusion_config.json by training/train_fusion.py and loaded at start-up.
ODD_Z = 3                   # notebook: abs(z) > 3

ARTIFACTS = ("voice_logreg.joblib", "voice_scaler.joblib", "voice_feature_columns.json", "wave_model.keras",
             "preprocessing_config.json", "fusion_config.json", "model_metadata.json")


def prep(X):
    X = np.array(X, dtype="float64")
    X[:, :-1] = np.log(np.clip(X[:, :-1], 1e-8, None))   # jitter/shimmer/NHR are right-skewed; HNR stays raw
    return X


# ---------------------------------------------------------------- audio -> features
def _ffmpeg_pcm(path: str | Path) -> bytes:
    exe = shutil.which("ffmpeg")
    if exe is None:
        raise ServiceUnavailable("ffmpeg_missing", "Audio processing is not available on this server.")
    try:
        res = subprocess.run(
            [exe, "-nostdin", "-v", "error", "-protocol_whitelist", "file", "-f", "mp3", "-i", str(Path(path).resolve()),
             "-map", "0:a:0", "-vn", "-sn", "-dn", "-ac", "1", "-ar", "44100", "-f", "f32le", "pipe:1"],
            capture_output=True, timeout=config.SUBPROCESS_TIMEOUT_S, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired as exc:
        raise ScreeningError("processing_timeout", "Processing took too long. Please try again.", 504) from exc
    if res.returncode or not res.stdout:
        raise ScreeningError("undecodable_audio",
                             "We could not read that recording. Please record again, and make sure the microphone was working.")
    return res.stdout


def load_recording(path):
    path = Path(path).expanduser()
    if not path.is_file():
        raise FileNotFoundError("Recording not found.")
    return parselmouth.Sound(np.frombuffer(_ffmpeg_pcm(path), dtype="<f4"), 44100)


def praat_features(snd):
    pitch = snd.to_pitch(pitch_floor=75, pitch_ceiling=500)      # (unused below; kept to mirror the notebook exactly)
    pulses = call(snd, "To PointProcess (periodic, cc)", 75, 500)
    limits = (0, 0, 0.0001, 0.02, 1.3)
    values = {}
    jitter = {"MDVP:Jitter(%)": "local", "MDVP:Jitter(Abs)": "local, absolute",
              "MDVP:RAP": "rap", "MDVP:PPQ": "ppq5", "Jitter:DDP": "ddp"}
    shimmer = {"MDVP:Shimmer": "local", "MDVP:Shimmer(dB)": "local_dB",
               "Shimmer:APQ3": "apq3", "Shimmer:APQ5": "apq5", "MDVP:APQ": "apq11", "Shimmer:DDA": "dda"}
    for name, method in jitter.items():
        values[name] = call(pulses, f"Get jitter ({method})", *limits)
    for name, method in shimmer.items():
        values[name] = call([snd, pulses], f"Get shimmer ({method})", *limits, 1.6)
    harmonicity = call(snd, "To Harmonicity (cc)", 0.01, 75, 0.1, 1.0)
    hnr = call(harmonicity, "Get mean", 0, 0)
    values["NHR"] = 10 ** (-hnr / 10)
    values["HNR"] = hnr
    return values


def best_window(snd, seconds=CLIP_SECONDS, step=0.01):
    """Slide a window over the recording and keep the steadiest fully-voiced one (lowest shimmer + jitter).

    NOTE (scientific): choosing the window with the lowest jitter and shimmer can suppress some of the very irregularity
    this project is trying to measure. It is kept exactly as supplied; see MODEL-EVALUATION.md.
    """
    if snd.duration < seconds:
        raise ScreeningError("recording_too_short", "That recording was too short to analyse. Please record again.")
    pitch = snd.to_pitch(time_step=0.01, pitch_floor=75, pitch_ceiling=500)
    f, t = pitch.selected_array["frequency"], pitch.xs()
    best = None
    limits = (0, 0, 0.0001, 0.02, 1.3)
    for s in np.append(np.arange(0, snd.duration - seconds, step), snd.duration - seconds):
        m = (t >= s) & (t < s + seconds)
        if m.sum() == 0 or (f[m] > 0).mean() < 0.95:      # skip windows with silence or unvoiced gaps
            continue
        seg = snd.extract_part(from_time=s, to_time=s + seconds)
        # EXACT SPEED-UP (about 4x), identical selection to the notebook: the notebook computes all 13 features for every window
        # and scores it with MDVP:Shimmer and MDVP:Jitter(%) only. A window can only be chosen if its score beats the current
        # best, so the score is computed first (same Praat calls, same arguments, same floats) and the full 13-feature
        # calculation + finiteness check is run only for windows that would become the new best. tests/test_notebook_parity.py
        # compares the chosen window with the notebook's own best_window() on several recordings.
        try:
            pulses = call(seg, "To PointProcess (periodic, cc)", 75, 500)
            score = (call([seg, pulses], "Get shimmer (local)", *limits, 1.6) / 0.02
                     + call(pulses, "Get jitter (local)", *limits) / 0.004)
        except Exception:
            continue
        if not (best is None or score < best[0]):
            continue
        try:
            ft = praat_features(seg)
        except Exception:
            continue
        if not np.isfinite(list(ft.values())).all():
            continue
        score = ft["MDVP:Shimmer"] / 0.02 + ft["MDVP:Jitter(%)"] / 0.004
        if best is None or score < best[0]:
            best = (score, seg, s)
    if best is None:
        raise ScreeningError("no_steady_voice",
                             "We could not find a steady voiced stretch in that recording. Please record again in a quiet place, "
                             "saying one continuous “ahhh”.")
    return best[1], best[2]


def read_voiced_segment(path, seconds=CLIP_SECONDS):
    return best_window(load_recording(path), seconds)[0]


def extract_voice_features(path):
    try:
        features = praat_features(read_voiced_segment(path))
    except ScreeningError:
        raise
    except Exception as exc:  # Praat errors on degenerate audio
        raise ScreeningError("feature_extraction_failed",
                             "We could not measure your voice reliably from that recording. Please try again in a quieter place.") from exc
    if not np.isfinite(list(features.values())).all():
        raise ScreeningError("feature_extraction_failed",
                             "One or more voice measurements could not be estimated. Please try again in a quieter place.")
    return pd.DataFrame([features])


# ---------------------------------------------------------------- image -> array (the notebook's load(); resizes ONCE here)
def load(fp):
    import tensorflow as tf

    img = tf.image.decode_image(tf.io.read_file(str(fp)), channels=3, expand_animations=False)
    img = tf.image.resize(img, IMG)
    return tf.keras.applications.mobilenet_v2.preprocess_input(img).numpy()


# ---------------------------------------------------------------- saved artifacts + predict_person
class FusionModels:
    """The notebook's trained objects, loaded once from disk. Nothing here ever trains."""

    def __init__(self, model_dir: Path):
        self.model_dir = Path(model_dir)
        self.voice_model = None
        self.scaler = None
        self.wave_model = None
        self.feature_cols: list[str] = []
        self.best_w: float | None = None   # voice weight in [0, 1]; loaded from fusion_config.json
        self.fusion_cfg: dict = {}
        self.meta: dict = {}
        self._lock = threading.Lock()

    def missing_files(self) -> list[str]:
        return [f for f in ARTIFACTS if not (self.model_dir / f).exists()]

    @property
    def available(self) -> bool:
        return self.voice_model is not None and self.wave_model is not None

    @property
    def voice_available(self) -> bool:
        return self.voice_model is not None

    @property
    def wave_available(self) -> bool:
        return self.wave_model is not None

    def load(self) -> None:
        missing = self.missing_files()
        if missing:
            raise FileNotFoundError(f"artifacts missing: {missing}")
        import keras

        self.feature_cols = json.loads((self.model_dir / "voice_feature_columns.json").read_text(encoding="utf-8"))
        if self.feature_cols != FEATURE_COLS:
            raise RuntimeError("saved feature order differs from FEATURE_COLS")
        fusion = json.loads((self.model_dir / "fusion_config.json").read_text(encoding="utf-8"))
        self.fusion_cfg = fusion
        self.best_w = float(fusion["voice_weight"])
        if not (0.0 <= self.best_w <= 1.0):
            raise RuntimeError("fusion voice weight must be between 0 and 1")
        self.meta =json.loads((self.model_dir / "model_metadata.json").read_text(encoding="utf-8"))
        self.scaler = joblib.load(self.model_dir / "voice_scaler.joblib")
        self.voice_model = joblib.load(self.model_dir / "voice_logreg.joblib")
        if self.scaler.n_features_in_ != len(FEATURE_COLS) or self.voice_model.n_features_in_ != len(FEATURE_COLS):
            raise RuntimeError("scaler or voice model does not have 13 inputs")
        self.wave_model = keras.models.load_model(self.model_dir / "wave_model.keras", compile=False)
        if tuple(self.wave_model.input_shape[1:]) != (*IMG, 3):
            raise RuntimeError("wave model input is not 224x224x3")
        self.wave_model(np.zeros((1, *IMG, 3), dtype="float32"), training=False)  # warm-up

    # -- the notebook's voice_predict / wave_model.predict, split so each modality can also run alone
    def voice_scores(self, audio_path, timings: dict | None = None):
        """timings (optional) receives voice_features_s (window search + Praat) and voice_inference_s (log, scaler, regression)."""
        t0 = time.perf_counter()
        vf = extract_voice_features(audio_path)[self.feature_cols]
        t1 = time.perf_counter()
        vf_scaled = self.scaler.transform(prep(vf.to_numpy()))
        odd = [c for c, z in zip(self.feature_cols, vf_scaled[0]) if abs(z) > ODD_Z]
        pv = self.voice_model.predict_proba(vf_scaled)[0]   # [P(healthy), P(parkinson)]
        if timings is not None:
            timings["voice_features_s"] = t1 - t0
            timings["voice_inference_s"] = time.perf_counter() - t1
        return vf, pv, odd, vf_scaled[0]

    def wave_scores(self, image_path, timings: dict | None = None):
        """timings (optional) receives drawing_inference_s: the notebook's load() (decode, one resize, scaling) plus MobileNetV2."""
        t0 = time.perf_counter()
        x = load(image_path)[None]
        with self._lock:
            pw = np.asarray(self.wave_model(x, training=False))[0]
        if timings is not None:
            timings["drawing_inference_s"] = time.perf_counter() - t0
        return pw

    def predict_person(self, image_path, audio_path, w=None):
        """Notebook function of the same name. Returns vf, pv, pw, fused, odd."""
        if not self.available:
            raise ServiceUnavailable("model_unavailable", "The assessment is not available right now.")
        w = self.best_w if w is None else w
        vf, pv, odd, _ = self.voice_scores(audio_path)
        pw = self.wave_scores(image_path)
        fused = w * pv + (1 - w) * pw
        return vf, pv, pw, fused, odd

    def info(self) -> dict:
        m = self.meta
        return {"available": self.available, "voice_available": self.voice_available, "wave_available": self.wave_available,
                "fusion": ({"voice_weight": self.best_w, "wave_weight": round(1 - self.best_w, 10),
                            "method": self.fusion_cfg.get("method"), "how_chosen": self.fusion_cfg.get("how_chosen"),
                            "validation_accuracy_by_weight": self.fusion_cfg.get("validation_accuracy_by_weight"),
                            "tied_best_weights": self.fusion_cfg.get("tied_best_weights")} if self.best_w is not None else None),
                **({k: m.get(k) for k in ("model_id", "version", "trained_at_utc", "voice", "wave", "fusion_evaluation", "limitations",
                                          "preprocessing_leakage_review")} if m else {})}
