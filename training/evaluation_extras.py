"""Extra, reproducible analyses behind MODEL-EVALUATION.md. Reads the SAVED artifacts; trains nothing; writes reports/evaluation_extras.json.

    python training/evaluation_extras.py --csv data/parkinsons.data --wave-root <...>/YOLODatasetFull/YOLODatasetFull

  A. voice: the deployed C versus the C the notebook recorded (0.03), on the identical split
  B. wave: accuracy by ink colour (blue vs gray) on the independent test images
  C. wave: sensitivity to the bluish paper tint of the training pictures (paper neutralised to white; informational only, never applied in the app)
  D. wave: page-margin experiment with the deployed model (full A4 page squashed vs trimmed to the drawing)
  E. wave: how much a classifier that sees only colour/brightness numbers (no shape) can tell the classes apart
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from backend.fusion_core import FEATURE_COLS, FusionModels, IMG, load, prep  # noqa: E402
from backend.image_processing import crop_to_drawing  # noqa: E402
from training.train_fusion import metrics  # noqa: E402

SEED = 42


def ink_stats(p):
    a = np.asarray(Image.open(p).convert("RGB").resize((128, 128)), dtype=np.float32)
    g = a.mean(axis=2); ink = g < np.percentile(g, 90) - 40
    paper = a[~ink].mean(axis=0) if (~ink).any() else a.reshape(-1, 3).mean(axis=0)
    inkc = a[ink].mean(axis=0) if ink.sum() > 20 else paper
    return dict(ink_BminusR=float(inkc[2] - inkc[0]), paper_BminusR=float(paper[2] - paper[0]), paper_L=float(paper.mean()), ink_L=float(inkc.mean()))


def neutralise_paper(img: Image.Image) -> Image.Image:
    """Scale each channel so the paper (bright-pixel median) becomes white. Informational experiment only."""
    a = np.asarray(img.convert("RGB"), dtype=np.float32)
    lum = a.mean(axis=2); bright = a[lum >= np.percentile(lum, 70)]
    paper = np.median(bright, axis=0)
    return Image.fromarray(np.clip(a * (255.0 / np.maximum(paper, 1)), 0, 255).astype(np.uint8))


def to_page(im: Image.Image, frac: float, rng, white=False):
    W, H = 1654, 2339
    a = np.asarray(im.convert("RGB")); paper = (255, 255, 255) if white else tuple(int(v) for v in np.median(a.reshape(-1, 3), axis=0))
    page = Image.new("RGB", (W, H), paper); s = int(W * frac)
    page.paste(im.resize((s, s), Image.Resampling.BILINEAR), (int((W - s) / 2 + rng.integers(-60, 60)), int((H - s) / 2 + rng.integers(-150, 150))))
    return page


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="data/parkinsons.data")
    ap.add_argument("--wave-root", required=True)
    ap.add_argument("--models", default="models")
    ap.add_argument("--out", default="reports/evaluation_extras.json")
    a = ap.parse_args()
    m = FusionModels(Path(a.models)); m.load()
    out = {}

    # ---- A. voice C comparison on the identical split
    df = pd.read_csv(a.csv); df.columns = df.columns.str.strip()
    df = df[["name"] + FEATURE_COLS + ["status"]].dropna().reset_index(drop=True); df["subject"] = df["name"].str.rsplit("_", n=1).str[0]
    split_rng = np.random.default_rng(SEED); subj = df.groupby("subject")["status"].first(); parts = {"train": [], "val": [], "test": []}
    for lab in (0, 1):
        ids = split_rng.permutation(subj[subj == lab].index.to_numpy()); n_te = max(1, round(0.20 * len(ids))); n_va = max(1, round(0.10 * len(ids)))
        parts["test"] += list(ids[:n_te]); parts["val"] += list(ids[n_te:n_te + n_va]); parts["train"] += list(ids[n_te + n_va:])
    rows = lambda n: (lambda d: (prep(d[FEATURE_COLS].to_numpy()), d["status"].to_numpy("int32")))(df[df.subject.isin(parts[n])])
    Xtr, ytr = rows("train"); Xte, yte = rows("test")
    sc = StandardScaler().fit(Xtr)
    out["voice_C_comparison"] = {}
    for C in (0.01, 0.03):
        lr = LogisticRegression(C=C, class_weight="balanced", max_iter=2000).fit(sc.transform(Xtr), ytr)
        out["voice_C_comparison"][str(C)] = metrics(yte, lr.predict_proba(sc.transform(Xte)).argmax(1))
    out["voice_C_comparison"]["note"] = "C=0.01 is selected in this environment; C=0.03 is what the notebook's recorded run selected (different scikit-learn fold assignment). Both are nearly tied in cross-validation."

    # ---- wave test images
    rowsw = []
    for sp in ("train", "val"):
        for p in sorted((Path(a.wave_root) / "images" / sp).iterdir()):
            lab = Path(a.wave_root) / "labels" / sp / f"{p.stem}.txt"
            if lab.exists():
                c = int(lab.read_text().split()[0])
                if c in (1, 3): rowsw.append((str(p), int(c == 3)))
    wdf = pd.DataFrame(rowsw, columns=["fp", "y"]); yw = wdf.y.to_numpy()
    idx = np.arange(len(yw))
    _, i_tmp, _, y_tmp = train_test_split(idx, yw, test_size=0.20, random_state=SEED, stratify=yw)
    _, i_te, _, _ = train_test_split(i_tmp, y_tmp, test_size=0.50, random_state=SEED, stratify=y_tmp)
    te = wdf.iloc[i_te].reset_index(drop=True)
    stats = pd.DataFrame([ink_stats(p) for p in wdf.fp]); stats["y"] = yw
    tes = stats.iloc[i_te].reset_index(drop=True)
    pred = lambda imgs: np.array([int(np.argmax(m.wave_model(np.stack([load_pil(i)]), training=False))) for i in imgs])

    def load_pil(img):  # the notebook's load() applied to an in-memory image (same ops, same order)
        import tensorflow as tf
        t = tf.convert_to_tensor(np.asarray(img.convert("RGB"), dtype=np.uint8))
        return tf.keras.applications.mobilenet_v2.preprocess_input(tf.image.resize(t, IMG)).numpy()

    imgs = [Image.open(p).convert("RGB") for p in te.fp]
    base = pred(imgs); y = te.y.to_numpy()
    out["wave_baseline_test"] = metrics(y, base)

    # ---- B. by ink colour
    blue = (tes.ink_BminusR > 25).to_numpy()
    out["wave_by_ink_colour"] = {"blue_ink_images": metrics(y[blue], base[blue]), "gray_pencil_images": metrics(y[~blue], base[~blue]),
                                 "share_blue_by_class_in_all_images": {"healthy": round(float((stats[stats.y == 0].ink_BminusR > 25).mean()), 3), "parkinson": round(float((stats[stats.y == 1].ink_BminusR > 25).mean()), 3)}}

    # ---- C. paper-tint sensitivity (blue-ink images only): neutralise the bluish paper to white
    bi = np.flatnonzero(blue)
    neut = pred([neutralise_paper(imgs[i]) for i in bi])
    out["wave_paper_tint_sensitivity_blue_images"] = {
        "n_blue_test_images": int(len(bi)), "as_trained": metrics(y[bi], base[bi]), "paper_neutralised_to_white": metrics(y[bi], neut),
        "share_predictions_changed": round(float((neut != base[bi]).mean()), 3),
        "predicted_parkinson_share_before_after": [round(float(base[bi].mean()), 3), round(float(neut.mean()), 3)],
        "note": "Training pictures of blue ink sit on a bluish background. Users are asked for blue on WHITE paper, so this approximates that shift. It does not use real photographs of blue on white."}

    # ---- D. margin experiment (full A4 page squashed vs trimmed), pages in the picture's own paper tone and pages on pure white
    rng = np.random.default_rng(1); res = {}
    for white in (False, True):
        for frac in (0.4, 0.6):
            pages = [to_page(i, frac, rng, white) for i in imgs]
            whole = pred(pages); trimmed = pred([crop_to_drawing(p)[0] for p in pages])
            res[f"{'white_page' if white else 'own_paper_tone'}_drawing_{int(frac * 100)}pct_of_width"] = {"whole_page_squashed_accuracy": metrics(y, whole)["accuracy"], "trimmed_to_drawing_accuracy": metrics(y, trimmed)["accuracy"]}
    out["wave_page_margin_experiment"] = {"n": int(len(y)), "as_trained_accuracy": out["wave_baseline_test"]["accuracy"], **res}

    # ---- E. colour-only baseline
    X = stats[["ink_BminusR", "paper_BminusR", "paper_L", "ink_L"]].to_numpy()
    acc = cross_val_score(LogisticRegression(max_iter=2000), (X - X.mean(0)) / X.std(0), yw, cv=StratifiedKFold(5, shuffle=True, random_state=0)).mean()
    out["wave_colour_only_baseline"] = {"five_fold_accuracy": round(float(acc), 3), "chance": 0.5, "note": "A classifier that sees four colour/brightness numbers and no shape at all."}

    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps({k: (v if k in ("wave_colour_only_baseline",) else "ok") for k, v in out.items()}, indent=1))
    for k in ("voice_C_comparison",):
        print({c: (out[k][c]["accuracy"], out[k][c]["balanced_accuracy"]) for c in ("0.01", "0.03")})
    print("by ink colour:", {k: (v["n"], v["accuracy"]) for k, v in out["wave_by_ink_colour"].items() if isinstance(v, dict) and "n" in v})
    t = out["wave_paper_tint_sensitivity_blue_images"]; print("tint:", t["n_blue_test_images"], t["as_trained"]["accuracy"], "->", t["paper_neutralised_to_white"]["accuracy"], "changed", t["share_predictions_changed"], t["predicted_parkinson_share_before_after"])
    print("margin:", {k: v for k, v in out["wave_page_margin_experiment"].items() if k != "n"})


if __name__ == "__main__":
    main()
