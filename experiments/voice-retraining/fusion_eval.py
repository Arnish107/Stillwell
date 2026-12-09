"""Fusion weight re-evaluation with SIMULATED class-matched pairs. Drawing model is the deployed one (not retrained)."""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from sklearn.base import clone
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold, train_test_split

from candidates import SEED, Calibrated

WEIGHTS = np.linspace(0, 1, 21)


def drawing_predictions(root, exp):
    cache = exp / "results" / "drawing_predictions.npz"
    if cache.exists():
        return np.load(cache)
    import keras
    import pandas as pd
    from backend.fusion_core import load
    wave_root = Path.home() / ".cache/kagglehub/datasets/cornelioac/parkinson-yolo-dataset/versions/5/YOLODatasetFull/YOLODatasetFull"
    rows = []
    for sp in ("train", "val"):
        for p in sorted((wave_root / "images" / sp).iterdir()):
            lab = wave_root / "labels" / sp / f"{p.stem}.txt"
            if lab.exists():
                rows.append((str(p), int(lab.read_text().split()[0])))
    wdf = pd.DataFrame(rows, columns=["filepath", "class_id"])
    wdf = wdf[wdf.class_id.isin([1, 3])].reset_index(drop=True)
    y = (wdf.class_id == 3).astype(int).to_numpy()
    idx = np.arange(len(y))
    i_tr, i_tmp, _, y_tmp = train_test_split(idx, y, test_size=.20, random_state=SEED, stratify=y)
    i_va, i_te, _, _ = train_test_split(i_tmp, y_tmp, test_size=.50, random_state=SEED, stratify=y_tmp)
    model = keras.models.load_model(root / "models" / "wave_model.keras", compile=False)
    pred = lambda ids: model.predict(np.array([load(wdf.filepath[i]) for i in ids]), verbose=0)
    vec = lambda p: np.asarray(Image.open(p).convert("L").resize((64, 64), Image.Resampling.BILINEAR), dtype=np.float32).ravel() / 255
    T = np.stack([vec(wdf.filepath[i]) for i in i_tr])
    dmin = np.array([np.abs(T - vec(wdf.filepath[i])).mean(axis=1).min() for i in i_va])
    np.savez(cache, pw_va=pred(i_va), y_va=y[i_va], pw_te=pred(i_te), y_te=y[i_te], val_dmin=dmin)
    return np.load(cache)


def pairs(pv, yv, pw, yw, seed, rounds=200):
    rng = np.random.default_rng(seed)
    pools = {c: np.where(yw == c)[0] for c in (0, 1)}
    V = np.tile(pv, (rounds, 1)); Y = np.tile(yv, rounds)
    W = pw[np.array([rng.choice(pools[c]) for c in Y])]
    return V, W, Y


def curve(V, W, Y):
    acc, bal = [], []
    for w in WEIGHTS:
        pred = (w * V + (1 - w) * W).argmax(1)
        acc.append((pred == Y).mean())
        bal.append(((pred[Y == 0] == 0).mean() + (pred[Y == 1] == 1).mean()) / 2)
    return np.array(acc), np.array(bal)


def two(p):
    return np.column_stack([1 - p, p])


def gain_interval(p, y, groups, pw, yw, w, n=2000):
    """Accuracy gain of fusion over drawing-only (all same-class pairs), bootstrapping PEOPLE and DRAWINGS, not pairs."""
    V, W = two(p), pw
    ok_f, ok_d = np.zeros((len(y), len(yw))), np.zeros((len(y), len(yw)))
    for i in range(len(y)):
        fused = w * V[i] + (1 - w) * W
        ok_f[i] = fused.argmax(1) == y[i]; ok_d[i] = W.argmax(1) == y[i]
    delta = ok_f - ok_d
    rng = np.random.default_rng(SEED)
    people = {c: sorted(set(groups[y == c])) for c in (0, 1)}
    draws = {c: np.where(yw == c)[0] for c in (0, 1)}
    out = []
    for _ in range(n):
        total, count = 0.0, 0
        for c in (0, 1):
            rows = np.concatenate([np.where(groups == g)[0] for g in rng.choice(people[c], len(people[c]))])
            cols = rng.choice(draws[c], len(draws[c]))
            total += delta[np.ix_(rows, cols)].mean(axis=1).sum(); count += len(rows)
        out.append(total / count)
    return [round(float(100 * v), 2) for v in np.percentile(out, [2.5, 97.5])]


def oof_probabilities(ctx, name, repeat):
    """Out-of-fold P(PD) for every development recording, with calibration for margin-only models."""
    X, y, g = ctx["X_dev"], ctx["y_dev"], ctx["g_dev"]
    est, grid = ctx["CANDS"][name]
    out = np.zeros(len(y))
    for tr, te in StratifiedGroupKFold(5, shuffle=True, random_state=SEED + repeat).split(X, y, g):
        model = clone(est)
        if grid:
            model = GridSearchCV(model, grid, scoring="balanced_accuracy", cv=StratifiedGroupKFold(4, shuffle=True, random_state=SEED), n_jobs=-1).fit(X[tr], y[tr], groups=g[tr]).best_estimator_
        if hasattr(model, "predict_proba"):
            out[te] = model.fit(X[tr], y[tr]).predict_proba(X[te])[:, 1]
        else:
            out[te] = Calibrated(model).fit(X[tr], y[tr], g[tr]).probabilities(X[te])[:, 1]
    return out


