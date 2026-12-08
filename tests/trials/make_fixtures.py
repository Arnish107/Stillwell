"""Create the SYNTHETIC input files used by the browser trials and screenshots (no real person's voice or drawing is ever used).

    python tests/trials/make_fixtures.py <out_dir>
"""
import io
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from tests import synth  # noqa: E402
from tests.conftest import make_pdf, wave_image  # noqa: E402

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)

x, sr = synth.vowel(12.0, f0=150, jitter=0.004, noise=0.004, seed=11)   # looped by the fake microphone
synth.write_wav(out / "mic.wav", x, sr)

blue = (31, 79, 209)
img = wave_image(1100, 800, wobble=1.2, seed=5, colour=blue, bg=(255, 255, 255))
img.save(out / "drawing_blue_on_white.png")
(out / "drawing_blue_on_white.pdf").write_bytes(make_pdf(img))

# a phone-sized photo: 4000x3000 with mild noise and a faint shadow so the JPEG is several MB (exercises the client-side shrink)
big = wave_image(4000, 3000, wobble=1.2, seed=6, colour=blue, bg=(250, 249, 245))
a = np.asarray(big).astype(np.float32)
rng = np.random.default_rng(1)
a += rng.normal(0, 6, a.shape)
a *= np.linspace(0.93, 1.0, a.shape[1])[None, :, None]
Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(out / "phone_photo_large.jpg", quality=95)

(out / "not_an_image.png").write_bytes(b"this is a text file with a .png name")
(out / "empty.png").write_bytes(b"")
b = io.BytesIO(); Image.new("RGB", (800, 600), "white").save(b, "PNG")
(out / "blank_white.png").write_bytes(b.getvalue())
(out / "oversize_6mb.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * (6 * 1024 * 1024))
for p in sorted(out.iterdir()):
    print(f"{p.name:32s}{p.stat().st_size / 1024:10.0f} KB")
