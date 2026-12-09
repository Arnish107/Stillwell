# %% [markdown]
# # Stillwell voice-model retraining experiment
# Separate from notebook 8. Reads the project data and deployed drawing model; writes only inside `experiments/voice-retraining/`.
# Rules were fixed in `PROTOCOL.md` before running. All seeds are fixed.

# %%
import json, os, sys, time, warnings, subprocess, tempfile, wave as wavmod
from pathlib import Path
import numpy as np, pandas as pd, joblib, matplotlib
import matplotlib.pyplot as plt
from sklearn.base import BaseEstimator, ClassifierMixin, TransformerMixin, clone
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.dummy import DummyClassifier
from sklearn.model_selection import StratifiedGroupKFold, GridSearchCV
from sklearn.metrics import roc_auc_score, confusion_matrix
from sklearn.utils.class_weight import compute_sample_weight
from xgboost import XGBClassifier
from joblib import Parallel, delayed

ROOT = Path.cwd()
while not (ROOT / "data" / "parkinsons.data").exists():
    ROOT = ROOT.parent
EXP = ROOT / "experiments" / "voice-retraining"
RES, FIGS = EXP / "results", EXP / "figures"
sys.path.insert(0, str(EXP)); sys.path.insert(0, str(ROOT))
from candidates import FEATURE_COLS, FEATURE_SETS, SEED, make_candidates, prep
warnings.filterwarnings("ignore")
plt.rcParams.update({"figure.facecolor": "white", "savefig.facecolor": "white", "font.size": 12})
N_REPEATS, RESULTS = 10, {}

def save(fig, name):
    for ext in ("png", "svg"):
        fig.savefig(FIGS / f"{name}.{ext}", dpi=250, bbox_inches="tight")
    plt.show()

# %% [markdown]
# ## 1. Data and the notebook's person split

# %%
df = pd.read_csv(ROOT / "data" / "parkinsons.data"); df.columns = df.columns.str.strip()
df["subject"] = df["name"].str.rsplit("_", n=1).str[0]
rng_split = np.random.default_rng(SEED)
subj = df.groupby("subject")["status"].first()
parts = {"train": [], "val": [], "test": []}
for lab in (0, 1):
    ids = rng_split.permutation(subj[subj == lab].index.to_numpy())
    n_te, n_va = max(1, round(.2 * len(ids))), max(1, round(.1 * len(ids)))
    parts["test"] += list(ids[:n_te]); parts["val"] += list(ids[n_te:n_te + n_va]); parts["train"] += list(ids[n_te + n_va:])

def take(names):
    d = df[df.subject.isin([s for n in names for s in parts[n]])]
    return prep(d[FEATURE_COLS].to_numpy()), d.status.to_numpy(int), d.subject.to_numpy()

X_dev, y_dev, g_dev = take(["train", "val"])
X_te, y_te, g_te = take(["test"])
assert not set(g_dev) & set(g_te)
for n, (X, y, g) in {"development": (X_dev, y_dev, g_dev), "locked test": (X_te, y_te, g_te)}.items():
    s = pd.Series(y, index=g).groupby(level=0).first()
    print(f"{n}: {len(y)} recordings ({(y==0).sum()} comparison / {(y==1).sum()} PD), {len(s)} people ({(s==0).sum()} / {(s==1).sum()})")

# %% [markdown]
# ## 2. Diagnosis of the current model

# %%
old_model, old_scaler = joblib.load(ROOT / "models" / "voice_logreg.joblib"), joblib.load(ROOT / "models" / "voice_scaler.joblib")
diag = {"validation_people": {}}
for s in parts["val"]:
    d = df[df.subject == s]
    p = old_model.predict_proba(old_scaler.transform(prep(d[FEATURE_COLS].to_numpy())))[:, 1]
    diag["validation_people"][s] = {"true": int(d.status.iloc[0]), "recordings": len(d), "predicted_PD": int((p >= .5).sum()), "mean_PD_score": round(float(p.mean()), 3)}
print("Current model on the 3 validation people (these decided the fusion weight):"); print(pd.DataFrame(diag["validation_people"]).T)

