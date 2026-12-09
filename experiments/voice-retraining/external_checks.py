"""Sanity checks and EXPLORATORY looks, run after the protocol results. Run with:  python -I external_checks.py"""
import glob, json, subprocess, sys, tempfile, os
from pathlib import Path
EXP = Path(__file__).resolve().parent; ROOT = EXP.parents[1]
sys.path[:0] = [str(ROOT), str(EXP)]
import numpy as np, pandas as pd, parselmouth
from sklearn.metrics import roc_auc_score
from backend.fusion_core import FEATURE_COLS, FusionModels, best_window, praat_features, prep
from external_eval import demographics

d = demographics(); y = d.y.to_numpy()
files = {Path(f).stem: f for f in glob.glob(str(EXP / "external-data" / "audio" / "*" / "*.wav"))}
saved = pd.read_csv(EXP / "results" / "external_scores.csv")
assert (saved.id == d.id).all()
assert all(Path(files[i]).parent.name == ("HC_AH" if v == 0 else "PD_AH") for i, v in zip(d.id, y)), "label/folder mismatch"
out = {"labels_match_zip_folders": True}

models = FusionModels(ROOT / "models"); models.load()          # the app's own loader and voice path
gaps = []
with tempfile.TemporaryDirectory() as tmp:
    for k in range(len(d)):
        mp3 = os.path.join(tmp, f"{k}.mp3")
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "wav", "-i", files[d.id[k]], "-b:a", "192k", mp3], check=True)
        gaps.append(abs(models.voice_scores(mp3)[1][1] - saved["deployed_p_steadiest_0.2s"][k]))
out["max_gap_vs_app_voice_scores"] = float(max(gaps))

direct = np.array([[praat_features(best_window(parselmouth.Sound(files[i]))[0])[c] for c in FEATURE_COLS] for i in d.id])
z = models.voice_model.predict_proba(models.scaler.transform(prep(direct)))[:, 1]
out["exploratory_auc_without_mp3_step"] = float(roc_auc_score(y, z))
out["exploratory_single_measure_auc_steadiest_window"] = {c: round(float(roc_auc_score(y, -direct[:, j] if c == "HNR" else direct[:, j])), 3)
                                                          for j, c in enumerate(FEATURE_COLS)}
train = pd.read_csv(ROOT / "data" / "parkinsons.data")
out["same_measures_in_training_data"] = {c: round(float(roc_auc_score(train.status, -train[c] if c == "HNR" else train[c])), 3) for c in FEATURE_COLS}
(EXP / "results" / "external_checks.json").write_text(json.dumps(out, indent=2))
print(json.dumps(out, indent=1))
