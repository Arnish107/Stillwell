"""Audit train/test leakage for the wave model and re-score the model on test images WITHOUT a near-twin in training.

    python training/audit_wave_leakage.py --dataset-dir <...>/YOLODatasetFull/YOLODatasetFull

Why: the dataset contains many near-identical copies of the same drawing. A random image-level split puts copies on both
sides, so the headline test accuracy partly measures memorisation. This script:
  1. rebuilds exactly the split used by train_wave.py (seed 42, same stratification, classes 1 and 3);
  2. for each test image finds the closest TRAINING image by mean absolute difference of 64x64 grayscale pixels;
  3. compares that with the typical distance between two different same-class drawings (a baseline);
  4. scores the saved model separately on test images with and without a close training twin;
  5. writes the result into models/wave_model_metadata.json under "leakage_audit".
No claim is made that the "novel" subset is person-independent: the dataset has no person ids.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image
from sklearn.model_selection import train_test_split

sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_wave import KEEP, SEED, load_image, metrics  # noqa: E402

CLOSE = 0.005   # mean abs pixel difference below this = effectively the same drawing (baseline between different drawings: >= 0.0137)
NOVEL = 0.02    # at or above this = clearly a different drawing


def vec(p: str) -> np.ndarray:
    a = np.asarray(Image.open(p).convert("L").resize((64, 64), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0
    return (1.0 - a).ravel()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset-dir", required=True)
    ap.add_argument("--models", default="models")
    a = ap.parse_args()
    root = Path(a.dataset_dir)

    rows = []
    for split in ("train", "val"):
        for img in sorted((root / "images" / split).iterdir()):
            lab = root / "labels" / split / f"{img.stem}.txt"
            if lab.exists():
                rows.append({"filepath": str(img), "class_id": int(lab.read_text().split()[0])})
    full = pd.DataFrame(rows)
    train, tmp = train_test_split(full, test_size=0.20, random_state=SEED, stratify=full["class_id"])
    _, test = train_test_split(tmp, test_size=0.50, random_state=SEED, stratify=tmp["class_id"])
    train, test = (d[d["class_id"].isin(KEEP)].assign(label=lambda x: x["class_id"].map(KEEP)) for d in (train, test))

    T = np.stack([vec(p) for p in train["filepath"]])
    E = np.stack([vec(p) for p in test["filepath"]])
    d = np.array([np.abs(T - e).mean(axis=1).min() for e in E])

    rng = np.random.default_rng(0)
    lab = train["label"].to_numpy()
    base = []
    for _ in range(300):
        i = int(rng.integers(len(T)))
        same = np.where(lab == lab[i])[0]
        same = same[same != i]
        base.append(np.abs(T[rng.choice(same, 40)] - T[i]).mean(axis=1).min())

    import keras
    import tensorflow as tf
    model = keras.models.load_model(Path(a.models) / "wave_model.keras", compile=False)
    X = np.stack([load_image(p, 0)[0].numpy() for p in test["filepath"]])
    prob = model.predict(X, verbose=0)
    pred, y = prob.argmax(1), test["label"].to_numpy()

    def sub(mask):
        return {**metrics(y[mask], pred[mask], prob[mask, 1]), "n_images": int(mask.sum())} if mask.sum() else None

    out = {
        "method": "mean absolute difference of 64x64 grayscale pixels to the nearest training image",
        "baseline_between_different_same_class_drawings": {q: round(float(np.quantile(base, q)), 4) for q in (0.1, 0.5, 0.9)},
        "test_images": int(len(test)),
        "fraction_with_near_identical_training_image": round(float((d < CLOSE).mean()), 3),
        "close_threshold": CLOSE, "novel_threshold": NOVEL,
        "all_test": sub(np.ones(len(d), bool)),
        "with_near_identical_training_image": sub(d < CLOSE),
        "without_near_twin_in_training": sub(d >= NOVEL),
        "note": "'without near twin' is a harsher test than the headline number but is NOT person-independent; the dataset has no person ids.",
    }
    print(json.dumps(out, indent=2))
    meta_path = Path(a.models) / "wave_model_metadata.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta["leakage_audit"] = out
    meta["near_duplicate_audit"]["note"] = ("The dHash audit over-reports (similar-looking simple line drawings can collide); "
                                            "see leakage_audit for the pixel-level audit.")
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