# redundancy
Z = pd.DataFrame(prep(df[FEATURE_COLS].to_numpy()), columns=FEATURE_COLS)
corr = Z.corr()
pairs = [(a, b, corr.loc[a, b]) for i, a in enumerate(FEATURE_COLS) for b in FEATURE_COLS[i + 1:]]
diag["feature_pairs_abs_r_over_0.9"] = sum(abs(r) > .9 for *_, r in pairs); diag["feature_pairs_total"] = len(pairs)
ev = np.linalg.eigvalsh(np.corrcoef(StandardScaler().fit_transform(Z).T))[::-1]
diag["components_for_95pct_variance"] = int(np.searchsorted(np.cumsum(ev) / ev.sum(), .95) + 1)
diag["DDP_over_RAP_median"] = float((df["Jitter:DDP"] / df["MDVP:RAP"]).median())
diag["DDA_over_APQ3_median"] = float((df["Shimmer:DDA"] / df["Shimmer:APQ3"]).median())
diag["app_NHR_over_dataset_NHR_median"] = float((10 ** (-df.HNR / 10) / df.NHR).median())
# separation between and within people
diag["person_level_AUC_by_feature"] = {}
pm = df.groupby("subject")[FEATURE_COLS + ["status"]].mean()
for c in FEATURE_COLS:
    a = roc_auc_score(pm.status, pm[c]); diag["person_level_AUC_by_feature"][c] = round(float(a), 3)
diag["share_of_variance_between_people"] = {c: round(float(Z.assign(s=df.subject).groupby("s")[c].transform("mean").var() / Z[c].var()), 2) for c in FEATURE_COLS}
print({k: v for k, v in diag.items() if k != "validation_people"})
RESULTS["diagnosis"] = diag
fig, ax = plt.subplots(figsize=(8.5, 7))
im = ax.imshow(corr, vmin=-1, vmax=1, cmap="RdBu_r"); ax.set_xticks(range(13), FEATURE_COLS, rotation=90); ax.set_yticks(range(13), FEATURE_COLS)
ax.set_title("Correlation between the 13 voice features"); fig.colorbar(im, shrink=.8); save(fig, "feature-correlation")

# %% [markdown]
# ## 3. Does the app's audio extraction match the training data?
# No Parkinson's audio is available here (the dataset is a table), so these are **controlled synthetic-vowel tests of the extractor**, not tests on patients.

# %%
from synth_audio import window_experiment, codec_experiment
win = window_experiment(); codec = codec_experiment()
win.to_csv(RES / "synthetic_window_experiment.csv", index=False); codec.to_csv(RES / "synthetic_codec_experiment.csv", index=False)
print(win.groupby("signal")[["jitter_whole", "jitter_best02", "shimmer_whole", "shimmer_best02"]].mean())
print(codec.to_string(index=False))
fig, ax = plt.subplots(1, 2, figsize=(11, 4.6))
for a, (m, label) in zip(ax, (("jitter", "Jitter (%)"), ("shimmer", "Shimmer"))):
    for sig, mk in (("steady irregularity", "o"), ("irregular with steady moments", "^")):
        d = win[win.signal == sig]
        a.plot(d.level, d[f"{m}_whole"], mk + "-", color="#1f4fd1", label=f"whole recording, {sig}")
        a.plot(d.level, d[f"{m}_best02"], mk + "--", color="#c0392b", label=f"steadiest 0.2 s, {sig}")
    a.set_xlabel("injected irregularity level"); a.set_ylabel(label)
ax[0].legend(fontsize=8); fig.suptitle("Synthetic vowels: the steadiest-window rule lowers measured irregularity"); save(fig, "window-selection-effect")

# %% [markdown]
# ## 4. Nested, person-grouped cross-validation of all candidates

# %%
CANDS = make_candidates()
for n, (est, grid) in CANDS.items():
    print(n, "-", int(np.prod([len(v) for v in grid.values()])) if grid else 1, "configurations", grid)
(RES / "search_space.json").write_text(json.dumps({n: {k: [str(x) for x in v] for k, v in g.items()} for n, (_, g) in CANDS.items()}, indent=2))

