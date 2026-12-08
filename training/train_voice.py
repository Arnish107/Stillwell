"""Offline training for the voice model. Run once; the app only ever loads the saved artifacts.

    python training/train_voice.py --csv data/parkinsons.data
    # or, with your own (new) Kaggle credentials in KAGGLE_USERNAME / KAGGLE_KEY:
    python training/train_voice.py --kaggle

What this does
  1. Reproduces the protocol in the original `parkinson's_voice_final.py` (same architecture, seed,
     80/10/10 stratified ROW-level split, scaler fitted on the training rows, early stopping). The
     model trained this way is the deployed artifact, so the app matches the supplied script.
  2. Audits that protocol. The dataset has 195 recordings from 32 people (6-7 each). A row-level
     split puts the same person in train and test. We therefore also report a subject-level
     (grouped) cross-validation, which is the honest estimate. Both sets of numbers are written to
     voice_model_metadata.json; neither is hidden.
  3. Exports: voice_model.keras, voice_scaler.joblib, voice_feature_columns.json,
     voice_model_metadata.json.

No credentials are stored in this repository.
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

import joblib
import numpy as np
import pandas as pd
import sklearn
import tensorflow as tf
from sklearn.metrics import confusion_matrix, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold, train_test_split
from sklearn.preprocessing import StandardScaler
from tensorflow.keras import callbacks, layers, models

CLASS_NAMES = ["healthy", "parkinson"]  # label 0 / label 1, as in the original script
SEED = 42


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    tf.random.set_seed(seed)


def build_model(n_features: int) -> tf.keras.Model:
    """Architecture exactly as in the original script."""
    model = models.Sequential([
        layers.Input(shape=(n_features,)),
        layers.Dense(32, activation="relu"),
        layers.Dropout(0.3),
        layers.Dense(16, activation="relu"),
        layers.Dropout(0.3),
        layers.Dense(len(CLASS_NAMES), activation="softmax"),
    ])
    model.compile(optimizer="adam", loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    return model


def fit(model, X_tr, y_tr, X_va, y_va):
    return model.fit(
        X_tr, y_tr, validation_data=(X_va, y_va), epochs=100, batch_size=16, verbose=0,
        callbacks=[callbacks.EarlyStopping(monitor="val_loss", patience=10, restore_best_weights=True)],
    )


def metrics(y_true, y_pred, prob1=None) -> dict:
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = (int(v) for v in cm.ravel())
    n = tn + fp + fn + tp
    prec = tp / (tp + fp) if tp + fp else 0.0
    sens = tp / (tp + fn) if tp + fn else 0.0
    spec = tn / (tn + fp) if tn + fp else 0.0
    f1 = 2 * prec * sens / (prec + sens) if prec + sens else 0.0
    out = {
        "n": n, "accuracy": (tp + tn) / n, "precision": prec, "recall_sensitivity": sens,
        "specificity": spec, "f1": f1, "balanced_accuracy": (sens + spec) / 2,
        "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp,
                             "note": "rows=true [healthy, parkinson], cols=predicted"},
    }
    if prob1 is not None and len(set(y_true)) == 2:
        out["roc_auc"] = float(roc_auc_score(y_true, prob1))
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in out.items()}


def load_dataframe(args) -> tuple[pd.DataFrame, str]:
    if args.kaggle:
        import kagglehub  # uses KAGGLE_USERNAME / KAGGLE_KEY from the environment, never from code

        if not (os.environ.get("KAGGLE_USERNAME") and (os.environ.get("KAGGLE_KEY") or os.environ.get("KAGGLE_API_TOKEN"))):
            sys.exit("Set KAGGLE_USERNAME and KAGGLE_KEY in your environment first (do not hard-code them).")
        folder = Path(kagglehub.dataset_download("imkrkannan/parkinsons"))
        csv = next(folder.rglob("*.csv"))
        return pd.read_csv(csv), "kaggle:imkrkannan/parkinsons"
    return pd.read_csv(args.csv), f"file:{Path(args.csv).name}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="data/parkinsons.data")
    ap.add_argument("--kaggle", action="store_true", help="download imkrkannan/parkinsons via kagglehub")
    ap.add_argument("--out", default="models")
    ap.add_argument("--cv-repeats", type=int, default=3)
    args = ap.parse_args()

    df, source = load_dataframe(args)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    # The authoritative feature order is the CSV's own column order with name/status removed.
    feature_cols = [c for c in df.columns if c not in ("name", "status")]
    X_all = df[feature_cols].to_numpy(dtype="float32")
    y_all = df["status"].to_numpy(dtype="int32")
    subjects = df["name"].str.extract(r"_(S\d+)_")[0]
    if subjects.isna().any():
        sys.exit("Could not parse subject ids from the 'name' column; subject-level evaluation needs them.")
    groups = subjects.to_numpy()

    print(f"rows={len(df)} subjects={subjects.nunique()} features={len(feature_cols)} class_counts={np.bincount(y_all).tolist()}")

    # ---------------- 1. Original protocol (deployed artifact) ----------------
    set_seed(SEED)
    idx = np.arange(len(df))
    tr, tmp = train_test_split(idx, test_size=0.20, random_state=SEED, stratify=y_all)
    va, te = train_test_split(tmp, test_size=0.50, random_state=SEED, stratify=y_all[tmp])
    scaler = StandardScaler().fit(X_all[tr])
    Xtr, Xva, Xte = (scaler.transform(X_all[i]) for i in (tr, va, te))
    model = build_model(len(feature_cols))
    hist = fit(model, Xtr, y_all[tr], Xva, y_all[va])
    prob = model.predict(Xte, verbose=0)
    orig = metrics(y_all[te], prob.argmax(1), prob[:, 1])
    orig["epochs_run"] = len(hist.history["loss"])
    leak = sorted(set(groups[te]) & set(groups[tr]))
    orig["subjects_in_test"] = int(len(set(groups[te])))
    orig["test_subjects_also_in_train"] = int(len(leak))
    orig["majority_class_baseline_accuracy"] = round(float(max(np.bincount(y_all[te])) / len(te)), 4)
    print("ORIGINAL PROTOCOL (row-level split):", json.dumps(orig))

    # ---------------- 2. Subject-level cross-validation (honest estimate) ----------------
    repeats = []
    for r in range(args.cv_repeats):
        yt, yp, pp = [], [], []
        skf = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED + r)
        for fold, (tr_i, te_i) in enumerate(skf.split(X_all, y_all, groups)):
            set_seed(SEED + 100 * r + fold)
            inner = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED + r)
            tr_in, va_in = next(inner.split(X_all[tr_i], y_all[tr_i], groups[tr_i]))
            tr_idx, va_idx = tr_i[tr_in], tr_i[va_in]
            sc = StandardScaler().fit(X_all[tr_idx])
            m = build_model(len(feature_cols))
            fit(m, sc.transform(X_all[tr_idx]), y_all[tr_idx], sc.transform(X_all[va_idx]), y_all[va_idx])
            p = m.predict(sc.transform(X_all[te_i]), verbose=0)
            yt += y_all[te_i].tolist(); yp += p.argmax(1).tolist(); pp += p[:, 1].tolist()
        repeats.append(metrics(np.array(yt), np.array(yp), np.array(pp)))
        print(f"SUBJECT-LEVEL CV repeat {r}:", json.dumps(repeats[-1]))
    keys = ["accuracy", "precision", "recall_sensitivity", "specificity", "f1", "balanced_accuracy", "roc_auc"]
    summary = {k: {"mean": round(float(np.mean([m[k] for m in repeats])), 4),
                   "sd_across_repeats": round(float(np.std([m[k] for m in repeats])), 4)} for k in keys}
    cv = {"protocol": f"StratifiedGroupKFold(5), grouped by subject, {args.cv_repeats} repeats; each fold trains a fresh model "
                      "and scaler on training subjects only",
          "summary": summary, "repeats": repeats,
          "majority_class_baseline_accuracy": round(float(max(np.bincount(y_all)) / len(y_all)), 4)}

    # ---------------- 3. Export ----------------
    model.save(out / "voice_model.keras")
    joblib.dump(scaler, out / "voice_scaler.joblib")
    (out / "voice_feature_columns.json").write_text(json.dumps(feature_cols, indent=2), encoding="utf-8")

    def sha(p: Path) -> str:
        return hashlib.sha256(p.read_bytes()).hexdigest()

    stats = {c: {"min": float(df[c].min()), "max": float(df[c].max()),
                 "mean": float(df[c].mean()), "std": float(df[c].std())} for c in feature_cols}
    meta = {
        "model_id": "stillwell-voice-mlp",
        "version": "1.0.0",
        "trained_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "architecture": "Input(22) > Dense(32,relu) > Dropout(0.3) > Dense(16,relu) > Dropout(0.3) > Dense(2,softmax)",
        "class_mapping": {"0": "comparison (healthy) training class", "1": "Parkinson's training class"},
        "dataset": {
            "source": source,
            "description": "Oxford/UCI Parkinson's voice dataset: sustained vowel /a/, 195 recordings, 32 subjects (24 with PD, 8 without)",
            "rows": int(len(df)), "subjects": int(subjects.nunique()),
            "class_counts": {"healthy": int((y_all == 0).sum()), "parkinson": int((y_all == 1).sum())},
            "note": "The original script pulled imkrkannan/parkinsons from Kaggle. If --csv was used, the UCI file was used; "
                    "its columns match the script (name, status, 22 acoustic features).",
        },
        "feature_count": len(feature_cols),
        "split_original_protocol": {"train": int(len(tr)), "val": int(len(va)), "test": int(len(te)), "seed": SEED, "stratified": True,
                                    "level": "row (recording) - NOT subject-level"},
        "metrics_original_protocol_test": orig,
        "metrics_subject_level_cv": cv,
        "feature_training_stats": stats,
        "library_versions": {"tensorflow": tf.__version__, "keras": tf.keras.__version__, "numpy": np.__version__,
                             "pandas": pd.__version__, "scikit-learn": sklearn.__version__},
        "sha256": {f: sha(out / f) for f in ("voice_model.keras", "voice_scaler.joblib", "voice_feature_columns.json")},
        "warnings": [
            "Original-protocol metrics are optimistic: recordings from the same person appear in both training and test data.",
            "Training audio came from a clinical setup; user recordings come from consumer devices, are lossy-compressed, and "
            "are measured by a re-implemented extractor whose nonlinear features are not proven equivalent to the training columns.",
            "This is a research model, not a diagnostic device.",
        ],
    }
    (out / "voice_model_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("Saved artifacts to", out.resolve())


if __name__ == "__main__":
    main()
