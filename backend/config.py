"""Central configuration. Everything tunable lives here; nothing here is secret."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MODEL_DIR = Path(os.environ.get("STILLWELL_MODEL_DIR", ROOT / "models"))
FRONTEND_DIR = Path(os.environ.get("STILLWELL_FRONTEND_DIR", ROOT / "frontend" / "dist"))
# Per-request working directories are created under this root and always removed.
TMP_ROOT = Path(os.environ.get("STILLWELL_TMP_DIR", Path(tempfile.gettempdir()) / "stillwell"))

# ---- Voice recording requirements -------------------------------------------------
RECORDING_NOMINAL_S = 10.0       # what the browser is asked to record
RECORDING_MIN_S = 9.5            # decoded duration below this is rejected (never padded)
RECORDING_MAX_S = 12.0           # decoded duration above this is rejected
MP3_BITRATE = "192k"             # the whole recording is encoded; nothing is trimmed (the notebook selects its own window)
MAX_CLIPPED_FRACTION = 0.01      # >1% of samples at full scale -> reject
MIN_RMS_DBFS = -55.0             # quieter than this is treated as silence

# ---- Upload limits ----------------------------------------------------------------
MAX_AUDIO_BYTES = 12 * 1024 * 1024
MAX_DOC_BYTES = 15 * 1024 * 1024
MAX_PDF_PAGES = 10
MAX_PDF_PAGE_POINTS = 5000       # either page dimension, in PDF points (1/72 in)
MAX_IMAGE_PIXELS = 40_000_000
MAX_RENDER_SIDE = 2200           # longest side, in pixels, of a rendered PDF page
PREVIEW_SIDE = 1200              # preview only; analysis uses the full render
MIN_IMAGE_SIDE = 200

# ---- Resource protection ----------------------------------------------------------
SUBPROCESS_TIMEOUT_S = 40
REQUEST_TIMEOUT_S = 120
MAX_CONCURRENT_JOBS = int(os.environ.get("STILLWELL_MAX_JOBS", "2"))
QUEUE_WAIT_S = 20
RATE_LIMIT_PER_MIN = int(os.environ.get("STILLWELL_RATE_LIMIT", "20"))

# ---- Model input -----------------------------------------------------------------
WAVE_IMG_SIZE = (224, 224)