def scores_of(model, X):
    """Return (predicted class, ranking score)."""
    pred = model.predict(X)
    score = model.predict_proba(X)[:, 1] if hasattr(model, "predict_proba") else model.decision_function(X)
    return pred, score

def one_fold(name, rep, fold, tr, te):
    warnings.filterwarnings("ignore")
    est, grid = CANDS[name]
    inner = StratifiedGroupKFold(4, shuffle=True, random_state=SEED)
    if grid:
        gs = GridSearchCV(clone(est), grid, scoring="balanced_accuracy", cv=inner, n_jobs=1).fit(X_dev[tr], y_dev[tr], groups=g_dev[tr])
        model, inner_score, best = gs.best_estimator_, gs.best_score_, gs.best_params_
    else:
        from sklearn.model_selection import cross_val_score
        inner_score = cross_val_score(clone(est), X_dev[tr], y_dev[tr], groups=g_dev[tr], cv=inner, scoring="balanced_accuracy").mean()
        model, best = clone(est).fit(X_dev[tr], y_dev[tr]), {}
    pred, score = scores_of(model, X_dev[te]); ptr = model.predict(X_dev[tr])
    train_bal = np.mean([(ptr[y_dev[tr] == c] == c).mean() for c in (0, 1)])
    return dict(name=name, rep=rep, fold=fold, te=te, pred=pred, score=score, inner=float(inner_score), train_bal=float(train_bal), best={k: str(v) for k, v in best.items()})

folds = [(r, f, tr, te) for r in range(N_REPEATS) for f, (tr, te) in enumerate(StratifiedGroupKFold(5, shuffle=True, random_state=SEED + r).split(X_dev, y_dev, g_dev))]
OUT = {}
for name in CANDS:
    t = time.time()
    OUT[name] = Parallel(n_jobs=-1)(delayed(one_fold)(name, r, f, tr, te) for r, f, tr, te in folds)
    print(f"{name}: {time.time()-t:.0f} s", flush=True)

# %%
def metrics(y, pred, score=None):
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    sens, spec = tp / (tp + fn), tn / (tn + fp)
    prec = tp / (tp + fp) if tp + fp else 0.0
    m = dict(accuracy=(tp + tn) / len(y), balanced_accuracy=(sens + spec) / 2, sensitivity=sens, specificity=spec, precision=prec,
             f1=2 * prec * sens / (prec + sens) if prec + sens else 0.0)
    if score is not None:
        m["roc_auc"] = roc_auc_score(y, score)
    return {k: float(v) for k, v in m.items()}

PRED, SCORE, rows, per_fold_sd = {}, {}, [], {}
for name, res in OUT.items():
    P, S = np.zeros((N_REPEATS, len(y_dev)), int), np.zeros((N_REPEATS, len(y_dev)))
    for r in res:
        P[r["rep"], r["te"]] = r["pred"]; S[r["rep"], r["te"]] = r["score"]
    PRED[name], SCORE[name] = P, S
    reps = pd.DataFrame([metrics(y_dev, P[i], S[i]) for i in range(N_REPEATS)])
    cm = np.mean([confusion_matrix(y_dev, P[i]) for i in range(N_REPEATS)], axis=0)
    rows.append(dict(model=name, **{k: reps[k].mean() for k in reps}, **{k + "_sd": reps[k].std() for k in reps},
                     train_balanced_accuracy=np.mean([r["train_bal"] for r in res]), cm_tn=cm[0, 0], cm_fp=cm[0, 1], cm_fn=cm[1, 0], cm_tp=cm[1, 1]))
table = pd.DataFrame(rows).set_index("model")
table["overfit_gap"] = table.train_balanced_accuracy - table.balanced_accuracy
table.to_csv(RES / "validation_comparison.csv")
print(table[["accuracy", "balanced_accuracy", "balanced_accuracy_sd", "sensitivity", "specificity", "precision", "f1", "roc_auc", "train_balanced_accuracy"]].round(3).to_string())
print("Majority-class accuracy on development:", round(y_dev.mean(), 3), "| balanced accuracy: 0.5")

