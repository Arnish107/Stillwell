"""External audio test, following PROTOCOL-EXTERNAL.md. Run with:  python -I external_eval.py
Reads the downloaded files as data only. Changes nothing outside results/ and figures/."""
import glob
import json
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

EXP = Path(__file__).resolve().parent
ROOT = EXP.parents[1]
sys.path[:0] = [str(ROOT), str(EXP)]

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, roc_curve
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from backend.fusion_core import FEATURE_COLS, best_window, load_recording, praat_features, prep

SEED, BOOT = 42, 4000
DATA, RES, FIG = EXP / "external-data", EXP / "results", EXP / "figures"
RULES = ["steadiest_0.2s", "middle_1s", "middle_80pct"]


def demographics():
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    z = zipfile.ZipFile(DATA / "raw" / "Demographics_age_sex.xlsx")
    strings = ["".join(t.text or "" for t in si.iter(ns + "t")) for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
    rows = []
    for r in ET.fromstring(z.read("xl/worksheets/sheet1.xml")).iter(ns + "row"):
        cells = [(c.get("t"), c.find(ns + "v")) for c in r.findall(ns + "c")]
        rows.append([strings[int(v.text)] if t == "s" else v.text for t, v in cells if v is not None])
    d = pd.DataFrame(rows[1:], columns=rows[0]).rename(columns={"Sample ID": "id"})
    d["Age"] = d.Age.astype(float)
    d["y"] = d.Label.map({"HC": 0, "PwPD": 1}).astype(int)
    return d.sort_values("id").reset_index(drop=True)


def segment(snd, rule):
    if rule == "steadiest_0.2s":
        return best_window(snd)[0]
    length = min(1.0, snd.duration) if rule == "middle_1s" else 0.8 * snd.duration
    start = (snd.duration - length) / 2
    return snd.extract_part(from_time=start, to_time=start + length)


def extract(d):
    files = {Path(f).stem: f for f in glob.glob(str(DATA / "audio" / "*" / "*.wav"))}
    feats = {r: [] for r in RULES}
    errors = {r: [] for r in RULES}
    with tempfile.TemporaryDirectory() as tmp:
        for i, sid in enumerate(d.id):
            mp3 = os.path.join(tmp, f"{i}.mp3")
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "wav", "-i", files[sid], "-b:a", "192k", mp3], check=True)
            snd = load_recording(mp3)
            for rule in RULES:
                try:
                    v = praat_features(segment(snd, rule))
                    row = [v[c] for c in FEATURE_COLS]
                    if not np.isfinite(row).all():
                        raise ValueError("non-finite measurement")
                except Exception as exc:
                    errors[rule].append({"id": sid, "reason": str(exc).splitlines()[0][:120]})
                    row = [np.nan] * len(FEATURE_COLS)
                feats[rule].append(row)
    return {r: np.array(v) for r, v in feats.items()}, errors


def interval(fn, n):
    rng = np.random.default_rng(SEED)
    values = []
    while len(values) < BOOT:
        v = fn(rng.integers(0, n, n))
        if v is not None:
            values.append(v)
    return [float(x) for x in np.percentile(values, [2.5, 97.5])]


def summary(y, p):
    ok = np.isfinite(p)
    y, p = y[ok], p[ok]
    pred = (p >= 0.5).astype(int)

    def measure(idx):
        yy, pp, s = y[idx], pred[idx], p[idx]
        if len(set(yy)) < 2:
            return None
        sens, spec = pp[yy == 1].mean(), 1 - pp[yy == 0].mean()
        return dict(roc_auc=roc_auc_score(yy, s), balanced_accuracy=(sens + spec) / 2, sensitivity=sens, specificity=spec)

    point = measure(np.arange(len(y)))
    out = {k: float(v) for k, v in point.items()}
    for k in point:
        out[k + "_ci95"] = interval(lambda i, k=k: None if (m := measure(i)) is None else m[k], len(y))
    out["n"], out["n_pd"] = int(len(y)), int(y.sum())
    out["confusion_tn_fp_fn_tp"] = [int(((y == a) & (pred == b)).sum()) for a in (0, 1) for b in (0, 1)]
    return out


def auc_difference(y, a, b):
    ok = np.isfinite(a) & np.isfinite(b)
    y, a, b = y[ok], a[ok], b[ok]

    def diff(i):
        return None if len(set(y[i])) < 2 else roc_auc_score(y[i], a[i]) - roc_auc_score(y[i], b[i])

    return {"difference": float(diff(np.arange(len(y)))), "ci95": interval(diff, len(y)), "n": int(len(y))}


def recipe():
    return make_pipeline(StandardScaler(), LogisticRegression(C=0.03, class_weight="balanced", max_iter=5000))


def cross_validated(X, y, idx, repeats=20):
    """Mean out-of-fold probability per recording, and the AUC of each repeat."""
    idx = idx[np.isfinite(X[idx]).all(1)]
    probs = np.zeros((repeats, len(idx)))
    for r in range(repeats):
        for tr, te in StratifiedKFold(5, shuffle=True, random_state=SEED + r).split(X[idx], y[idx]):
            probs[r, te] = recipe().fit(X[idx][tr], y[idx][tr]).predict_proba(X[idx][te])[:, 1]
    aucs = [roc_auc_score(y[idx], p) for p in probs]
    full = np.full(len(y), np.nan)
    full[idx] = probs.mean(0)
    return full, float(np.mean(aucs)), float(np.std(aucs))


