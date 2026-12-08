"""Drawing upload -> RGB image.

Principles
  * Nothing that could erase tremor-related irregularity is applied: no smoothing, denoising,
    thresholding, deskewing or contrast stretching. The geometric operations are (a) EXIF/PDF page
    rotation metadata, (b) an explicit user-chosen 90-degree rotation, and (c) crop_to_drawing(), which
    only removes blank margin (copying the drawing's pixels unchanged) and can be switched off.
  * Transparent PNGs are composited onto white (a transparent background is paper-white, not black).
  * PDF pages are rendered with PyMuPDF at a bounded size; the file is parsed in memory and never
    executed (no JavaScript, no external links followed).
"""
from __future__ import annotations

import base64
import io

import numpy as np
from PIL import Image, ImageOps

from . import config
from .errors import ScreeningError

Image.MAX_IMAGE_PIXELS = config.MAX_IMAGE_PIXELS  # decompression-bomb guard (raises above this)

_ROT = {0: None, 90: Image.Transpose.ROTATE_270, 180: Image.Transpose.ROTATE_180, 270: Image.Transpose.ROTATE_90}


def _bad_file() -> ScreeningError:
    return ScreeningError("unreadable_drawing", "We could not open that file. Please upload a PDF, PNG or JPEG of your drawing.")


def pdf_page_count(data: bytes) -> int:
    import pymupdf as fitz

    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise _bad_file() from exc
    try:
        if doc.needs_pass or doc.is_encrypted:
            raise ScreeningError("pdf_encrypted", "That PDF is password protected. Please upload an unprotected copy.")
        return doc.page_count
    finally:
        doc.close()


def render_pdf(data: bytes, page: int) -> Image.Image:
    import pymupdf as fitz

    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise _bad_file() from exc
    try:
        if doc.needs_pass or doc.is_encrypted:
            raise ScreeningError("pdf_encrypted", "That PDF is password protected. Please upload an unprotected copy.")
        n = doc.page_count
        if n < 1:
            raise _bad_file()
        if n > config.MAX_PDF_PAGES:
            raise ScreeningError(
                "pdf_too_many_pages",
                f"That PDF has {n} pages. Please upload a scan with at most {config.MAX_PDF_PAGES} pages, ideally just the drawing.",
            )
        if not (0 <= page < n):
            raise ScreeningError("bad_page", "That page number does not exist in the PDF.", 400)
        pg = doc.load_page(page)
        w, h = pg.rect.width, pg.rect.height
        if w <= 0 or h <= 0 or max(w, h) > config.MAX_PDF_PAGE_POINTS:
            raise ScreeningError("pdf_page_size", "That PDF page has an unusual size. Please scan at a standard paper size.")
        zoom = min(200 / 72, config.MAX_RENDER_SIDE / max(w, h))  # <=200 dpi and bounded pixel size
        pix = pg.get_pixmap(matrix=fitz.Matrix(zoom, zoom), colorspace=fitz.csRGB, alpha=False)  # honours /Rotate
        return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    except ScreeningError:
        raise
    except Exception as exc:
        raise _bad_file() from exc
    finally:
        doc.close()


def decode_image(data: bytes) -> Image.Image:
    try:
        img = Image.open(io.BytesIO(data))
        if img.width * img.height > config.MAX_IMAGE_PIXELS:
            raise ScreeningError("image_too_large", "That image has too many pixels. Please use a smaller scan or photo.", 413)
        img.load()
        img = ImageOps.exif_transpose(img)  # phone photos carry their orientation in EXIF
    except ScreeningError:
        raise
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise ScreeningError("image_too_large", "That image has too many pixels. Please use a smaller scan or photo.", 413) from exc
    except Exception as exc:
        raise _bad_file() from exc
    return to_rgb_on_white(img)


def to_rgb_on_white(img: Image.Image) -> Image.Image:
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        rgba = img.convert("RGBA")
        bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        return Image.alpha_composite(bg, rgba).convert("RGB")
    return img.convert("RGB")