# %% [markdown]
# ## 5. Selection (pre-declared rule) and how much is real

# %%
CURRENT = "Current model (LR, C=0.03)"
elig = table.drop(index=["Majority class", CURRENT])
top = elig.balanced_accuracy.max()
SELECTED = elig[elig.balanced_accuracy >= top - .01].roc_auc.idxmax()
print("Selected:", SELECTED)

people = np.unique(g_dev)
idx_by = {p: np.where(g_dev == p)[0] for p in people}
def boot_diff(a, b, n=4000):
    rng = np.random.default_rng(SEED); out = []
    healthy = [p for p in people if y_dev[idx_by[p]][0] == 0]; pd_ = [p for p in people if y_dev[idx_by[p]][0] == 1]
    correct = {k: (PRED[k] == y_dev).mean(axis=0) for k in (a, b)}   # per-recording hit rate over repeats
    for _ in range(n):
        h = np.concatenate([idx_by[p] for p in rng.choice(healthy, len(healthy))]); q = np.concatenate([idx_by[p] for p in rng.choice(pd_, len(pd_))])
        out.append((correct[a][h].mean() + correct[a][q].mean()) / 2 - (correct[b][h].mean() + correct[b][q].mean()) / 2)
    return float(np.mean(out)), [float(x) for x in np.percentile(out, [2.5, 97.5])]

diff, ci = boot_diff(SELECTED, CURRENT)
print(f"Balanced-accuracy gain over current: {diff:+.3f}, 95% CI {ci[0]:+.3f} to {ci[1]:+.3f}")

# honest estimate of the WHOLE procedure: choose the family inside each outer training fold by inner score
names = [n for n in CANDS if n not in ("Majority class", CURRENT)]
P = np.zeros((N_REPEATS, len(y_dev)), int); chosen = []
for k, (r, f, tr, te) in enumerate(folds):
    best = max(names, key=lambda n: OUT[n][k]["inner"]); chosen.append(best); P[r, te] = OUT[best][k]["pred"]
proc = float(np.mean([metrics(y_dev, P[i])["balanced_accuracy"] for i in range(N_REPEATS)]))
print("Balanced accuracy of 'pick the best family' as a procedure:", round(proc, 3))
print("Families picked across outer folds:", pd.Series(chosen).value_counts().to_dict())

# permutation test: shuffle which PEOPLE carry which label
def perm_score(seed, shuffle=True):
    warnings.filterwarnings("ignore")
    rng = np.random.default_rng(seed)
    lab = np.array([y_dev[idx_by[p]][0] for p in people]); lab = rng.permutation(lab) if shuffle else lab
    y = np.empty_like(y_dev)
    for p, l in zip(people, lab): y[idx_by[p]] = l
    est, grid = CANDS[SELECTED]; pred = np.zeros_like(y)
    for tr, te in StratifiedGroupKFold(5, shuffle=True, random_state=SEED).split(X_dev, y, g_dev):
        gs = GridSearchCV(clone(est), grid, scoring="balanced_accuracy", cv=StratifiedGroupKFold(4, shuffle=True, random_state=SEED), n_jobs=1)
        pred[te] = gs.fit(X_dev[tr], y[tr], groups=g_dev[tr]).predict(X_dev[te])
    return metrics(y, pred)["balanced_accuracy"]
real = perm_score(0, shuffle=False)
null = np.array(Parallel(n_jobs=-1)(delayed(perm_score)(s) for s in range(1, 201)))
p_value = float((1 + (null >= real).sum()) / (1 + len(null)))
print(f"Permutation test: real {real:.3f}, shuffled mean {null.mean():.3f}, 95th percentile {np.percentile(null,95):.3f}, p = {p_value:.3f}")
RESULTS["selection"] = dict(selected=SELECTED, gain_over_current=diff, gain_ci95=ci, procedure_balanced_accuracy=proc,
                            families_picked=pd.Series(chosen).value_counts().to_dict(), permutation=dict(real=real, null_mean=float(null.mean()), p=p_value, n=200),
                            majority_accuracy_dev=float(y_dev.mean()))

