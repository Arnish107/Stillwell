"""Upload validation: real file signatures, hard size caps, safe handling.

Browser-supplied filenames and Content-Type headers are never trusted. Nothing is ever
written to disk under a user-controlled name.
"""
from __future__ import annotations

from fastapi import UploadFile

from .errors import ScreeningError

# ffmpeg demuxer names. The demuxer is forced from the detected signature so ffmpeg can
# never be steered into a playlist/concat/network demuxer.
AUDIO_DEMUXERS = {
    "webm": "matroska,webm",
    "ogg": "ogg",
    "mp4": "mov,mp4,m4a,3gp,3g2,mj2",
    "wav": "wav",
    "mp3": "mp3",
}


def sniff_audio(head: bytes) -> str | None:
    if head[:4] == b"\x1a\x45\xdf\xa3":
        return "webm"
    if head[:4] == b"OggS":
        return "ogg"
    if len(head) >= 12 and head[4:8] == b"ftyp":
        return "mp4"
    if head[:4] == b"RIFF" and head[8:12] == b"WAVE":
        return "wav"
    if head[:3] == b"ID3" or (len(head) > 1 and head[0] == 0xFF and (head[1] & 0xE0) == 0xE0):
        return "mp3"
    return None


def sniff_document(head: bytes) -> str | None:
    if head[:5] == b"%PDF-":
        return "pdf"
    if head[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if head[:3] == b"\xff\xd8\xff":
        return "jpeg"
    return None


async def read_capped(upload: UploadFile, max_bytes: int, what: str) -> bytes:
    """Read an upload without ever holding more than max_bytes + one chunk in memory."""
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await upload.read(1024 * 256)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            mb = max_bytes // (1024 * 1024)
            raise ScreeningError(
                "file_too_large",
                f"That {what} is larger than the {mb} MB limit. Please try a smaller file.",
                status=413,
            )
        chunks.append(chunk)
    data = b"".join(chunks)
    if not data:
        raise ScreeningError("empty_file", f"The {what} was empty. Please try again.", status=400)
    return data
