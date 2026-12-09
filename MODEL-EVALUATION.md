# Model evaluation

Generated from `models/model_metadata.json` (model `stillwell-fusion` v3.0.0, trained 2026-12-07T03:02:38+00:00), `reports/evaluation_extras.json` and `reports/timing_*.json` by `training/make_evaluation_md.py`. Every figure below was calculated by the project's own code; none is typed in or copied from the notebook's printout. Where the notebook's recorded numbers are quoted, they are labelled as such.

**Read this first.** Voice and drawing models were trained on *different people*. Their results were combined only by *simulated pairing*. Nothing here is a clinical validation. Sensitivity and specificity are measured against the datasets' own labels (a Parkinson's diagnosis in the voice study; the drawing study's patient and control groups).

## 1. Data and splits

### Voice (Oxford/UCI Parkinson's voice dataset)

- Total recordings: **195**; unique participants: **32** (8 healthy, 24 with Parkinson's). Recordings: 48 healthy, 147 Parkinson's.
- Split by **participant** within each class (about 70% / 10% / 20%); no person appears in two splits (asserted in the code).

| Split | Recordings | Participants | Healthy / Parkinson's recordings | Healthy / Parkinson's participants |
|---|---|---|---|---|
| train | 135 (69%) | 22 (69%) | 30 / 105 | 5 / 17 |
| val | 18 (9%) | 3 (9%) | 6 / 12 | 1 / 2 |
| test | 42 (22%) | 7 (22%) | 12 / 30 | 2 / 5 |

### Drawings (Kaggle `cornelioac/parkinson-yolo-dataset`, wave class only)

- Total wave images: **1734** (888 healthy, 846 Parkinson's). The dataset has **no participant identifiers**, so the split is by image (about 80% / 10% / 10%).

| Split | Images | Healthy / Parkinson's |
|---|---|---|
| train | 1387 | 710 / 677 |
| val | 173 | 89 / 84 |
| test | 174 | 89 / 85 |

## 2. Independent test sets (each model on its own held-out data)

| Model / test set | n | Accuracy (95% Wilson CI) | Sensitivity | Specificity | Precision | F1 | Balanced accuracy | Confusion tn / fp / fn / tp |
|---|---|---|---|---|---|---|---|---|
| Voice (logistic regression), 7 people | 42 | 73.8% (58.9%-84.7%) | 66.7% | 91.7% | 95.2% | 78.4% | 79.2% | 11 / 1 / 10 / 20 |
| Drawing (MobileNetV2) | 174 | 94.8% (90.5%-97.3%) | 96.5% | 93.3% | 93.2% | 94.8% | 94.9% | 83 / 6 / 3 / 82 |

Majority-class baselines (always answer the bigger class): voice 71.4%, drawing 51.1%. **The voice test set is only 7 people (42 recordings);** one person can move the accuracy by about 14 percentage points.

**Voice accuracy is about the same as the always-'Parkinson's' baseline.** On the voice test set the model's accuracy (73.8%) is 1 recording above the baseline (71.4%). Across all 32 people, always answering 'Parkinson's' would score 75.4%, which is higher than the model's 70.6% leave-people-out accuracy. What the voice model does show is a balanced accuracy of 71.6% (leave-people-out) and 79.2% (test), where 50% is chance, and a high specificity on the test set (91.7%, only 12 healthy recordings from 2 people). Accuracy alone overstates it, because the dataset is three-quarters Parkinson's.

Voice, leave-people-out cross-validation over **all 32 people** (5 repeats, scaler fitted inside each fold, so less noisy than the 7-person test): accuracy 70.6% (sd 0.9), sensitivity 69.5% (sd 0.5), specificity 73.8% (sd 2.5), precision 89.0% (sd 1.0), f1 78.1% (sd 0.7), balanced accuracy 71.6% (sd 1.5).

## 3. Simulated multimodal test (paired test set)

> **SIMULATED, not real paired data.** SIMULATED pairing: each test recording is paired with a random test drawing of the SAME class, 200 rounds. Voice and drawing come from different people.
>
> The pairs are not independent: they reuse the same recordings and drawings many times. They are NOT 200x more participants or trials. The independent sample sizes are the unique counts above.

- Unique voice recordings: **42** (from **7** people). Unique drawings: **174**. Pairs generated: **8,400** (200 random same-class pairings per recording). These pairs are **not** independent and are **not** 8,400 participants or trials.

| Model / test set | n | Accuracy (95% Wilson CI) | Sensitivity | Specificity | Precision | F1 | Balanced accuracy | Confusion tn / fp / fn / tp |
|---|---|---|---|---|---|---|---|---|
| Voice alone (paired test) | 8400 | 73.8% (72.9%-74.7%) | 66.7% | 91.7% | 95.2% | 78.4% | 79.2% | 2200 / 200 / 2000 / 4000 |
| Drawing alone (paired test) | 8400 | 95.6% (95.1%-96.0%) | 96.5% | 93.2% | 97.2% | 96.9% | 94.8% | 2236 / 164 / 208 / 5792 |
| **Fused (0% voice / 100% drawing)** (paired test) | 8400 | 95.6% (95.1%-96.0%) | 96.5% | 93.2% | 97.2% | 96.9% | 94.8% | 2236 / 164 / 208 / 5792 |

**Fused minus the better single model, on the paired test set: +0.00 percentage points** (better single model: drawing, 95.6%). This difference was not tested for statistical significance, and with 42 unique recordings it should not be read as evidence that fusion helps. For comparison, notebook 8's own recorded run printed voice 73.81%, drawing 95.51%, fused 95.51%, +0.00 points (its saved validation-selected voice weight was 0.0).

Do not compare the paired-test figures with Section 2 as if they were the same experiment. In the paired test every voice recording is repeated 200 times and each repeat is matched with a drawing drawn at random (with replacement) from the same class, so some drawings are used many times and others never. That is why the drawing model scores 95.6% here but 94.8% on its own independent test set, and why the confidence intervals above, which assume independent samples, are far too narrow.

## 4. Fusion weights

- Weights used: **voice 0.0**, **drawing 1.0** (`fused = 0.0 * P_voice + 1.0 * P_drawing`). Saved in `models/fusion_config.json` and loaded at startup; nothing is hard-coded in the app.
- How chosen: notebook 8 grid search: 21 voice weights from 0 to 1 in steps of 0.05, scored by accuracy on the 3600 SIMULATED validation pairs (18 recordings from 3 people, 200 random same-class pairings each); the first weight with the highest accuracy is kept. This is notebook 8's own procedure, reproduced exactly (`training/train_fusion.py`); it was **not** adjusted by hand.
- Validation accuracy by voice weight (the table the selection used): 0.00: 96.2%, 0.05: 96.2%, 0.10: 96.2%, 0.15: 95.9%, 0.20: 95.8%, 0.25: 95.6%, 0.30: 95.0%, 0.35: 94.1%, 0.40: 93.3%, 0.45: 92.8%, 0.50: 91.4%, 0.55: 89.5%, 0.60: 87.4%, 0.65: 84.3%, 0.70: 74.1%, 0.75: 59.6%, 0.80: 54.9%, 0.85: 49.8%, 0.90: 41.2%, 0.95: 33.3%, 1.00: 33.3%.
- **Tie:** weights [0.0, 0.05, 0.1] give the same validation accuracy; the first (lowest voice weight) is kept, as in the notebook. The plateau shows that, on these 18 validation recordings from 3 people, adding voice never helped and the choice is a weak estimate.
- **Consequence:** the voice modality is **excluded** from the combined output (`modality_excluded: voice`). The app still shows the voice result on its own and says plainly that it did not change the combined result.
- Accuracy on the paired TEST set by voice weight (shown for transparency only and **not used to select anything**): 0.00: 95.6%, 0.10: 95.9%, 0.20: 96.2%, 0.30: 96.5%, 0.40: 96.6%, 0.50: 96.8%, 0.60: 96.5%, 0.70: 94.1%, 0.80: 86.8%, 0.90: 79.6%, 1.00: 73.8%. The test set would have preferred a voice weight near 0.5 (96.8%), but test data must not be used to choose the weight, so the saved validation-selected 0.0 is kept and reported as is.

## 5. Cross-validation (voice regularisation strength)

Stratified group k-fold (4 folds, grouped by person) on the training people only, scored by balanced accuracy.

| C | Notebook method (scaler fitted on all training rows first) | Corrected (scaler fitted inside each fold) |
|---|---|---|
| 0.01 | 0.751 | 0.756 |
| 0.03 | 0.750 | 0.755 |
| 0.1 | 0.714 | 0.714 |
| 0.3 | 0.678 | 0.678 |
| 1 | 0.627 | 0.632 |
| 3 | 0.555 | 0.529 |

Selected by cross-validation in this environment: notebook method **0.01**, corrected method **0.01**. **Deployed: C = 0.03.**

**Why C = 0.03.** The notebook's recorded run printed C = 0.03, voice test accuracy 0.738 and balanced accuracy 0.792. Run unmodified in this environment, the notebook's own cells select C = 0.01 (accuracy 0.714), because the installed scikit-learn assigns cross-validation folds differently. The two values are almost tied in cross-validation (0.7550 against 0.7558). At the project owner's decision the deployed model uses C = 0.03, which reproduces the notebook's recorded figures exactly: **accuracy 73.8%, balanced accuracy 79.2%**. The cross-validation winner (C = 0.01) scores 71.4% / 77.5% on the same test set. The difference is 1 recording out of 42, so it should not be read as one setting being better.

## 6. Preprocessing leakage review

- **Found:** The notebook fitted StandardScaler on the whole training split before cross-validating, so held-out CV folds influenced the scaling they were judged under.
- **Corrected:** C is now selected with a Pipeline whose scaler is fitted inside each fold. The log transform is stateless. The final scaler is still fitted on the full training split.
- **Effect:** CV-selected C unchanged (0.01 with either method in this environment); CV scores differ by at most 0.026. The leak was small here, but the corrected form is the correct procedure.
- The logarithm applied to features is stateless (no parameters are learned from data), so it cannot leak.
- Image preprocessing (resize, MobileNetV2 scaling) has no fitted parameters.
- The wave model's early stopping uses the validation split only; the test split is used once.

## 7. Drawing model: extra checks

- **By ink colour (test images):** blue ink n = 89, accuracy 97.8%; gray pencil n = 85, accuracy 91.8%. Share of blue-ink pictures in the dataset: healthy 45.5%, Parkinson's 47.3%, so ink colour is spread almost evenly across the classes.
- **Colour-only baseline:** a classifier that sees only four colour/brightness numbers (no shape) reaches 59.5% (chance 50.0%). Colour carries a little signal, far less than the image model uses.
- **Blue-on-white shift:** about half of the training drawings are blue ink on a bluish-tinted background; none is blue on pure white. Neutralising the paper of the 89 blue test images to white changed 3.4% of predictions (accuracy 97.8% to 96.6%). This is an approximation, not a test with real photographs of blue pencil on white paper.
- **Page margins (why the app trims blank paper):** the same 174 test pictures were placed on simulated A4 pages. Accuracy as trained: 94.8%.

| Simulated page | Whole page squashed to 224x224 | Trimmed to the drawing first |
|---|---|---|
| own paper tone drawing 40pct of width | 51.1% | 93.1% |
| own paper tone drawing 60pct of width | 64.9% | 92.5% |
| white page drawing 40pct of width | 55.8% | 89.1% |
| white page drawing 60pct of width | 63.8% | 89.1% |

- **Near-duplicate audit:** 28.2% of the test drawings have a near-identical training image (pixel distance < 0.005; different drawings are typically 0.014-0.042 apart). Accuracy on the 67 test drawings with no near twin: 92.5%; on the 49 with one: 98.0%.

## 8. Application timing against the 30-second target

| Where measured | Trials | Mean total request (s) | Min (s) | Max (s) | Trials under 30 s |
|---|---|---|---|---|---|
| Local server (Windows 11, Python 3.14, TF 2.22) | 10 | 2.67 | 2.25 | 3.00 | 10 of 10 |
| Docker container stillwell:v3 (Linux, python 3.12, TF 2.20) | 10 | 3.01 | 2.46 | 3.43 | 10 of 10 |
| Vercel protected preview (container runtime) | 10 | 6.60 | 5.57 | 7.72 | 10 of 10 |

Each trial sent a synthetic 10-second recording and a drawing (PNG, PDF and JPEG in rotation) in one request, after one uncounted warm-up. Time includes upload and the server's whole analysis, not the 10 s of recording or the countdown. Per-stage figures (audio conversion, voice features, voice inference, image conversion, drawing inference, fusion) and cold starts are in `reports/performance/PROCESSING-TIMES.md`. Synthetic recordings exercise the pipeline; they say nothing about accuracy.

The notebook's own `best_window` search took about 10.9 s on a 10-second recording on the development machine; the production version selects the identical window about four times faster (tests prove the chosen window is identical).

## 9. Remaining limitations and data-leakage concerns

- Voice and drawing come from different people; fusion was evaluated by random same-class pairing, not on paired measurements from the same individuals.
- Voice test set: 7 people. Estimates are very uncertain.
- best_window() keeps the window with the lowest jitter and shimmer, which can suppress irregularity the project is trying to measure.
- The analysed clip is 0.2 s long; training measurements came from MDVP over longer recordings.
- Wave dataset has no person ids; near-identical drawings appear in both train and test.
- The fusion weight was chosen on simulated validation pairs built from only 3 validation people / 18 recordings, so it is a weak estimate (plateau of tied weights: [0.0, 0.05, 0.1]).
- Research prototype; not a diagnostic device.
- Voice: the 7-person test set cannot support fine comparisons; the unusual-measurement (|z| > 3) warning shows when a recording differs from the training recordings.
- Voice: UCI recordings have 6-7 per person; people are kept together, but demographic and recording-condition confounds between the two diagnosis groups were not examined.
- Drawing: no participant ids, so the same person's drawings can sit on both sides of the split; near-identical images exist across splits (Section 7).
- Fusion: the pairing evaluation reuses each test item many times; the fusion weight was selected on 3,600 simulated validation pairs built from only 18 recordings of 3 people (notebook 8's own procedure), so it is a weak estimate.
- Blue-on-white photographs taken on phones were not part of any test.
- No clinical validation; not a medical device.
