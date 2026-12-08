# Model card: Stillwell fusion models (v3.0.0, notebook 8)

**Intended use:** research and education (science-fair demonstration, approved test users). **Not** for diagnosis, screening of the public, treatment decisions, or any clinical use. No clinical validation, regulatory review or medical endorsement exists.

**Source of truth:** the supplied notebook `parkinson-s-fusion (7).ipynb` (kept unmodified in `reference/`). All figures below are calculated by this project's code and are tabulated, with confidence intervals and confusion matrices, in [MODEL-EVALUATION.md](MODEL-EVALUATION.md), which is regenerated from the saved results. The previous model (22-feature neural network) is described in `backups/v1/MODEL-CARD.md` and is no longer used.

---

## 1. Voice model: logistic regression on 13 acoustic features

| | |
|---|---|
| Input | the whole recording as MP3. The notebook pipeline slides a **0.2 s** window (`CLIP_SECONDS`) in 0.01 s steps, keeps windows that are at least 95% voiced, and selects the one with the lowest `shimmer/0.02 + jitter/0.004`. Praat measures that window |
| Features (`FEATURE_COLS`, in this order) | MDVP:Jitter(%), MDVP:Jitter(Abs), MDVP:RAP, MDVP:PPQ, Jitter:DDP, MDVP:Shimmer, MDVP:Shimmer(dB), Shimmer:APQ3, Shimmer:APQ5, MDVP:APQ, Shimmer:DDA, NHR, HNR |
| Preprocessing | natural log (after clipping at 1e-8) of the first 12; HNR raw; then the saved `StandardScaler` (fitted on the training split only) |
| Model | `LogisticRegression(C=0.03, class_weight="balanced", max_iter=2000)` |
| C selection | 4-fold `StratifiedGroupKFold` grouped by person, balanced accuracy, scaler fitted **inside** each fold (corrected from the notebook, which fitted it on all training rows first). Cross-validation here scores C = 0.01 and C = 0.03 almost identically (0.7558 and 0.7550). **Deployed C = 0.03** by the project owner's decision: it is the value the notebook's recorded run selected and it reproduces that run's voice results exactly. The C = 0.01 model is preserved in `backups/v2-C0.01/` |
| Data | Oxford/UCI Parkinson's voice dataset: 195 recordings, 32 people (8 healthy, 24 Parkinson's) |
| Split | by person within each class, about 70/10/20: 135 / 18 / 42 recordings; 22 / 3 / 7 people |
| Out-of-distribution flag | any feature with \|z\| > 3 after scaling is listed to the user (`odd`) |

**Performance (see MODEL-EVALUATION.md):** on the 7-person test set accuracy is 73.8% (31 of 42), one recording above the always-"Parkinson's" baseline (71.4%); balanced accuracy is 79.2%, sensitivity 66.7%, specificity 91.7% (11 of 12 healthy recordings, from only 2 healthy people). Leave-people-out over all 32 people: accuracy 70.6% (always-"Parkinson's" would score 75.4%), balanced accuracy 71.6%. **In plain words: on this small, imbalanced dataset the voice model's accuracy is about the same as a trivial guess; it shows some ability to separate the groups (balanced accuracy above 50%) but not a reliable one.**

### Known limitations of the voice method
- **One 0.2-second window.** Jitter and shimmer from about 20 to 40 pitch periods are noisy. Training measurements came from clinical software on longer recordings. Equivalence of the two has not been shown.
- **Steadiest-window selection.** Choosing the window with the lowest jitter and shimmer can suppress some of the very irregularity the project is trying to measure. The method is used exactly as supplied; its clinical validity has not been tested.
- Consumer microphones, browser compression (Opus/AAC) and a second lossy MP3 stage differ from the training conditions.
- Only 7 test people; 2 healthy test people. Ages, sexes and recording sessions of the two groups were not examined.
- The previous version's finding that re-implemented nonlinear features fell outside the training range does not apply to this model (it uses only jitter, shimmer, NHR and HNR), but the `|z| > 3` check still fires when a recording is unusual.

## 2. Drawing model: MobileNetV2 transfer learning

