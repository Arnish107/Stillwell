"""Recording -> one valid MP3 of the COMPLETE recording.

The notebook pipeline does its own decoding, voiced-segment selection and feature extraction, so nothing is trimmed or
altered here. This module only:
  1. decodes whatever the browser produced (WebM, Ogg, MP4, WAV, MP3) with FFmpeg into mono 16-bit PCM,
  2. checks the decoded signal is usable (duration from decoded samples, not silent, not badly clipped) and REJECTS it
     otherwise (it never pads, repairs or normalises anything),
  3. encodes the whole signal to MP3 (or passes an uploaded MP3 through unchanged) for the notebook pipeline.

No noise reduction, pitch correction, gain change or normalisation is applied. Every file lives in a caller-owned
temporary directory.
"""
from __future__ import annotations

import math
import shutil
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import config
from .errors import ScreeningError
from .validation import AUDIO_DEMUXERS


@dataclass
class PreparedAudio:
    mp3_path: Path
    duration_s: float
    sample_rate: int
    rms_dbfs: float
    clipped_fraction: float
    source_container: str
    converted: bool


def _run(cmd: list[str]) -> subprocess.CompletedProcess:
    """Run a command without a shell; arguments are never interpolated into a string."""
    try:
        return subprocess.run(cmd, check=False, capture_output=True, timeout=config.SUBPROCESS_TIMEOUT_S, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired as exc:
        raise ScreeningError("processing_timeout", "Processing took too long. Please try again.", 504) from exc
    except FileNotFoundError as exc:
        raise ScreeningError("ffmpeg_missing", "Audio processing is not available on this server.", 503) from exc


def decode_to_wav(src: Path, dst: Path, container: str | None = None) -> None:
    cmd = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-protocol_whitelist", "file"]
    if container:
        cmd += ["-f", AUDIO_DEMUXERS[container]]
    # Take ONLY the first audio stream: video, subtitle and data streams are never decoded (attack-surface reduction).
    cmd += ["-i", str(src), "-map", "0:a:0", "-vn", "-sn", "-dn", "-ac", "1", "-c:a", "pcm_s16le", str(dst)]
    res = _run(cmd)
    if res.returncode != 0 or not dst.exists() or dst.stat().st_size < 64:
        raise ScreeningError("undecodable_audio",
                             "We could not read that recording. Please record again, and make sure the microphone was working.")


def read_wav(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "rb") as w:
        if w.getsampwidth() != 2 or w.getnchannels() != 1:
            raise ScreeningError("undecodable_audio", "The recording was in an unexpected format.")
        sr = w.getframerate()
        frames = w.readframes(w.getnframes())
    return np.frombuffer(frames, dtype="<i2").copy(), sr


def prepare_recording(raw_path: Path, container: str, workdir: Path) -> PreparedAudio:
    full_wav = workdir / "decoded.wav"
    decode_to_wav(raw_path, full_wav, container)
    samples, sr = read_wav(full_wav)
    if sr < 8000:
        raise ScreeningError("bad_sample_rate", "The recording sample rate was too low to analyse.")

    duration = len(samples) / sr
    if duration < config.RECORDING_MIN_S:
        raise ScreeningError(
            "recording_too_short",
            f"The recording was {duration:.1f} seconds long, but about 10 seconds are needed. "
            "Please record again and keep making the sound until the timer finishes.")
    if duration > config.RECORDING_MAX_S:
        raise ScreeningError("recording_too_long", "That recording was longer than expected. Please record again.")

    x = samples.astype(np.float64) / 32768.0
    rms = float(np.sqrt(np.mean(x ** 2)))
    rms_dbfs = 20 * math.log10(rms) if rms > 0 else -120.0
    if rms_dbfs < config.MIN_RMS_DBFS:
        raise ScreeningError("recording_silent",
                             "We could barely hear anything in that recording. Please check your microphone, move a little closer, and try again.")
    clipped = float(np.mean(np.abs(samples.astype(np.int32)) >= 32700))
    if clipped > config.MAX_CLIPPED_FRACTION:
        raise ScreeningError("recording_clipped",
                             "The recording was too loud and became distorted. Please move the microphone a little further away, use a comfortable volume, and try again.")

    mp3 = workdir / "recording.mp3"
    if container == "mp3":
        shutil.copyfile(raw_path, mp3)   # already MP3: pass through untouched
        converted = False
    else:
        res = _run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-i", str(full_wav),
                    "-ac", "1", "-c:a", "libmp3lame", "-b:a", config.MP3_BITRATE, str(mp3)])
        if res.returncode != 0 or not mp3.exists():
            raise ScreeningError("encode_failed", "We could not prepare the recording for analysis. Please try again.")
        converted = True

    # The MP3 must still be the whole recording (no trimming happens anywhere).
    check = workdir / "mp3check.wav"
    decode_to_wav(mp3, check, "mp3")
    s2, sr2 = read_wav(check)
    if abs(len(s2) / sr2 - duration) > 0.25:
        raise ScreeningError("encode_duration_mismatch", "We could not prepare the recording for analysis. Please try again.")

    return PreparedAudio(mp3_path=mp3, duration_s=round(duration, 3), sample_rate=sr, rms_dbfs=round(rms_dbfs, 1),
                         clipped_fraction=round(clipped, 5), source_container=container, converted=converted)