# %%
order = table.sort_values("balanced_accuracy")
fig, ax = plt.subplots(figsize=(9, 6))
colors = ["#1f4fd1" if n == SELECTED else "#8a8a8a" if n in (CURRENT, "Majority class") else "#9db3ee" for n in order.index]
ax.barh(order.index, order.balanced_accuracy, xerr=order.balanced_accuracy_sd, color=colors, capsize=3)
for i, v in enumerate(order.balanced_accuracy): ax.text(.02, i, f"{v:.2f}", va="center")
ax.axvline(.5, color="black", ls=":"); ax.set_xlim(0, 1); ax.set_xlabel("validation balanced accuracy (mean ± SD over 10 repeats)")
ax.set_title("Voice classifiers, person-grouped nested cross-validation"); save(fig, "voice-model-comparison")

fig, axes = plt.subplots(2, 5, figsize=(17, 7.2))
for ax, n in zip(axes.ravel(), table.index):
    cm = np.array([[table.loc[n, "cm_tn"], table.loc[n, "cm_fp"]], [table.loc[n, "cm_fn"], table.loc[n, "cm_tp"]]])
    ax.imshow(cm / cm.sum(axis=1, keepdims=True), vmin=0, vmax=1, cmap="Blues")
    for i in range(2):
        for j in range(2):
            ax.text(j, i, f"{cm[i, j]:.0f}", ha="center", va="center", color="white" if cm[i, j] / cm[i].sum() > .55 else "black")
    ax.set_xticks([0, 1], ["comp.", "PD"]); ax.set_yticks([0, 1], ["comp.", "PD"]); ax.set_title(n.replace(" (", "\n("), fontsize=10)
fig.suptitle("Validation confusion matrices (average count per repeat; rows = true, columns = predicted)"); fig.tight_layout(); save(fig, "validation-confusion-matrices")

# %% [markdown]
# ## 6. Exploratory only: adding pitch (F0) features
# These could be computed from audio, but they track speaker sex and the app does not extract them. They cannot be selected.

# %%
F0 = ["MDVP:Fo(Hz)", "MDVP:Fhi(Hz)", "MDVP:Flo(Hz)"]
X16 = np.hstack([X_dev, np.log(df[df.subject.isin(parts["train"] + parts["val"])][F0].to_numpy())])
vals = []
for r in range(N_REPEATS):
    pred = np.zeros_like(y_dev)
    for tr, te in StratifiedGroupKFold(5, shuffle=True, random_state=SEED + r).split(X16, y_dev, g_dev):
        gs = GridSearchCV(Pipeline([("sc", StandardScaler()), ("clf", LogisticRegression(class_weight="balanced", max_iter=5000))]), {"clf__C": [.01, .03, .1, .3, 1, 3]},
                          scoring="balanced_accuracy", cv=StratifiedGroupKFold(4, shuffle=True, random_state=SEED))
        pred[te] = gs.fit(X16[tr], y_dev[tr], groups=g_dev[tr]).predict(X16[te])
    vals.append(metrics(y_dev, pred)["balanced_accuracy"])
RESULTS["exploratory_f0"] = dict(balanced_accuracy=float(np.mean(vals)), sd=float(np.std(vals, ddof=1)))
print("Logistic regression with 13 features + F0:", RESULTS["exploratory_f0"])

# %% [markdown]
# ## 7. Over/underfitting: learning curve by number of training people

# %%
curve = []
for k in (8, 12, 16, 19):
    sc = {CURRENT: [], SELECTED: []}
    for r in range(15):
        rng = np.random.default_rng(1000 + r)
        h = rng.permutation([p for p in people if y_dev[idx_by[p]][0] == 0]); q = rng.permutation([p for p in people if y_dev[idx_by[p]][0] == 1])
        nh = max(2, round(k * len(h) / len(people)))
        trp = np.concatenate([h[:nh], q[:k - nh]]); tr = np.isin(g_dev, trp); te = ~tr
        if len(set(y_dev[te])) < 2: continue
        for n in sc:
            est, grid = CANDS[n]
            if grid:
                est = GridSearchCV(clone(est), grid, scoring="balanced_accuracy", cv=StratifiedGroupKFold(min(4, nh), shuffle=True, random_state=SEED), n_jobs=-1).fit(X_dev[tr], y_dev[tr], groups=g_dev[tr])
            else:
                est = clone(est).fit(X_dev[tr], y_dev[tr])
            sc[n].append(metrics(y_dev[te], est.predict(X_dev[te]))["balanced_accuracy"])
    curve.append(dict(people=k, **{n: float(np.mean(v)) for n, v in sc.items()}))
