"""Controlled synthetic-vowel tests of the app's voice extractor. These are NOT patient recordings."""
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
import pandas as pd
import parselmouth

from backend.fusion_core import best_window, load_recording, praat_features

SR = 44100


def vowel(jitter, shimmer, seconds=10.0, seed=0, steady_moments=False):
    """Pulse train through three formant resonators; per-cycle period and amplitude noise set the irregularity."""
    rng = np.random.default_rng(seed)
    x = np.zeros(int(seconds * SR))
    t, f0 = 0.0, 150.0
    while True:
        calm = steady_moments and (t % 2.5) < 0.35          # a 0.35 s steady stretch every 2.5 s
        k = 0.1 if calm else 1.0
        i = int(t * SR)
        if i >= len(x):
            break
        x[i] = 1.0 + k * shimmer * rng.standard_normal()
        t += (1 / f0) * (1 + k * jitter * rng.standard_normal())
    for freq, bw in ((700, 110), (1220, 120), (2600, 160)):
        r = np.exp(-np.pi * bw / SR)
        a1, a2 = 2 * r * np.cos(2 * np.pi * freq / SR), -r * r
        y = np.zeros_like(x)
        for n in range(len(x)):
            y[n] = x[n] + a1 * y[n - 1] + a2 * y[n - 2]
        x = y
    x = x / np.abs(x).max() * 0.5 + 0.001 * rng.standard_normal(len(x))
    return x


def write_wav(path, x):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def window_experiment():
    rows = []
    for signal, steady in (("steady irregularity", False), ("irregular with steady moments", True)):
        for level in (1, 2, 3, 4, 5):
            for seed in (1, 2, 3):
                x = vowel(0.004 * level, 0.03 * level, seed=seed, steady_moments=steady)
                snd = parselmouth.Sound(x, SR)
                whole, best = praat_features(snd), praat_features(best_window(snd)[0])
                rows.append(dict(signal=signal, level=level, seed=seed, jitter_whole=100 * whole["MDVP:Jitter(%)"], jitter_best02=100 * best["MDVP:Jitter(%)"],
                                 shimmer_whole=whole["MDVP:Shimmer"], shimmer_best02=best["MDVP:Shimmer"], hnr_whole=whole["HNR"], hnr_best02=best["HNR"]))
    return pd.DataFrame(rows).groupby(["signal", "level"], as_index=False).mean(numeric_only=True)


def codec_experiment():
    """Same whole-recording features before and after the lossy steps a browser recording passes through."""
    keys = ["MDVP:Jitter(%)", "MDVP:Shimmer", "HNR"]
    out = []
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        write_wav(d / "a.wav", vowel(0.008, 0.06, seconds=3, seed=7))
        run = lambda *a: subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)
        run("-i", str(d / "a.wav"), "-b:a", "192k", str(d / "b.mp3"))
        run("-i", str(d / "a.wav"), "-c:a", "libopus", "-b:a", "32k", str(d / "c.webm"))
        run("-i", str(d / "c.webm"), "-b:a", "192k", str(d / "d.mp3"))
        for label, f in (("original WAV", "a.wav"), ("MP3 192k", "b.mp3"), ("Opus 32k then MP3 (browser path)", "d.mp3")):
            ft = praat_features(parselmouth.Sound(str(d / f)) if f.endswith(".wav") else load_recording(d / f))   # the app loader accepts MP3 only
            out.append(dict(version=label, **{k: round(float(ft[k]), 5) for k in keys}))
    return pd.DataFrame(out)
