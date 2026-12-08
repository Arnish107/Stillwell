import os
import sys
from pathlib import Path

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
os.environ["STILLWELL_RATE_LIMIT"] = "100000"  # tests hammer the API; the limiter has its own test
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pymupdf as fitz  # noqa: E402
import pytest  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from tests import synth  # noqa: E402


@pytest.fixture(scope="session")
def vowel_files(tmp_path_factory):
    d = tmp_path_factory.mktemp("audio")
    x, sr = synth.vowel(10.0, seed=3)
    wav = d / "source.wav"
    synth.write_wav(wav, x, sr)
    out = {fmt: synth.encode(wav, d / f"v.{fmt}", fmt) for fmt in ("webm", "ogg", "mp4", "wav", "mp3")}
    return out


def wave_image(w=900, h=600, wobble=0.0, seed=0, colour=(20, 20, 20), bg=(255, 255, 255)) -> Image.Image:
    """A back-and-forth line like the training task (not a patient drawing)."""
    rng = np.random.default_rng(seed)
    im = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(im)
    pts = []
    for k in range(5):
        xs = range(60, w - 60, 4) if k % 2 == 0 else range(w - 60, 60, -4)
        pts += [(x, 80 + k * (h - 160) / 4 + rng.normal(0, wobble) + 18 * np.sin(x / 90)) for x in xs]
    d.line(pts, fill=colour, width=5)
    return im


def make_pdf(img: Image.Image, extra_blank_pages=0, rotate=0) -> bytes:
    import io
    buf = io.BytesIO()
    img.save(buf, "PNG")
    doc = fitz.open()
    page = doc.new_page(width=img.width * 0.75, height=img.height * 0.75)
    page.insert_image(page.rect, stream=buf.getvalue())
    page.set_rotation(rotate)
    for _ in range(extra_blank_pages):
        doc.new_page()
    out = doc.tobytes()
    doc.close()
    return out
