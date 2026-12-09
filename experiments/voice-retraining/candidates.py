"""Candidate voice classifiers. Importable so parallel workers and saved models can use these classes."""
import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin, TransformerMixin, clone
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.utils.class_weight import compute_sample_weight
from xgboost import XGBClassifier

SEED = 42
FEATURE_COLS = ["MDVP:Jitter(%)", "MDVP:Jitter(Abs)", "MDVP:RAP", "MDVP:PPQ", "Jitter:DDP", "MDVP:Shimmer", "MDVP:Shimmer(dB)",
                "Shimmer:APQ3", "Shimmer:APQ5", "MDVP:APQ", "Shimmer:DDA", "NHR", "HNR"]
_without = lambda *drop: tuple(i for i, c in enumerate(FEATURE_COLS) if c not in drop)
FEATURE_SETS = {
    "all13": tuple(range(13)),
    "no_duplicates11": _without("Jitter:DDP", "Shimmer:DDA"),
    "app_compatible10": _without("Jitter:DDP", "Shimmer:DDA", "NHR"),
    "core4": tuple(FEATURE_COLS.index(c) for c in ("MDVP:Jitter(Abs)", "MDVP:Shimmer", "MDVP:APQ", "HNR")),
}


def prep(X):
    """Notebook 8: natural log of the first 12 features (HNR stays raw)."""
    X = np.array(X, dtype="float64")
    X[:, :-1] = np.log(np.clip(X[:, :-1], 1e-8, None))
    return X


class Columns(BaseEstimator, TransformerMixin):
    def __init__(self, name="all13"):
        self.name = name

    def fit(self, X, y=None):
        self.fitted_ = True
        return self

    def transform(self, X):
        return X[:, list(FEATURE_SETS[self.name])]


class Balanced(ClassifierMixin, BaseEstimator):
    """Class balancing for estimators without class_weight: sample weights, or oversampling inside the training data only."""
    def __init__(self, estimator=None, balance=True, how="weight"):
        self.estimator, self.balance, self.how = estimator, balance, how

    def fit(self, X, y):
        est = clone(self.estimator)
        if self.balance and self.how == "weight":
            est.fit(X, y, sample_weight=compute_sample_weight("balanced", y))
        elif self.balance:
            rng = np.random.default_rng(SEED)
            counts = np.bincount(y)
            extra = [rng.choice(np.where(y == c)[0], counts.max() - n) for c, n in enumerate(counts) if n < counts.max()]
            idx = np.concatenate([np.arange(len(y))] + extra)
            est.fit(X[idx], y[idx])
        else:
            est.fit(X, y)
        self.estimator_, self.classes_ = est, est.classes_
        return self

    def predict(self, X):
        return self.estimator_.predict(X)

    def predict_proba(self, X):
        return self.estimator_.predict_proba(X)


def _pipe(clf):
    return Pipeline([("cols", Columns()), ("sc", StandardScaler()), ("clf", clf)])


def make_candidates():
    all_sets, two = list(FEATURE_SETS), ["all13", "app_compatible10"]
    cw = [None, "balanced"]
    return {
        "Majority class": (DummyClassifier(strategy="most_frequent"), {}),
        "Current model (LR, C=0.03)": (_pipe(LogisticRegression(C=0.03, class_weight="balanced", max_iter=5000)), {}),
        "Logistic regression (tuned)": (_pipe(LogisticRegression(solver="liblinear", max_iter=5000)),
                                        {"cols__name": all_sets, "clf__C": [.003, .01, .03, .1, .3, 1], "clf__l1_ratio": [0, 1], "clf__class_weight": cw}),
        "SVM (linear)": (_pipe(SVC(kernel="linear")), {"cols__name": all_sets, "clf__C": [.003, .01, .03, .1, 1], "clf__class_weight": cw}),
        "SVM (RBF)": (_pipe(SVC(kernel="rbf")), {"cols__name": all_sets, "clf__C": [.1, 1, 10, 100], "clf__gamma": [.01, .03, .1], "clf__class_weight": cw}),
        "Random forest": (_pipe(RandomForestClassifier(n_estimators=100, random_state=SEED)),
                          {"cols__name": two, "clf__max_depth": [2, 3, None], "clf__min_samples_leaf": [3, 10], "clf__class_weight": cw}),
        "Gradient boosting": (_pipe(Balanced(GradientBoostingClassifier(random_state=SEED))),
                              {"cols__name": two, "clf__balance": [False, True], "clf__estimator__n_estimators": [25, 100],
                               "clf__estimator__learning_rate": [.03, .1], "clf__estimator__max_depth": [1, 2]}),
        "XGBoost": (_pipe(Balanced(XGBClassifier(random_state=SEED, n_jobs=1, eval_metric="logloss"))),
                    {"cols__name": two, "clf__balance": [False, True], "clf__estimator__n_estimators": [25, 100],
                     "clf__estimator__learning_rate": [.03, .1], "clf__estimator__max_depth": [1, 2], "clf__estimator__reg_lambda": [1, 10]}),
        "K-nearest neighbors": (_pipe(Balanced(KNeighborsClassifier(), how="oversample")),
                                {"cols__name": all_sets, "clf__balance": [False, True], "clf__estimator__n_neighbors": [3, 5, 9, 15, 25],
                                 "clf__estimator__weights": ["uniform", "distance"]}),
        "Small neural network": (_pipe(Balanced(MLPClassifier(solver="lbfgs", max_iter=500, random_state=SEED))),
                                 {"cols__name": two, "clf__balance": [False, True], "clf__estimator__hidden_layer_sizes": [(4,), (8,), (16,)],
                                  "clf__estimator__alpha": [.1, 1, 3]}),
    }


class Calibrated(ClassifierMixin, BaseEstimator):
    """Sigmoid calibration for margin-only models, fitted on person-grouped out-of-fold scores."""
    def __init__(self, estimator=None):
        self.estimator = estimator

    def fit(self, X, y, groups):
        scores = np.zeros(len(y))
        for tr, te in StratifiedGroupKFold(5, shuffle=True, random_state=SEED).split(X, y, groups):
            scores[te] = clone(self.estimator).fit(X[tr], y[tr]).decision_function(X[te])
        self.sigmoid_ = LogisticRegression(class_weight="balanced").fit(scores[:, None], y)   # balanced, to match the classifier's operating point
        self.estimator_ = clone(self.estimator).fit(X, y)
        self.classes_ = self.estimator_.classes_
        return self

    def predict(self, X):
        return self.estimator_.predict(X)

    def decision_function(self, X):
        return self.estimator_.decision_function(X)

    def probabilities(self, X):
        return self.sigmoid_.predict_proba(self.estimator_.decision_function(X)[:, None])


def fit_final(name, cands, X, y, groups):
    """Tune on all development people (4 grouped folds x 10 repeats) and refit."""
    est, grid = cands[name]
    splits = [s for r in range(10) for s in StratifiedGroupKFold(4, shuffle=True, random_state=SEED + r).split(X, y, groups)]
    gs = GridSearchCV(clone(est), grid, scoring="balanced_accuracy", cv=splits, n_jobs=-1, refit=True).fit(X, y)
    model = gs.best_estimator_
    if not hasattr(model, "predict_proba"):
        model = Calibrated(model).fit(X, y, groups)
    return model, {k: str(v) for k, v in gs.best_params_.items()} | {"inner_cv_balanced_accuracy": round(float(gs.best_score_), 4)}