def main():
    d = demographics()
    y = d.y.to_numpy()
    older = (d.Age >= 50).to_numpy()
    everyone = np.arange(len(d))
    feats, errors = extract(d)
    X = {r: np.where(np.isfinite(f), prep(np.nan_to_num(f, nan=1.0)), np.nan) for r, f in feats.items()}

    out = {"n": len(d), "n_pd": int(y.sum()), "n_aged_50_plus": int(older.sum()),
           "n_aged_50_plus_pd": int(y[older].sum()), "extraction_errors": errors}

    demo = np.c_[d.Age, d.Sex.eq("M").astype(float)]
    p_demo, auc, sd = cross_validated(demo, y, everyone)
    out["age_sex_only"] = {"cv_auc": auc, "cv_auc_sd": sd, "cv_auc_aged_50_plus": float(roc_auc_score(y[older], p_demo[older]))}

    scaler = joblib.load(ROOT / "models" / "voice_scaler.joblib")
    deployed = joblib.load(ROOT / "models" / "voice_logreg.joblib")
    svm = joblib.load(EXP / "models" / "voice_candidate.joblib")

    def score(model_fn, rule):
        p = np.full(len(y), np.nan)
        ok = np.isfinite(X[rule]).all(1)
        p[ok] = model_fn(X[rule][ok])
        return p

    current = lambda A: deployed.predict_proba(scaler.transform(A))[:, 1]
    P = {r: score(current, r) for r in RULES}
    out["A_deployed_app"] = {"all": summary(y, P[RULES[0]]), "aged_50_plus": summary(y[older], P[RULES[0]][older])}
    p_svm = score(lambda A: svm.probabilities(A)[:, 1], RULES[0])
    out["A_candidate_svm_information_only"] = {"all": summary(y, p_svm), "aged_50_plus": summary(y[older], p_svm[older])}
    out["B1_deployed_model_by_rule"] = {r: {"all": summary(y, P[r]), "aged_50_plus": summary(y[older], P[r][older])} for r in RULES}

    # Domain shift: how far app measurements sit from the training data, in training standard deviations
    train = pd.read_csv(ROOT / "data" / "parkinsons.data")
    Z_train = scaler.transform(prep(train[FEATURE_COLS].to_numpy()))
    shift = {}
    for r in RULES:
        Z = scaler.transform(X[r][np.isfinite(X[r]).all(1)])
        shift[r] = {"median_z": dict(zip(FEATURE_COLS, np.median(Z, 0).round(2).tolist())),
                    "share_recordings_with_a_value_beyond_3sd": float((np.abs(Z) > 3).any(1).mean())}
    out["domain_shift"] = shift
    out["training_share_with_a_value_beyond_3sd"] = float((np.abs(Z_train) > 3).any(1).mean())

    # B2: retrain on this audio; choose the window rule on development only
    dev, held = train_test_split(everyone, test_size=27, stratify=y, random_state=SEED)
    dev_scores = {}
    for r in RULES:
        _, auc, sd = cross_validated(X[r], y, dev)
        dev_scores[r] = {"cv_auc": auc, "cv_auc_sd": sd}
    chosen = max(RULES, key=lambda r: dev_scores[r]["cv_auc"])
    held_p = {}
    for r in {chosen, RULES[0]}:
        tr = dev[np.isfinite(X[r][dev]).all(1)]
        model = recipe().fit(X[r][tr], y[tr])
        p = np.full(len(y), np.nan)
        ok = held[np.isfinite(X[r][held]).all(1)]
        p[ok] = model.predict_proba(X[r][ok])[:, 1]
        held_p[r] = p
    B2 = {"development_n": len(dev), "held_out_n": len(held), "development": dev_scores, "chosen_rule": chosen,
          "held_out": {r: summary(y[held], held_p[r][held]) for r in held_p},
          "held_out_age_sex_only_auc": None}
    age_model = recipe().fit(demo[dev], y[dev])
    p_age = age_model.predict_proba(demo[held])[:, 1]
    B2["held_out_age_sex_only_auc"] = float(roc_auc_score(y[held], p_age))
    if chosen != RULES[0]:
        B2["chosen_minus_current"] = auc_difference(y[held], held_p[chosen][held], held_p[RULES[0]][held])
    out["B2_retrained_on_external_audio"] = B2

    (RES / "external_results.json").write_text(json.dumps(out, indent=2))
    table = d[["id", "Label", "Age", "Sex"]].copy()
    for r in RULES:
        table[f"deployed_p_{r}"] = P[r]
    table.to_csv(RES / "external_scores.csv", index=False)

    fig, ax = plt.subplots(figsize=(6.4, 5.4))
    styles = {RULES[0]: ("#1f6f78", "-", "App today: steadiest 0.2 s"), RULES[1]: ("#c46a2b", "--", "Middle 1 s"),
              RULES[2]: ("#6b5b95", "-.", "Middle 80%")}
    for r, (color, style, label) in styles.items():
        ok = np.isfinite(P[r])
        fpr, tpr, _ = roc_curve(y[ok], P[r][ok])
        ax.plot(fpr, tpr, style, color=color, label=f"{label} (AUC {roc_auc_score(y[ok], P[r][ok]):.2f})")
    ax.plot([0, 1], [0, 1], ":", color="gray", label="Guessing (0.50)")
    ax.set(xlabel="False positive rate", ylabel="True positive rate",
           title="Current voice model on 81 outside telephone recordings")
    ax.legend(loc="lower right", fontsize=9)
    fig.text(0.5, 0.005, "Groups differ in age (mean 67 vs 48 years). Research use only, not a diagnosis.", ha="center", fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    for ext in ("png", "svg"):
        fig.savefig(FIG / f"external-audio-roc.{ext}", dpi=200)

    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