curve = pd.DataFrame(curve); curve.to_csv(RES / "learning_curve.csv", index=False); print(curve.round(3).to_string(index=False))
fig, ax = plt.subplots(figsize=(7.5, 4.5))
ax.plot(curve.people, curve[CURRENT], "o-", color="#8a8a8a", label=CURRENT); ax.plot(curve.people, curve[SELECTED], "s-", color="#1f4fd1", label=SELECTED)
ax.axhline(.5, color="black", ls=":", label="chance"); ax.set_xlabel("people used for training"); ax.set_ylabel("balanced accuracy on other people"); ax.set_ylim(.3, 1); ax.legend()
ax.set_title("Learning curve"); save(fig, "learning-curve")

# %% [markdown]
# ## 8. Final model, then ONE look at the locked test set

# %%
from candidates import fit_final
final, final_params = fit_final(SELECTED, CANDS, X_dev, y_dev, g_dev)
joblib.dump(final, EXP / "models" / "voice_candidate.joblib")
print("Final hyperparameters:", final_params)

def test_report(model, X):
    pred, score = scores_of(model, X)
    m = metrics(y_te, pred, score); m["confusion_matrix"] = confusion_matrix(y_te, pred).tolist()
    pp = pd.DataFrame({"s": g_te, "y": y_te, "p": pred}).groupby("s").mean()
    m["people_correct_by_majority_vote"] = f"{int(((pp.p >= .5) == pp.y).sum())} of {len(pp)}"
    return m
old_test = test_report(old_model, old_scaler.transform(X_te))
new_test = test_report(final, X_te)
RESULTS["final_params"] = final_params
RESULTS["test"] = {"current_deployed": old_test, "selected": new_test, "majority_class_accuracy": float(y_te.mean()),
                   "warning": "The 7-person test set was inspected in earlier project versions; this is not an unbiased holdout."}
print(json.dumps(RESULTS["test"], indent=2))
fig, axes = plt.subplots(1, 2, figsize=(9, 4))
for ax, (t, m) in zip(axes, (("Current model", old_test), (SELECTED, new_test))):
    cm = np.array(m["confusion_matrix"]); ax.imshow(cm / cm.sum(axis=1, keepdims=True), vmin=0, vmax=1, cmap="Blues")
    for i in range(2):
        for j in range(2): ax.text(j, i, cm[i, j], ha="center", va="center", fontsize=16, color="white" if cm[i, j] / cm[i].sum() > .55 else "black")
    ax.set_xticks([0, 1], ["comparison", "PD"]); ax.set_yticks([0, 1], ["comparison", "PD"]); ax.set_xlabel("predicted"); ax.set_title(f"{t}\nbalanced accuracy {m['balanced_accuracy']:.2f}", fontsize=11)
axes[0].set_ylabel("true"); fig.suptitle("Locked test set (42 recordings, 7 people)"); fig.tight_layout(); save(fig, "test-confusion-matrices")

# %% [markdown]
# ## 9. Fusion re-evaluation (SIMULATED class-matched pairs, not matched participants)

# %%
from fusion_eval import run_fusion
RESULTS["fusion"] = run_fusion(ROOT, EXP, dict(y_dev=y_dev, y_te=y_te, selected=SELECTED, current=CURRENT, SCORE=SCORE, CANDS=CANDS,
                                              X_dev=X_dev, g_dev=g_dev, X_te=X_te, g_te=g_te, final=final, old=(old_model, old_scaler), save=save))
(RES / "results.json").write_text(json.dumps(RESULTS, indent=2, default=float))
print(json.dumps(RESULTS["fusion"], indent=2, default=float))