def load_drawing(data: bytes, kind: str, page: int = 0, rotate: int = 0) -> tuple[Image.Image, int]:
    """Return (RGB image, page_count). page_count is 1 for PNG/JPEG."""
    if rotate not in _ROT:
        raise ScreeningError("bad_rotation", "Rotation must be 0, 90, 180 or 270 degrees.", 400)
    if kind == "pdf":
        count = pdf_page_count(data)
        img = render_pdf(data, page)
    else:
        count, img = 1, decode_image(data)
    if _ROT[rotate] is not None:
        img = img.transpose(_ROT[rotate])
    if min(img.size) < config.MIN_IMAGE_SIDE:
        raise ScreeningError("image_too_small", "That image is too small to analyse. Please scan at a higher resolution.")
    return img, count


def check_has_drawing(img: Image.Image) -> dict:
    """Reject only what cannot be analysed: an effectively blank page.

    A page counts as blank when almost no pixel is meaningfully darker than the paper. This is a
    sanity gate, not a quality score, and it never modifies the image.
    """
    gray = np.asarray(img.convert("L"), dtype=np.float32)
    paper = float(np.percentile(gray, 90))
    ink = float((gray < paper - 40).mean())
    if ink < 0.0003:
        raise ScreeningError(
            "no_drawing_found",
            "We could not find a drawing on that page. Please check the scan is not blank and the pen or pencil line is dark enough, then try again.",
        )
    return {"ink_fraction": round(ink, 5)}


def crop_to_drawing(img: Image.Image, margin: float = 0.06) -> tuple[Image.Image, dict]:
    """Trim blank paper so the drawing fills a square frame, like the training images.

    The wave model was trained on square images in which the drawing fills the frame. A scanned page is mostly empty
    paper; squashing it whole to 224x224 shrinks the line to a few pixels (measured: accuracy falls from 93% to
    57-66% on simulated pages, and returns to 90% with this crop; see MODEL-CARD.md).
    This only removes margin and pads with the page's own paper colour. Pixels of the drawing are copied unchanged:
    no smoothing, thresholding, denoising or resampling of the line.
    Falls back to the full image if no stable drawing region is found.
    """
    scale = min(1.0, 1000 / max(img.size))
    small = img.convert("L").resize((max(1, round(img.width * scale)), max(1, round(img.height * scale)))) if scale < 1 else img.convert("L")
    g = np.asarray(small, dtype=np.float32)
    ys, xs = np.nonzero(g < np.percentile(g, 90) - 40)
    if ys.size < 50:
        return img, {"cropped": False}
    # percentiles instead of min/max so isolated specks and scanner edge marks do not stretch the box
    y0, y1 = np.percentile(ys, [0.2, 99.8]) / scale
    x0, x1 = np.percentile(xs, [0.2, 99.8]) / scale
    side = int(max(y1 - y0, x1 - x0) * (1 + 2 * margin))
    side = max(side, config.MIN_IMAGE_SIDE)
    cx, cy = int((x0 + x1) / 2), int((y0 + y1) / 2)
    left, top = cx - side // 2, cy - side // 2
    if side >= max(img.size) * 0.95:  # the drawing already fills the page
        return img, {"cropped": False}
    bg = tuple(int(v) for v in np.median(np.asarray(img.resize((64, 64))).reshape(-1, 3), axis=0))
    canvas = Image.new("RGB", (side, side), bg)
    sx0, sy0, sx1, sy1 = max(left, 0), max(top, 0), min(left + side, img.width), min(top + side, img.height)
    canvas.paste(img.crop((sx0, sy0, sx1, sy1)), (sx0 - left, sy0 - top))
    return canvas, {"cropped": True, "box": [left, top, left + side, top + side]}


def save_png(img: Image.Image, path) -> None:
    """Lossless RGB PNG, colours untouched (blue ink and white paper stay as photographed). The notebook's load() reads this file."""
    img.convert("RGB").save(path, format="PNG", compress_level=3)


def make_preview_data_url(img: Image.Image) -> str:
    """Lossless PNG, scaled down for display only (analysis uses the full render)."""
    side = config.PREVIEW_SIDE
    prev = img
    if max(img.size) > side:
        r = side / max(img.size)
        prev = img.resize((max(1, round(img.width * r)), max(1, round(img.height * r))), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    prev.save(buf, format="PNG", optimize=False)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

