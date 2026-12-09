# Voice model retraining: results

Notebook: [voice-retraining.ipynb](voice-retraining.ipynb) (executed, with outputs). Rules fixed beforehand: [PROTOCOL.md](PROTOCOL.md). Numbers: [results/](results/).
Notebook 8, the saved models and the deployed app were not changed.

## Bottom line

**Updated after the outside audio test (section 6): the current voice model did no better than guessing on 81 recordings from another source. Keep the voice weight at 0.0.** This replaces any suggestion below to report or use 0.25.

1. **Retraining did not improve the voice model.** The best candidate matched the current one in validation (balanced accuracy 0.723 vs 0.721) and did worse on the test people (0.725 vs 0.792). Keep the current model.
2. **The 0.0 weight came largely from how it was chosen.** It was decided on 3 people. Choosing the weight on 25 people instead, with the same rule, gives **0.25** for the current model, without any retraining.
3. **Fusion still has no demonstrated benefit.** At 0.25 the gain over drawing-only is +0.29 percentage points on validation (95% interval −0.94 to +1.70), and zero when near-copied drawings are removed.

## 1. Why the voice classifier performs poorly

| Question | Finding |
|---|---|
| Sample size | The main limit. 25 development people, only **6** without Parkinson's. 84–90% of the variation in each feature is between people, so six recordings per person add little. |
| Class imbalance | 147 vs 48 recordings (24 vs 8 people). Balanced weighting was tested; it cannot create more comparison people. |
| The 3-person validation set | The current model scored 5 of 6 recordings correctly for the comparison person, but only 1 of 12 for the two people with Parkinson's. That produced validation accuracy of 33% and drove the weight to 0. |
| Redundant features | Jitter:DDP is exactly 3 × RAP, and Shimmer:DDA is 3 × APQ3. 22 of 78 feature pairs correlate above 0.9; three components explain 95% of the variation. |
| Do the features carry signal? | Yes, modestly. Single features separate people with AUC about 0.78–0.88. A label-shuffling test on the selected model gave p = 0.045: better than chance, but only just. |
| Partitioning | Split by person, with no overlap. The dataset has 32 name-based IDs, although its description says 31 people. |
| Scaling | Log transform plus standardizing, fitted inside each fold here. |
| Overfitting | Random forest, boosting, nearest neighbors and the neural network fit training data much better than new people. Linear models and SVMs have a small gap (about 0.04). |
| Underfitting | Linear models reach only about 0.76 even on training data, and flexible models do not help on new people. The data are the ceiling. |
| Hyperparameters | Tuning did not help. The selected SVM preferred C = 0.003, the strongest regularization offered. |
| More people | The learning curve still rises (0.66 at 8 training people, 0.75 at 19 for the current model), so more participants could help. This curve is noisy. |

### Compatibility between app audio and training data
- **NHR is a different measurement.** The app computes it from HNR. Applied to the dataset's own HNR values, that formula gives about 0.6 × the dataset's NHR. Its weight in the current model is small (0.03).
- **MP3 is harmless; browser compression is not entirely.** In a synthetic test, 192 kb/s MP3 left jitter, shimmer and HNR essentially unchanged. Opus then MP3 lowered HNR by 1.3 dB.
- **The training values came from a different program (MDVP).** Matching them cannot be verified without the original audio.

### The 0.2-second window removes irregularity
Synthetic vowels with known irregularity ([figure](figures/window-selection-effect.png)):

| Signal | Jitter, whole recording | Jitter, steadiest 0.2 s | Shimmer, whole | Shimmer, 0.2 s |
|---|---|---|---|---|
| Irregular throughout | 1.23% | 0.91% | 0.101 | 0.068 |
| Irregular with brief steady moments | 1.09% | 0.09% | 0.090 | 0.008 |

Higher jitter and shimmer push the model toward the Parkinson's class, so this rule probably biases the app toward the comparison class. These are synthetic signals, not patient voices.

## 2. All classifiers: validation performance

Nested cross-validation grouped by person, 25 people, 153 recordings, 10 repeats. Confusion counts are averages per repeat (TN / FP / FN / TP).