| | |
|---|---|
| Input | RGB PNG. `tf.image.decode_image(channels=3)`, `tf.image.resize` to 224x224 (**once**, inside the notebook's `load()`), `mobilenet_v2.preprocess_input` |
| Model | MobileNetV2 (ImageNet weights, frozen), GlobalAveragePooling2D, Dropout 0.3, Dense(2, softmax); Adam, 25 epochs, batch 32, early stopping on validation loss (patience 10) |
| Data | Kaggle `cornelioac/parkinson-yolo-dataset`, folder `YOLODatasetFull/YOLODatasetFull`, classes 1 (healthy wave) and 3 (Parkinson's wave): 1,734 images (888 / 846). The mapping was verified against the dataset's own class names. The `_Augmented` copy is not used |
| Split | random by image, stratified, 80/10/10: 1,387 / 173 / 174 |
| Test (n = 174) | accuracy 94.8%, sensitivity 96.5%, specificity 93.3% |

**The dataset's wave task** is one continuous line sweeping back and forth across a square page in about 4 to 5 rounded passes (`reports/wave_dataset_samples.png`). About 46% of the pictures are blue ink on a bluish-tinted background and about 54% gray pencil; none is blue on pure white paper.

### Capture protocol and its effect
The app asks for blue colored pencil or crayon on plain white paper. Measured: accuracy is 97.8% on the 89 blue-ink test images and 91.8% on the 85 gray-pencil ones; neutralising the bluish tint of the blue test images to white changed 3.4% of predictions; a classifier given only colour numbers reaches 59.5%. These are approximations of the protocol, **not** tests on real photographs of blue pencil on white paper.

### Margin trimming
Training pictures are tight square crops. Squashing a whole A4 page to 224x224 cut accuracy to 51-65% in a simulation; trimming blank paper first gives 89-93%. The app therefore trims empty margin by default (optional, shown in the preview, only removes blank paper, never alters the line or its colour).

### Known limitations
- No person identifiers: the same drawer may be on both sides of the split. 28% of test drawings have a near-identical training image (accuracy 98.0% on those, 92.5% on the 67 without one).
- The model gives a confident answer for any line drawing, even one that is not a wave (no out-of-distribution check).
- Lighting, shadows, perspective, camera, pencil and paper effects were not tested with real phone photographs.

## 3. Weighted late fusion

`fused = w * P_voice + (1 - w) * P_drawing` with **w = 0.0** (read from `models/fusion_config.json`), applied to the voice model's probabilities and the drawing model's softmax outputs, only when both inputs were processed.

- **The weight is selected by notebook 8's own validation grid search** (21 voice weights from 0 to 1, accuracy on 3,600 simulated validation pairs built from 18 recordings of 3 people). The highest validation accuracy (96.25%) is shared by voice weights 0.0, 0.05 and 0.1; the first is kept, as in the notebook. **The voice modality is therefore excluded from the combined output**: the combined result equals the drawing result, and the app and documents say so. The weight rests on only 3 validation people, so it is a weak estimate. It was not adjusted by hand.
- The two models' outputs are not calibrated to each other (logistic-regression probabilities vs softmax scores), so any weighting is a weighting of scores, not of evidence.
- **Evaluation is simulated.** The datasets come from different people. Each test recording was paired with a random same-class test drawing, 200 rounds. That gives 8,400 pairs from only **42 unique recordings (7 people)** and **174 unique drawings**; the pairs are not independent and are not 8,400 participants. On this simulated test: voice 73.8%, drawing 95.6%, fused 95.6%, a difference of **+0.00 percentage points** over the better single model (notebook 8's own run printed +0.00). **The evaluation therefore does not show that fusion improves accuracy**, and the app makes no such claim.
- Not measured at all: how the combination behaves on paired measurements from the same person.

## 4. Preprocessing leakage review
Found: the notebook's scaler was fitted on all training rows before cross-validation. Corrected: the scaler is inside the CV pipeline. Effect: the selected C is unchanged in this environment (0.01) and CV scores differ by at most 0.026. The log transform and the image preprocessing have no fitted parameters.

## 5. Resource use
Local end-to-end analysis: median 2.7 s, max 3.1 s (both inputs, after a warm-up). In the Docker container: median 2.95 s, max 3.47 s, about 490 MiB at start and 757 MiB after a test run. The notebook's own window search takes about 11 s on a 10-second recording; the production version chooses the identical window about four times faster. Artifact sizes: wave model 9.2 MB; voice model, scaler and configs a few kilobytes.

## 6. Ethical and practical notes
Health-related recordings and drawings are processed in memory and a per-request temporary folder and deleted when the request ends; nothing is stored or used for training. Results never state a diagnosis, a stage or a probability of disease.