def run_fusion(root, exp, ctx):
    d = drawing_predictions(root, exp)
    pw_va, yw_va, pw_te, yw_te, dmin = d["pw_va"], d["y_va"], d["pw_te"], d["y_te"], d["val_dmin"]
    y_dev, out, curves = ctx["y_dev"], {}, {}
    novel = dmin >= 0.02
    for label, name in (("current", ctx["current"]), ("selected", ctx["selected"])):
        acc, bal, acc_n, probs = [], [], [], []
        for r in range(10):
            p = oof_probabilities(ctx, name, r); probs.append(p)
            V, W, Y = pairs(two(p), y_dev, pw_va, yw_va, SEED + r)
            a, b = curve(V, W, Y); acc.append(a); bal.append(b)
            V2, W2, Y2 = pairs(two(p), y_dev, pw_va[novel], yw_va[novel], SEED + r)
            acc_n.append(curve(V2, W2, Y2)[0])
        acc, bal, acc_n = np.array(acc), np.array(bal), np.array(acc_n)
        m = acc.mean(0)
        best = int(np.argmax(m))                      # notebook rule: first maximum
        curves[label] = (acc, bal, acc_n)
        ci = gain_interval(np.mean(probs, axis=0), y_dev, ctx["g_dev"], pw_va, yw_va, float(WEIGHTS[best]))
        out[label] = dict(voice_model=name, chosen_voice_weight=round(float(WEIGHTS[best]), 2),
                          validation_accuracy_at_choice=float(m[best]), validation_accuracy_drawing_only=float(m[0]), validation_accuracy_voice_only=float(m[-1]),
                          gain_over_drawing_only_pp=float(100 * (m[best] - m[0])), gain_ci95_pp=ci,
                          repeats_where_a_nonzero_weight_beats_drawing_only=int(sum((a[1:].max() > a[0]) for a in acc)),
                          balanced_accuracy_choice_weight=round(float(WEIGHTS[int(np.argmax(bal.mean(0)))]), 2),
                          near_duplicate_free_choice=round(float(WEIGHTS[int(np.argmax(acc_n.mean(0)))]), 2),
                          near_duplicate_free_drawing_images=int(novel.sum()),
                          near_duplicate_free_gain_pp=float(100 * (acc_n.mean(0).max() - acc_n.mean(0)[0])),
                          accuracy_by_weight={f"{w:.2f}": round(float(v), 4) for w, v in zip(WEIGHTS, m)})
    # one locked-test evaluation at each chosen weight
    X_te, y_te, final, (old, sc) = ctx["X_te"], ctx["y_te"], ctx["final"], ctx["old"]
    test_p = {"current": old.predict_proba(sc.transform(X_te))[:, 1],
              "selected": (final.probabilities(X_te) if isinstance(final, Calibrated) else final.predict_proba(X_te))[:, 1]}
    for label in ("current", "selected"):
        V, W, Y = pairs(two(test_p[label]), y_te, pw_te, yw_te, SEED + 100)
        w = out[label]["chosen_voice_weight"]
        met = {}
        for k, pr in (("voice", V.argmax(1)), ("drawing", W.argmax(1)), ("fused", (w * V + (1 - w) * W).argmax(1))):
            sens, spec = (pr[Y == 1] == 1).mean(), (pr[Y == 0] == 0).mean()
            met[k] = dict(accuracy=float((pr == Y).mean()), balanced_accuracy=float((sens + spec) / 2), sensitivity=float(sens), specificity=float(spec))
        out[label]["simulated_test_gain_ci95_pp"] = gain_interval(test_p[label], y_te, ctx["g_te"], pw_te, yw_te, w)
        out[label]["simulated_test"] = met | {"pairs": int(len(Y)), "unique_recordings": int(len(y_te)), "unique_drawings": int(len(yw_te))}
    out["evaluation_type"] = "SIMULATED class-matched pairs. Voice and drawing come from different people, so real complementarity cannot be measured."

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    for ax, idx, title in ((axes[0], 0, "All validation drawings"), (axes[1], 2, f"Drawings without a near-copy in training (n = {int(novel.sum())})")):
        for label, color, text in (("current", "#8a8a8a", "current voice model"), ("selected", "#1f4fd1", "selected voice model")):
            a = curves[label][idx]
            ax.plot(WEIGHTS, a.mean(0), "o-", color=color, ms=4, label=text)
            ax.fill_between(WEIGHTS, a.mean(0) - a.std(0), a.mean(0) + a.std(0), color=color, alpha=.15)
            i = int(np.argmax(a.mean(0))); ax.plot(WEIGHTS[i], a.mean(0)[i], "*", ms=17, color=color)
        ax.set_xlabel("voice weight (0 = drawing only, 1 = voice only)"); ax.set_ylabel("validation accuracy"); ax.set_title(title, fontsize=11); ax.legend()
    fig.suptitle("Fusion weight on SIMULATED validation pairs (band = SD over 10 repeats; star = chosen weight)"); fig.tight_layout()
    ctx["save"](fig, "fusion-weight-validation")
    return out