| Model | Accuracy | Balanced acc. (SD) | Sensitivity | Specificity | Precision | F1 | ROC-AUC | TN/FP/FN/TP |
|---|---|---|---|---|---|---|---|---|
| Majority class | 0.765 | 0.500 (0.000) | 1.000 | 0.000 | 0.765 | 0.867 | 0.500 | 0/36/0/117 |
| Current: logistic regression, C = 0.03 | 0.701 | 0.721 (0.021) | 0.684 | 0.758 | 0.902 | 0.778 | 0.732 | 27/9/37/80 |
| Logistic regression, tuned | 0.671 | 0.712 (0.023) | 0.635 | 0.789 | 0.908 | 0.747 | 0.751 | 28/8/43/74 |
| **SVM, linear (selected)** | 0.678 | **0.723** (0.019) | 0.638 | 0.808 | 0.915 | 0.752 | 0.737 | 29/7/42/75 |
| SVM, RBF | 0.677 | 0.728 (0.013) | 0.632 | 0.825 | 0.922 | 0.749 | 0.722 | 30/6/43/74 |
| Random forest | 0.675 | 0.685 (0.032) | 0.665 | 0.706 | 0.881 | 0.757 | 0.679 | 25/11/39/78 |
| Gradient boosting | 0.665 | 0.676 (0.047) | 0.655 | 0.697 | 0.878 | 0.749 | 0.643 | 25/11/40/77 |
| XGBoost | 0.664 | 0.684 (0.036) | 0.646 | 0.722 | 0.885 | 0.746 | 0.668 | 26/10/41/76 |
| K-nearest neighbors | 0.644 | 0.615 (0.059) | 0.671 | 0.558 | 0.833 | 0.743 | 0.630 | 20/16/39/79 |
| Small neural network | 0.599 | 0.491 (0.055) | 0.696 | 0.286 | 0.762 | 0.726 | 0.565 | 10/26/36/81 |

- **Majority baseline:** every model has lower plain accuracy than always answering "Parkinson's" (0.765). Balanced accuracy is the fair comparison.
- **SD** shows only variation between fold assignments. The real uncertainty from 25 people is much larger.
- **Selection:** SVM RBF scored highest; the linear SVM was within 0.01 and had the higher AUC, so the pre-set rule chose it.
- **Gain over current:** +0.002 (95% interval −0.026 to +0.034). Not an improvement.
- **Picking the best of eight families** is itself optimistic; doing the pick inside each fold gives 0.713.
- **Exploratory:** adding pitch features gave 0.697. No gain.

## 3. Locked test set (7 people, 42 recordings)

| Model | Accuracy | Balanced acc. | Sensitivity | Specificity | Precision | F1 | ROC-AUC | People correct |
|---|---|---|---|---|---|---|---|---|
| Current | 0.738 | 0.792 | 0.667 | 0.917 | 0.952 | 0.784 | 0.878 | 5 of 7 |
| Selected SVM | 0.643 | 0.725 | 0.533 | 0.917 | 0.941 | 0.681 | 0.847 | 4 of 7 |

Always answering "Parkinson's" would score 0.714 accuracy.

**This test set is not unbiased.** Earlier project versions had already reported results on it. An independent set of recordings is needed for a final estimate.

## 4. Fusion (simulated pairs, not matched participants)

Each recording is paired with a drawing from a **different person** with the same label. Validation voice scores are out-of-fold predictions for the 25 development people ([graph](figures/fusion-weight-validation.png)).

| | Current voice model | Selected SVM |
|---|---|---|
| Chosen voice weight | 0.25 | 0.25 |
| Validation accuracy: drawing only → fused | 96.23% → 96.52% | 96.23% → 96.39% |
| Validation gain, 95% interval (points) | +0.29 (−0.94 to +1.70) | +0.15 (−0.92 to +1.44) |
| Weight with near-copied drawings removed | 0.0 | 0.0 |
| Simulated test: voice / drawing / fused accuracy | 73.8 / 95.4 / 96.3% | 69.0 / 95.4 / 96.1% |
| Simulated test gain, 95% interval (points) | −0.34 to +2.83 | −0.48 to +2.56 |

Intervals resample people and drawings, not the thousands of repeated pairs.

**Does voice add complementary information?** This data cannot say. Because the two inputs come from different people, their errors are independent by construction. Real voice and drawing errors from one person may overlap.

