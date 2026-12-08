"""Synthetic test signals. These exercise the PIPELINE; they are not patient data and say nothing about accuracy."""
from __future__ import annotations

import subprocess
import wave
from pathlib import Path

import numpy as np
from scipy.signal import lfilter


def vowel(seconds=10.0, sr=44100, f0=120.0, jitter=0.004, shimmer=0.03, noise=0.002, seed=1, marker_second=None):
    """Sustained /a/-like sound: jittered pulse train through two formant resonators."""
    rng = np.random.default_rng(seed)
    n = int(seconds * sr)
    pulses = np.zeros(n)
    t = 0.0
    while t < seconds:
        i = int(t * sr)
        if i < n:
            pulses[i] = 1.0 + shimmer * rng.standard_normal()
        t += (1.0 / f0) * (1 + jitter * rng.standard_normal())
    x = pulses
    for fc, bw in ((800, 80), (1200, 90), (2800, 120)):
        r = np.exp(-np.pi * bw / sr)
        th = 2 * np.pi * fc / sr
        x = lfilter([1 - r], [1, -2 * r * np.cos(th), r * r], x)
    x = x + noise * rng.standard_normal(n) * np.std(x)
    x = x / np.max(np.abs(x)) * 0.5
    if marker_second is not None:  # loud 1 kHz burst to verify which part of the recording is kept
        a, b = int(marker_second * sr), int((marker_second + 0.2) * sr)
        x[a:b] = 0.9 * np.sin(2 * np.pi * 1000 * np.arange(b - a) / sr)
    return x.astype(np.float32), sr


def write_wav(path: Path, x: np.ndarray, sr: int) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def encode(wav: Path, out: Path, fmt: str) -> Path:
    codec = {"webm": ["-c:a", "libopus"], "ogg": ["-c:a", "libvorbis"], "mp4": ["-c:a", "aac"], "wav": ["-c:a", "pcm_s16le"], "mp3": ["-c:a", "libmp3lame"]}[fmt]
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", str(wav), *codec, str(out)], check=True)
    return out
