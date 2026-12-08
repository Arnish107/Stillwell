"""Offline training for the hand-drawn wave model. Run once; the app only loads the saved artifact.

    # credentials come from YOUR environment (create a NEW Kaggle token; revoke the one that was in the old scripts)
    $env:KAGGLE_USERNAME = "..."; $env:KAGGLE_KEY = "..."
    python training/train_wave.py --kaggle
    # or, with the dataset already on disk:
    python training/train_wave.py --dataset-dir path/to/YOLODatasetFull/YOLODatasetFull

Reproduces `parkinsonsdetectionscribble.py`: same split (80/10/10 stratified on the 4 dataset classes, seed 42,
train+val folders merged), same filter (classes 1 and 3 -> labels 0 and 1), same MobileNetV2 head, same
preprocessing (tf.image.resize to 224x224 + mobilenet_v2.preprocess_input), same optimiser/epochs/early stopping.
Differences, all additive: (1) tf.data instead of loading every image into RAM, (2) the class mapping is checked
against the dataset's YAML instead of assumed, (3) a near-duplicate audit between train and test images, because the
file names suggest augmented copies that a random split would scatter across train and test.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import random
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import tensorflow as tf
from PIL import Image
from sklearn.metrics import confusion_matrix
from sklearn.model_selection import train_test_split
from tensorflow.keras import callbacks, layers, models

SEED = 42
IMG_SIZE = (224, 224)
CLASS_NAMES = ["healthy wave", "parkinson wave"]
KEEP = {1: 0, 3: 1}  # dataset class id -> model label (as in the original keep_two())


def set_seed():
    random.seed(SEED); np.random.seed(SEED); tf.random.set_seed(SEED)


def find_root(base: Path, allow_augmented: bool = False) -> Path:
    """The original script used YOLODatasetFull/YOLODatasetFull. Newer dataset versions also ship a
    YOLODatasetFull_Augmented/ copy (about 3x the images). Training on that would put augmented copies of the
    same drawing into train and test, so it is refused unless explicitly requested."""
    found = []
    for images in base.rglob("images"):
        root = images.parent
        if images.is_dir() and (root / "labels").is_dir():
            found.append(root)
    if not found:
        sys.exit(f"No images/ + labels/ folders found under {base}")
    plain = [r for r in found if "augment" not in str(r.relative_to(base)).lower()]
    if plain:
        return sorted(plain)[0]
    if allow_augmented:
        return sorted(found)[0]
    sys.exit("Only an augmented copy of the dataset was found. Pass --allow-augmented to use it (not recommended).")


def read_class_names(root: Path) -> dict[int, str] | None:
    for y in [*root.glob("*.yaml"), *root.parent.glob("*.yaml"), *root.parent.parent.glob("*.yaml")]:
        text = y.read_text(encoding="utf-8", errors="ignore")
        try:
            import yaml
            names = yaml.safe_load(text).get("names")
            if isinstance(names, list):
                return dict(enumerate(map(str, names)))
            if isinstance(names, dict):
                return {int(k): str(v) for k, v in names.items()}
        except Exception:
            m = re.search(r"names:\s*\[(.*?)\]", text, re.S)
            if m:
                return dict(enumerate(s.strip(" '\"") for s in m.group(1).split(",")))
    return None


def verify_mapping(names: dict[int, str] | None, allow: bool) -> dict:
    if names is None:
        if allow:
            return {"verified": False, "note": "no YAML found; mapping assumed from the original script"}
        sys.exit("Could not find the dataset's class-name YAML, so classes 1 and 3 cannot be verified as "
                 "healthy-wave / parkinson-wave. Inspect the dataset, then re-run with --allow-unverified-mapping.")
    n1, n3 = names.get(1, "").lower(), names.get(3, "").lower()
    ok = "wave" in n1 and "wave" in n3 and "health" in n1 and "parkinson" in n3
    if not ok and not allow:
        sys.exit(f"Class 1 is {names.get(1)!r} and class 3 is {names.get(3)!r}; expected healthy wave / parkinson wave. "
                 "Refusing to train with an unverified mapping.")
    return {"verified": ok, "names": names}


def dhash(path: str, size: int = 8) -> int:
    im = Image.open(path).convert("L").resize((size + 1, size), Image.Resampling.LANCZOS)
    a = np.asarray(im, dtype=np.int16)
    bits = (a[:, 1:] > a[:, :-1]).flatten()
    return int("".join("1" if b else "0" for b in bits), 2)


def leak_audit(train_paths, test_paths, max_dist=4) -> dict:
    tr = np.array([dhash(p) for p in train_paths], dtype=object)
    near = 0
    for p in test_paths:
        h = dhash(p)
        if any(bin(h ^ t).count("1") <= max_dist for t in tr):
            near += 1
    return {"test_images": len(test_paths), "with_near_duplicate_in_train": near,
            "fraction": round(near / max(1, len(test_paths)), 4),
            "method": f"64-bit difference hash, Hamming distance <= {max_dist}; a coarse screen that can OVER-report for similar simple "
                      "line drawings. Run training/audit_wave_leakage.py for the stricter pixel-level audit."}


def load_image(path, label):
    img = tf.io.read_file(path)
    img = tf.image.decode_image(img, channels=3, expand_animations=False)
    img.set_shape([None, None, 3])
    img = tf.image.resize(img, IMG_SIZE)
    img = tf.keras.applications.mobilenet_v2.preprocess_input(img)
    return img, label


def make_ds(paths, labels, shuffle):
    ds = tf.data.Dataset.from_tensor_slices((list(map(str, paths)), np.asarray(labels, dtype="int32")))
    if shuffle:
        ds = ds.shuffle(len(paths), seed=SEED)
    return ds.map(load_image, num_parallel_calls=tf.data.AUTOTUNE).batch(32).prefetch(tf.data.AUTOTUNE)


def metrics(y, p, prob1) -> dict:
    tn, fp, fn, tp = (int(v) for v in confusion_matrix(y, p, labels=[0, 1]).ravel())
    n = tn + fp + fn + tp
    prec = tp / (tp + fp) if tp + fp else 0.0
    sens = tp / (tp + fn) if tp + fn else 0.0
    spec = tn / (tn + fp) if tn + fp else 0.0
    f1 = 2 * prec * sens / (prec + sens) if prec + sens else 0.0
    return {"n": n, "accuracy": round((tp + tn) / n, 4), "precision": round(prec, 4), "recall_sensitivity": round(sens, 4),
            "specificity": round(spec, 4), "f1": round(f1, 4),
            "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp, "note": "rows=true [healthy, parkinson], cols=predicted"},
            "majority_class_baseline_accuracy": round(max(tn + fp, fn + tp) / n, 4)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kaggle", action="store_true")
    ap.add_argument("--dataset-dir")
    ap.add_argument("--out", default="models")
    ap.add_argument("--weights", default="imagenet", choices=["imagenet", "none"])
    ap.add_argument("--epochs", type=int, default=25)
    ap.add_argument("--allow-unverified-mapping", action="store_true")
    ap.add_argument("--allow-augmented", action="store_true", help="permit the YOLODatasetFull_Augmented copy (not recommended)")
    ap.add_argument("--samples-png", default="reports/wave_dataset_samples.png")
    a = ap.parse_args()

    if a.kaggle:
        import kagglehub
        if not (os.environ.get("KAGGLE_USERNAME") and (os.environ.get("KAGGLE_KEY") or os.environ.get("KAGGLE_API_TOKEN"))):
            sys.exit("Set KAGGLE_USERNAME and KAGGLE_KEY in your environment first (never hard-code them).")
        base = Path(kagglehub.dataset_download("cornelioac/parkinson-yolo-dataset"))
        source = "kaggle:cornelioac/parkinson-yolo-dataset"
    elif a.dataset_dir:
        base, source = Path(a.dataset_dir), "local-directory"
    else:
        sys.exit("Pass --kaggle or --dataset-dir")
    root = find_root(base, a.allow_augmented)
    print("dataset root:", root)

    mapping = verify_mapping(read_class_names(root), a.allow_unverified_mapping)
    print("class mapping:", mapping)

    rows = []
    for split in ("train", "val"):
        for img in sorted((root / "images" / split).iterdir()):
            lab = root / "labels" / split / f"{img.stem}.txt"
            if lab.exists():
                rows.append({"filepath": str(img), "class_id": int(lab.read_text().split()[0])})
    full = pd.DataFrame(rows)
    print("class counts (all 4 classes):", full["class_id"].value_counts().sort_index().to_dict())

    set_seed()
    train_df, temp_df = train_test_split(full, test_size=0.20, random_state=SEED, stratify=full["class_id"])
    val_df, test_df = train_test_split(temp_df, test_size=0.50, random_state=SEED, stratify=temp_df["class_id"])
    keep = lambda d: d[d["class_id"].isin(KEEP)].assign(label=lambda x: x["class_id"].map(KEEP))
    train_df, val_df, test_df = keep(train_df), keep(val_df), keep(test_df)
    print("wave sizes train/val/test:", len(train_df), len(val_df), len(test_df))

    # Dataset inspection artefacts: sizes and a contact sheet so the reference drawing can be checked by a human.
    sizes = [Image.open(p).size for p in train_df["filepath"].head(50)]
    Path(a.samples_png).parent.mkdir(parents=True, exist_ok=True)
    sheet = Image.new("RGB", (4 * 300, 2 * 300), "white")
    for r, lab in enumerate((0, 1)):
        for c, p in enumerate(train_df[train_df["label"] == lab]["filepath"].head(4)):
            im = Image.open(p).convert("RGB"); im.thumbnail((296, 296)); sheet.paste(im, (c * 300 + 2, r * 300 + 2))
    sheet.save(a.samples_png)
    print("sample sheet (row 1 healthy wave, row 2 parkinson wave):", a.samples_png)

    audit = leak_audit(train_df["filepath"], test_df["filepath"])
    print("near-duplicate audit:", audit)

    base_model = tf.keras.applications.MobileNetV2(input_shape=(*IMG_SIZE, 3), include_top=False,
                                                   weights=None if a.weights == "none" else "imagenet")
    base_model.trainable = False
    model = models.Sequential([base_model, layers.GlobalAveragePooling2D(), layers.Dropout(0.3),
                               layers.Dense(len(CLASS_NAMES), activation="softmax")])
    model.compile(optimizer="adam", loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    hist = model.fit(make_ds(train_df["filepath"], train_df["label"], True),
                     validation_data=make_ds(val_df["filepath"], val_df["label"], False), epochs=a.epochs,
                     callbacks=[callbacks.EarlyStopping(monitor="val_loss", patience=10, restore_best_weights=True)])

    prob = model.predict(make_ds(test_df["filepath"], test_df["label"], False), verbose=0)
    res = metrics(test_df["label"].to_numpy(), prob.argmax(1), prob[:, 1])
    res["epochs_run"] = len(hist.history["loss"])
    print("TEST (original protocol):", json.dumps(res))

    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    model.save(out / "wave_model.keras")
    meta = {
        "model_id": "stillwell-wave-mobilenetv2", "version": "1.0.0",
        "trained_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "architecture": "MobileNetV2(frozen, ImageNet init) > GlobalAveragePooling2D > Dropout(0.3) > Dense(2, softmax)",
        "preprocessing": "RGB -> tf.image.resize(224,224) bilinear -> mobilenet_v2.preprocess_input (-1..1) -> batch",
        "class_mapping": {"0": "healthy wave (dataset class 1)", "1": "Parkinson's wave (dataset class 3)"},
        "class_mapping_verification": mapping,
        "dataset": {"source": source, "split_sizes": {"train": len(train_df), "val": len(val_df), "test": len(test_df)},
                    "class_counts_kept": {"healthy": int((full.class_id == 1).sum()), "parkinson": int((full.class_id == 3).sum())},
                    "example_image_sizes": sizes[:5], "weights_init": a.weights},
        "metrics_original_protocol_test": res,
        "near_duplicate_audit": audit,
        "library_versions": {"tensorflow": tf.__version__, "keras": tf.keras.__version__},
        "sha256": {"wave_model.keras": hashlib.sha256((out / "wave_model.keras").read_bytes()).hexdigest()},
        "warnings": [
            "Random image-level split: images from the same drawer, or augmented copies of one drawing, may sit in both train and test.",
            "Training drawings were made and digitised under study conditions; phone scans of pen-on-paper will differ.",
            "This is a research model, not a diagnostic device.",
        ],
    }
    (out / "wave_model_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("Saved to", out.resolve())


if __name__ == "__main__":
    main()
