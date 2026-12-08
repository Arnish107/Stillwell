"""Train once, offline: the logistic-regression voice model, the MobileNetV2 wave model, and the weighted late fusion.

Reproduces `parkinson-s-fusion (8).ipynb` cell by cell (cells 0-8; cell 7 is the validation search for the fusion weight), then exports every artifact the app needs and writes the
evaluation to models/model_metadata.json. The app never runs this file.

    python training/train_fusion.py --csv data/parkinsons.data --wave-root <...>/YOLODatasetFull/YOLODatasetFull
    # or let it download both datasets with YOUR credentials in KAGGLE_USERNAME / KAGGLE_KEY:
    python training/train_fusion.py --kaggle

Documented deviations from the notebook (nothing else differs):
  1. PREPROCESSING LEAKAGE FIX. The notebook fits the StandardScaler on all training rows and THEN cross-validates on the
     scaled rows, so each held-out fold influenced the scaling it was judged under. Here C is selected with a Pipeline
     (StandardScaler -> LogisticRegression) so the scaler is fitted inside every training fold. The log transform is
     stateless and cannot leak. Both selections are reported. The final scaler is fitted on the full training split exactly
     as in the notebook.
  2. The wave split is done on indices so file paths are kept for the near-duplicate audit. It uses the same
     train_test_split arguments, so it yields the same partition as splitting the arrays.
  3. Fusion pairing uses one seeded generator consumed in the notebook's order (validation pairs, then test pairs).
  4. Extra reporting: sensitivity, specificity, precision, F1, balanced accuracy, confusion matrices, Wilson intervals,
     a leave-people-out voice cross-validation, a wave near-duplicate audit, and a post-hoc fusion-weight table.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import random
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
import tensorflow as tf
from PIL import Image
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix
from sklearn.model_selection import StratifiedGroupKFold, cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from tensorflow.keras import callbacks, layers, models

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from backend.fusion_core import CLIP_SECONDS, FEATURE_COLS, IMG, ODD_Z, load, prep  # noqa: E402

SEED = 42
C_GRID = (0.01, 0.03, 0.1, 0.3, 1, 3)
NAMES = ["healthy", "parkinson"]


def set_seed():
    random.seed(SEED); np.random.seed(SEED); tf.random.set_seed(SEED)


def metrics(y, pred) -> dict:
    y, pred = np.asarray(y), np.asarray(pred)
    tn, fp, fn, tp = (int(v) for v in confusion_matrix(y, pred, labels=[0, 1]).ravel())
    n = tn + fp + fn + tp
    prec = tp / (tp + fp) if tp + fp else 0.0
    sens = tp / (tp + fn) if tp + fn else 0.0
    spec = tn / (tn + fp) if tn + fp else 0.0
    f1 = 2 * prec * sens / (prec + sens) if prec + sens else 0.0
    z = 1.96; p = (tp + tn) / n
    lo = (p + z * z / (2 * n) - z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / (1 + z * z / n)
    hi = (p + z * z / (2 * n) + z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / (1 + z * z / n)
    r = lambda v: round(float(v), 4)
    return {"n": n, "accuracy": r(p), "accuracy_95ci_wilson": [r(lo), r(hi)], "sensitivity": r(sens), "specificity": r(spec),
            "precision": r(prec), "f1": r(f1), "balanced_accuracy": r((sens + spec) / 2),
            "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp, "note": "rows=true [healthy, parkinson], cols=predicted"},
            "class_counts": {"healthy": tn + fp, "parkinson": fn + tp},
            "majority_class_baseline_accuracy": r(max(tn + fp, fn + tp) / n)}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="data/parkinsons.data")
    ap.add_argument("--wave-root")
    ap.add_argument("--kaggle", action="store_true")
    ap.add_argument("--out", default="models")
    ap.add_argument("--epochs", type=int, default=25)
    ap.add_argument("--C", type=float, default=None,
                    help="deploy this regularisation strength instead of the cross-validation winner (the CV selection is still run and reported)")
    ap.add_argument("--reuse-wave", action="store_true",
                    help="do not retrain the drawing model: load models/wave_model.keras and re-evaluate it (its result does not depend on C)")
    a = ap.parse_args()
    set_seed()
    rng = np.random.default_rng(SEED)

    if a.kaggle:
        import kagglehub
        if not (os.environ.get("KAGGLE_USERNAME") and (os.environ.get("KAGGLE_KEY") or os.environ.get("KAGGLE_API_TOKEN"))):
            sys.exit("Set KAGGLE_USERNAME and KAGGLE_KEY in the environment first (never hard-code them).")
        vdir = Path(kagglehub.dataset_download("imkrkannan/parkinsons"))
        csv_path = next(vdir.rglob("*.csv"))
        wave_root = Path(kagglehub.dataset_download("cornelioac/parkinson-yolo-dataset")) / "YOLODatasetFull" / "YOLODatasetFull"
        sources = {"voice": "kaggle:imkrkannan/parkinsons", "wave": "kaggle:cornelioac/parkinson-yolo-dataset"}
    else:
        csv_path, wave_root = Path(a.csv), Path(a.wave_root or "")
        if not wave_root.is_dir():
            sys.exit("Pass --wave-root (the YOLODatasetFull/YOLODatasetFull folder) or use --kaggle")
        sources = {"voice": f"file:{csv_path.name} (UCI copy of the same dataset)", "wave": "local:YOLODatasetFull/YOLODatasetFull"}
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)

    # ================= VOICE (notebook cells 1-2) =================
    df = pd.read_csv(csv_path); df.columns = df.columns.str.strip()
    miss = [c for c in ["name", "status"] + FEATURE_COLS if c not in df.columns]
    if miss:
        sys.exit(f"Dataset is missing expected columns: {miss}")
    df = df[["name"] + FEATURE_COLS + ["status"]].dropna().reset_index(drop=True)
    df["subject"] = df["name"].str.rsplit("_", n=1).str[0]            # phon_R01_S01_3 -> phon_R01_S01

    split_rng = np.random.default_rng(SEED)
    subj = df.groupby("subject")["status"].first()
    parts = {"train": [], "val": [], "test": []}
    for lab in (0, 1):                                                  # people are split per class: ~70 / 10 / 20
        ids = split_rng.permutation(subj[subj == lab].index.to_numpy())
        n_te = max(1, round(0.20 * len(ids))); n_va = max(1, round(0.10 * len(ids)))
        parts["test"] += list(ids[:n_te]); parts["val"] += list(ids[n_te:n_te + n_va]); parts["train"] += list(ids[n_te + n_va:])
    assert not (set(parts["train"]) & set(parts["test"])) and not (set(parts["train"]) & set(parts["val"])) and not (set(parts["val"]) & set(parts["test"]))

    def rows(name):
        d = df[df["subject"].isin(parts[name])]
        return prep(d[FEATURE_COLS].to_numpy()), d["status"].to_numpy("int32"), d["subject"].to_numpy()

    Xr_tr, yv_tr, g_tr = rows("train"); Xr_va, yv_va, _ = rows("val"); Xr_te, yv_te, _ = rows("test")
    scaler = StandardScaler().fit(Xr_tr)                                # as the notebook: fitted on the training split
    Xv_tr, Xv_va, Xv_te = (scaler.transform(x) for x in (Xr_tr, Xr_va, Xr_te))

    def counts(name):
        d = df[df["subject"].isin(parts[name])]
        return {"recordings": int(len(d)), "people": int(d["subject"].nunique()),
                "healthy_recordings": int((d.status == 0).sum()), "parkinson_recordings": int((d.status == 1).sum()),
                "healthy_people": int(d.groupby("subject").status.first().eq(0).sum()), "parkinson_people": int(d.groupby("subject").status.first().eq(1).sum())}
    vsplit = {k: counts(k) for k in ("train", "val", "test")}
    print("voice split:", json.dumps(vsplit))

    cv = StratifiedGroupKFold(n_splits=4, shuffle=True, random_state=SEED)
    import warnings; warnings.filterwarnings("ignore", message="y_pred contains classes not in y_true")
    # (a) the notebook's selection: scaler fitted on the whole training split before CV (preprocessing leakage)
    cv_notebook = {C: float(cross_val_score(LogisticRegression(C=C, class_weight="balanced", max_iter=2000), Xv_tr, yv_tr,
                                             groups=g_tr, cv=cv, scoring="balanced_accuracy").mean()) for C in C_GRID}
    # (b) corrected: scaler fitted inside every training fold
    cv_fixed = {C: float(cross_val_score(make_pipeline(StandardScaler(), LogisticRegression(C=C, class_weight="balanced", max_iter=2000)),
                                          Xr_tr, yv_tr, groups=g_tr, cv=cv, scoring="balanced_accuracy").mean()) for C in C_GRID}
    C_notebook, best_C = max(cv_notebook, key=cv_notebook.get), max(cv_fixed, key=cv_fixed.get)
    print("CV balanced acc (notebook, leaky):", {k: round(v, 3) for k, v in cv_notebook.items()}, "-> C =", C_notebook)
    print("CV balanced acc (scaler inside folds):", {k: round(v, 3) for k, v in cv_fixed.items()}, "-> C =", best_C)

    C_final = best_C if a.C is None else a.C
    if C_final not in cv_fixed:
        sys.exit(f"--C must be one of the cross-validated values {list(C_GRID)}")
    if a.C is not None and a.C != best_C:
        print(f"NOTE: deploying C = {C_final} by the project owner's decision; cross-validation preferred C = {best_C} "
              f"({cv_fixed[best_C]:.4f} vs {cv_fixed[C_final]:.4f}, nearly tied). C = {C_final} is the value the notebook's recorded run selected.")
    voice_model = LogisticRegression(C=C_final, class_weight="balanced", max_iter=2000).fit(Xv_tr, yv_tr)
    voice_predict = voice_model.predict_proba
    v_test = metrics(yv_te, voice_predict(Xv_te).argmax(1)); v_val = metrics(yv_va, voice_predict(Xv_va).argmax(1))
    cv_model = LogisticRegression(C=best_C, class_weight="balanced", max_iter=2000).fit(Xv_tr, yv_tr)
    v_test_cv_selected_C = metrics(yv_te, cv_model.predict_proba(Xv_te).argmax(1))
    print("voice test (deployed C=%s):" % C_final, json.dumps({k: v_test[k] for k in ("n", "accuracy", "sensitivity", "specificity", "balanced_accuracy")}),
          "| with the CV-selected C=%s:" % best_C, v_test_cv_selected_C["accuracy"], v_test_cv_selected_C["balanced_accuracy"])

    # supplementary: leave-people-out CV over ALL 32 people (the 7-person test set is very small)
    allX, ally, allg = prep(df[FEATURE_COLS].to_numpy()), df["status"].to_numpy("int32"), df["subject"].to_numpy()
    reps = []
    for r in range(5):
        yt, yp = [], []
        for tr, te in StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED + r).split(allX, ally, allg):
            m = make_pipeline(StandardScaler(), LogisticRegression(C=C_final, class_weight="balanced", max_iter=2000)).fit(allX[tr], ally[tr])
            yt += ally[te].tolist(); yp += m.predict(allX[te]).tolist()
        reps.append(metrics(yt, yp))
    keys = ("accuracy", "sensitivity", "specificity", "precision", "f1", "balanced_accuracy")
    voice_lpo = {"protocol": "StratifiedGroupKFold(5) over all 32 people, 5 repeats, scaler fitted inside each fold, C fixed to the selected value",
                 "mean": {k: round(float(np.mean([m[k] for m in reps])), 4) for k in keys},
                 "sd_across_repeats": {k: round(float(np.std([m[k] for m in reps])), 4) for k in keys}}
    print("leave-people-out CV:", json.dumps(voice_lpo["mean"]))

    # ================= WAVE (notebook cells 3-5) =================
    rowsw = []
    for sp in ("train", "val"):
        for p in sorted((wave_root / "images" / sp).iterdir()):
            lab = wave_root / "labels" / sp / f"{p.stem}.txt"
            if lab.exists():
                rowsw.append({"filepath": str(p), "class_id": int(lab.read_text().split()[0])})
    wdf = pd.DataFrame(rowsw)
    wdf = wdf[wdf["class_id"].isin([1, 3])].copy().reset_index(drop=True)
    wdf["label"] = (wdf["class_id"] == 3).astype("int32")
    print("wave images:", len(wdf), wdf.label.value_counts().to_dict())
    Xw = np.array([load(f) for f in wdf["filepath"]])
    yw = wdf["label"].to_numpy("int32")
    idx = np.arange(len(yw))
    i_tr, i_tmp, _, y_tmp = train_test_split(idx, yw, test_size=0.20, random_state=SEED, stratify=yw)
    i_va, i_te, _, _ = train_test_split(i_tmp, y_tmp, test_size=0.50, random_state=SEED, stratify=y_tmp)
    Xw_tr, Xw_va, Xw_te, yw_tr, yw_va, yw_te = Xw[i_tr], Xw[i_va], Xw[i_te], yw[i_tr], yw[i_va], yw[i_te]
    wsplit = {k: {"images": int(len(i)), "healthy": int((yw[i] == 0).sum()), "parkinson": int((yw[i] == 1).sum())}
              for k, i in (("train", i_tr), ("val", i_va), ("test", i_te))}
    print("wave split:", json.dumps(wsplit))

    if a.reuse_wave:
        # the drawing model does not depend on C: keep the already-trained one (and its recorded epoch count), re-evaluate it
        import keras
        wave_model = keras.models.load_model(out / "wave_model.keras", compile=False)
        old_meta = json.loads((out / "model_metadata.json").read_text(encoding="utf-8"))
        wave_epochs = old_meta["wave"]["epochs_run"]
        print("reusing the trained drawing model from", out / "wave_model.keras", "(not retrained)")
    else:
        set_seed()
        base = tf.keras.applications.MobileNetV2(input_shape=(*IMG, 3), include_top=False, weights="imagenet")
        base.trainable = False
        wave_model = models.Sequential([base, layers.GlobalAveragePooling2D(), layers.Dropout(0.3), layers.Dense(2, activation="softmax")])
        wave_model.compile("adam", "sparse_categorical_crossentropy", metrics=["accuracy"])
        hist = wave_model.fit(Xw_tr, yw_tr, validation_data=(Xw_va, yw_va), epochs=a.epochs, batch_size=32, verbose=0,
                              callbacks=[callbacks.EarlyStopping(monitor="val_loss", patience=10, restore_best_weights=True)])
        wave_epochs = len(hist.history["loss"])
    pw_va, pw_te = wave_model.predict(Xw_va, verbose=0), wave_model.predict(Xw_te, verbose=0)
    w_test = metrics(yw_te, pw_te.argmax(1)); w_val = metrics(yw_va, pw_va.argmax(1))
    print("wave test:", json.dumps({k: w_test[k] for k in ("n", "accuracy", "sensitivity", "specificity")}), "epochs", wave_epochs)

    # near-duplicate audit between the wave train and test images (pixel level)
    def vec(p):
        return (1.0 - np.asarray(Image.open(p).convert("L").resize((64, 64), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0).ravel()
    T = np.stack([vec(wdf.filepath[i]) for i in i_tr]); E = np.stack([vec(wdf.filepath[i]) for i in i_te])
    dmin = np.array([np.abs(T - e).mean(axis=1).min() for e in E])
    pred_te = pw_te.argmax(1)
    twin, novel = dmin < 0.005, dmin >= 0.02
    wave_audit = {"method": "mean absolute difference of 64x64 grayscale pixels to the nearest TRAINING image (different drawings are typically 0.014-0.042 apart)",
                  "fraction_of_test_with_near_identical_training_image": round(float(twin.mean()), 3), "threshold": 0.005,
                  "with_near_identical_training_image": metrics(yw_te[twin], pred_te[twin]) if twin.any() else None,
                  "without_near_twin_in_training": metrics(yw_te[novel], pred_te[novel]) if novel.any() else None,
                  "note": "The dataset has no person identifiers, so a person-level wave split is impossible."}
    print("wave near-duplicate share:", wave_audit["fraction_of_test_with_near_identical_training_image"],
          "| accuracy without twin:", wave_audit["without_near_twin_in_training"]["accuracy"] if novel.any() else None)

    # ================= FUSION (notebook cells 6-8) =================
    pv_va, pv_te = voice_predict(Xv_va), voice_predict(Xv_te)

    def make_pairs(pv, yv_, pw, yw_, n_rounds):
        V, W, Y = [], [], []
        for _ in range(n_rounds):
            for i, lab in enumerate(yv_):
                j = rng.choice(np.where(yw_ == lab)[0])
                V.append(pv[i]); W.append(pw[j]); Y.append(lab)
        return np.array(V), np.array(W), np.array(Y)

    def fused_acc(V, W, Y, w_):                                              # notebook cell 6
        return accuracy_score(Y, (w_ * V + (1 - w_) * W).argmax(axis=1))

    Vv, Wv, Yv_ = make_pairs(pv_va, yv_va, pw_va, yw_va, n_rounds=200)   # validation pairs, generated first (the notebook's rng order)
    # Notebook 8, cell 7, exactly:  weights = np.linspace(0, 1, 21); best_w = weights[int(np.argmax([fused_acc(Vv, Wv, Yv_, w) for w in weights]))]
    weights = np.linspace(0, 1, 21)
    val_acc = [fused_acc(Vv, Wv, Yv_, w_) for w_ in weights]
    best_w = weights[int(np.argmax(val_acc))]                           # np.argmax returns the FIRST maximum, so ties go to the smaller voice weight
    tied_best = [round(float(x), 2) for x, a_ in zip(weights, val_acc) if a_ == max(val_acc)]
    w = round(float(best_w), 10)                                        # only removes floating-point dust such as 0.35000000000000003
    print("Voice weight chosen on validation:", round(w, 2), "| tied best weights:", tied_best, "| validation accuracy at the choice: %.4f" % max(val_acc))
    Vt, Wt, Yt = make_pairs(pv_te, yv_te, pw_te, yw_te, n_rounds=200)
    fused_pred = (w * Vt + (1 - w) * Wt).argmax(1)
    fm, vm, wm = metrics(Yt, fused_pred), metrics(Yt, Vt.argmax(1)), metrics(Yt, Wt.argmax(1))
    best_single = max(vm["accuracy"], wm["accuracy"])
    fusion_eval = {
        "evaluation_type": "SIMULATED pairing: each test recording is paired with a random test drawing of the SAME class, 200 rounds. Voice and drawing come from different people.",
        "pairs": int(len(Yt)), "unique_voice_recordings": int(len(yv_te)), "unique_voice_people": vsplit["test"]["people"],
        "unique_drawings": int(len(yw_te)),
        "warning": "The pairs are not independent: they reuse the same recordings and drawings many times. They are NOT 200x more participants or trials. The independent sample sizes are the unique counts above.",
        "weights": {"voice": w, "wave": round(1 - w, 10),
                    "how_chosen": "notebook 8 grid search: 21 voice weights from 0 to 1 in steps of 0.05, scored by accuracy on the %d SIMULATED validation pairs (%d recordings from %d people, 200 random same-class pairings each); the first weight with the highest accuracy is kept" % (len(Yv_), len(yv_va), vsplit["val"]["people"]),
                    "validation_accuracy_by_weight": {f"{x:.2f}": round(float(a_), 4) for x, a_ in zip(weights, val_acc)}, "tied_best_weights": tied_best,
                    "modality_excluded": "voice" if w == 0 else ("drawing" if w == 1 else None)},
        "voice_on_paired_test": vm, "wave_on_paired_test": wm, "fused_on_paired_test": fm,
        "difference_vs_best_single_percentage_points": round(100 * (fm["accuracy"] - best_single), 2),
        "validation_pairs": int(len(Yv_)), "validation_unique_recordings": int(len(yv_va)), "validation_unique_people": vsplit["val"]["people"],
        "test_accuracy_by_weight_NOT_USED_FOR_SELECTION": {f"{x:.2f}": round(float(accuracy_score(Yt, (x * Vt + (1 - x) * Wt).argmax(1))), 4) for x in np.linspace(0, 1, 11)},
    }
    print("paired test: voice %.4f wave %.4f fused %.4f diff %+.2f pp" % (vm["accuracy"], wm["accuracy"], fm["accuracy"], fusion_eval["difference_vs_best_single_percentage_points"]))

    # ================= EXPORT =================
    joblib.dump(voice_model, out / "voice_logreg.joblib")
    joblib.dump(scaler, out / "voice_scaler.joblib")
    (out / "voice_feature_columns.json").write_text(json.dumps(FEATURE_COLS, indent=2), encoding="utf-8")
    if not a.reuse_wave:
        wave_model.save(out / "wave_model.keras")
    (out / "fusion_config.json").write_text(json.dumps({"voice_weight": w, "wave_weight": round(1 - w, 10), "method": "weighted late fusion: fused = w*P_voice + (1-w)*P_wave",
                                                        "how_chosen": fusion_eval["weights"]["how_chosen"], "validation_accuracy_by_weight": fusion_eval["weights"]["validation_accuracy_by_weight"],
                                                        "tied_best_weights": tied_best, "modality_excluded": fusion_eval["weights"]["modality_excluded"],
                                                        "source": "parkinson-s-fusion (8).ipynb, cell 7"}, indent=2), encoding="utf-8")
    (out / "preprocessing_config.json").write_text(json.dumps({
        "voice": {"features": FEATURE_COLS, "transform": "natural log of the first 12 features after clipping at 1e-8; HNR (last) stays raw; then StandardScaler",
                  "audio": "FFmpeg decode to mono float32 at 44.1 kHz; best_window() slides a 0.2 s window in 0.01 s steps, keeps windows that are >=95% voiced, and picks the lowest MDVP:Shimmer/0.02 + MDVP:Jitter(%)/0.004",
                  "clip_seconds": CLIP_SECONDS, "window_step_seconds": 0.01, "pitch_floor": 75, "pitch_ceiling": 500, "odd_feature_abs_z_threshold": ODD_Z},
        "wave": {"decode": "tf.image.decode_image(channels=3)", "resize": "tf.image.resize to 224x224 (bilinear), once, inside load()", "scaling": "mobilenet_v2.preprocess_input (-1..1)"},
    }, indent=2), encoding="utf-8")

    meta = {
        "model_id": "stillwell-fusion", "version": "3.0.0", "trained_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "source_notebook": "parkinson-s-fusion (8).ipynb",
        "data_sources": sources,
        "voice": {"model": f"LogisticRegression(C={C_final}, class_weight='balanced', max_iter=2000) on 13 log-scaled, standardised features",
                  "deployed_C": C_final,
                  "C_note": ("C was set to %s by the project owner's decision (the value the notebook's recorded run selected); cross-validation in this environment preferred %s; the two scores are nearly tied (%.4f vs %.4f)." % (C_final, best_C, cv_fixed[C_final], cv_fixed[best_C]))
                            if C_final != best_C else "C is the cross-validation winner.",
                  "features": FEATURE_COLS, "recordings": int(len(df)), "people": int(subj.shape[0]), "split": vsplit,
                  "class_counts_recordings": {"healthy": int((df.status == 0).sum()), "parkinson": int((df.status == 1).sum())},
                  "class_counts_people": {"healthy": int((subj == 0).sum()), "parkinson": int((subj == 1).sum())},
                  "cv": {"folds": "StratifiedGroupKFold(4) grouped by person, on the training people only", "scoring": "balanced_accuracy",
                         "notebook_selection_scaler_outside_folds": {str(k): round(v, 4) for k, v in cv_notebook.items()}, "notebook_selected_C": C_notebook,
                         "corrected_selection_scaler_inside_folds": {str(k): round(v, 4) for k, v in cv_fixed.items()}, "corrected_selected_C": best_C},
                  "validation": v_val, "test": v_test, "test_with_cv_selected_C": {"C": best_C, **v_test_cv_selected_C}, "leave_people_out_cv_all_people": voice_lpo,
                  "coefficients_standardised": {c: round(float(x), 4) for c, x in zip(FEATURE_COLS, voice_model.coef_[0])}, "intercept": round(float(voice_model.intercept_[0]), 4)},
        "wave": {"model": "MobileNetV2 (ImageNet, frozen) > GlobalAveragePooling2D > Dropout(0.3) > Dense(2, softmax)", "images": int(len(wdf)),
                 "class_counts": {"healthy": int((yw == 0).sum()), "parkinson": int((yw == 1).sum())}, "split": wsplit,
                 "epochs_run": wave_epochs, "reused_from_earlier_training_run": bool(a.reuse_wave), "validation": w_val, "test": w_test, "near_duplicate_audit": wave_audit},
        "fusion_evaluation": fusion_eval,
        "preprocessing_leakage_review": {
            "finding": "The notebook fitted StandardScaler on the whole training split before cross-validating, so held-out CV folds influenced the scaling they were judged under.",
            "correction": "C is now selected with a Pipeline whose scaler is fitted inside each fold. The log transform is stateless. The final scaler is still fitted on the full training split.",
            "effect": {"notebook_C": C_notebook, "corrected_C": best_C, "same_C": C_notebook == best_C, "deployed_C": C_final}},
        "limitations": [
            "Voice and drawing come from different people; fusion was evaluated by random same-class pairing, not on paired measurements from the same individuals.",
            "Voice test set: %d people. Estimates are very uncertain." % vsplit["test"]["people"],
            "best_window() keeps the window with the lowest jitter and shimmer, which can suppress irregularity the project is trying to measure.",
            "The analysed clip is %.1f s long; training measurements came from MDVP over longer recordings." % CLIP_SECONDS,
            "Wave dataset has no person ids; near-identical drawings appear in both train and test.",
            "The fusion weight was chosen on simulated validation pairs built from only %d validation people / %d recordings, so it is a weak estimate (plateau of tied weights: %s)." % (vsplit["val"]["people"], len(yv_va), tied_best),
            "Research prototype; not a diagnostic device."],
        "library_versions": {"tensorflow": tf.__version__, "keras": tf.keras.__version__, "numpy": np.__version__, "pandas": pd.__version__, "scikit-learn": sklearn.__version__},
        "sha256": {f: sha(out / f) for f in ("voice_logreg.joblib", "voice_scaler.joblib", "voice_feature_columns.json", "wave_model.keras", "fusion_config.json", "preprocessing_config.json")},
    }
    (out / "model_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("saved to", out.resolve())


if __name__ == "__main__":
    main()