**A correction made during the work:** the first run turned SVM scores into probabilities without class balancing. That made the fusion input label almost everyone Parkinson's and showed a weight of 0.40 with a +1.1 point gain. After the fix, the figure is 0.25 and +0.15. The first run is kept in `results/results_run1_unbalanced_calibration.json`. The fix was made after that run's test numbers had been seen.

## 5. Recommended next steps

1. **Keep the voice weight at 0.0.**
2. **Describe the voice score as unvalidated** wherever the app or the trifold shows it.
3. **Before more retraining, get better data:** app-style microphone recordings of at least 10 seconds, from age-matched people with and without Parkinson's.
4. **Drop NHR** (and the two duplicate features) in any later retraining.
5. **To prove fusion helps,** collect voice and drawing from the same people. This needs your fair's human-participant approval first.

## 6. Outside audio test (added 2026-12-07)

Rules were written before any voice measurement was computed: [PROTOCOL-EXTERNAL.md](PROTOCOL-EXTERNAL.md). Code: `external_eval.py`, `external_checks.py`. Numbers: `results/external_results.json`, `results/external_checks.json`. [Graph](figures/external-audio-roc.png).

**Data:** [Prior et al., figshare, 2023](https://doi.org/10.6084/m9.figshare.23849127): 81 telephone "ahh" recordings (40 Parkinson's, 41 comparison), 8 kHz. No license is listed. Each recording is treated as one person; the record does not state this. The related paper reports 50 + 50 people, so this is not exactly its study set.

### The current model, unchanged

| | All 81 | Aged 50+ (55 people) |
|---|---|---|
| ROC-AUC (0.5 = guessing) | 0.43 (95% interval 0.30–0.56) | 0.39 (0.22–0.57) |
| Balanced accuracy | 0.42 | 0.41 |
| Sensitivity | 0.55 | 0.54 |
| Specificity | 0.29 | 0.28 |

It did not carry over. The linear SVM candidate was no better (AUC 0.42). Scores match the app's own voice code exactly, labels match the source folders, and skipping the MP3 step changes nothing (0.43).

**One difference from the live app:** the app rejects recordings shorter than 9.5 seconds, and these are 1.5–7.2 seconds. This test ran the model's processing steps without that length check.

### Window rules

| Rule | Current model, AUC | Retrained on this audio, development AUC |
|---|---|---|
| Steadiest 0.2 s (app today) | 0.43 | 0.57 |
| Middle 1 s | 0.49 | 0.49 |
| Middle 80% | 0.48 | 0.53 |

- Longer windows did not help. With them, the current model called every comparison recording Parkinson's (specificity 0).
- So although the 0.2 s window does lower the irregularity measurements (section 1), **changing it is not a fix**.
- Retrained on 54 recordings and scored once on 27 held out: AUC 0.57 (0.33–0.78). Not distinguishable from guessing.

### Age
Age and sex alone, with no voice at all, scored AUC **0.85** (0.73 among those 50+). Any voice model reporting high accuracy on this set would need to show it is not just detecting age.

### What this does and does not show
- In the training data, single measurements separate the groups with AUC 0.74–0.83. Here they give 0.35–0.52 (exploratory).
- Possible reasons: telephone audio, a different measuring program, different people, or patterns specific to the 31-person training set. **This test cannot tell which.**
- It does not show that voice is useless for Parkinson's research. It shows this model's earlier results should not be assumed to apply to new recordings.

### Handling the files
They are in `external-data/` inside this folder (which OneDrive syncs). They are excluded from Vercel, Docker and Git. Do not add them to partner packages or the submission.

## Reproduce

```powershell
.\.venv\Scripts\python.exe experiments\voice-retraining\run_notebook.py
```

Seeds are fixed at 42 (repeats 42–51). Search space: `results/search_space.json`. Added packages: xgboost 3.4.1, nbformat, nbclient, ipykernel. The candidate model is saved in `models/voice_candidate.joblib` inside this folder and is not used by the app.

## Figures for the trifold
`figures/` (PNG and SVG): voice-model-comparison, validation-confusion-matrices, test-confusion-matrices, fusion-weight-validation, window-selection-effect, learning-curve, feature-correlation.
