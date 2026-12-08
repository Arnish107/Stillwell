# Model artifacts (v3.0.0, notebook 8)

| File | What it is |
|---|---|
| `voice_logreg.joblib` | the trained logistic regression (13 inputs, C = 0.03, balanced class weights) |
| `voice_scaler.joblib` | the `StandardScaler` fitted on the voice training split only |
| `voice_feature_columns.json` | the authoritative order of the 13 features (`FEATURE_COLS`) |
| `wave_model.keras` | the trained MobileNetV2 drawing classifier (9 MB) |
| `preprocessing_config.json` | the preprocessing the pipeline applies (log transform, 0.2 s window search, image resize/scaling) |
| `fusion_config.json` | the fusion weight, **selected on validation data by notebook 8's grid search** (21 voice weights, 0 to 1): currently voice 0.0, drawing 1.0 (ties at 0.0, 0.05, 0.1; the first is kept), so the voice modality is excluded from the combined output. The file also holds the whole validation table and how the weight was chosen |
| `model_metadata.json` | splits, class counts, cross-validation, test metrics, simulated fusion evaluation, leakage review, SHA-256 hashes, library versions |

Produced once by `training/train_fusion.py`; loaded at start-up, never retrained. The version 1 artifacts (22-feature neural network, previous wave model) are preserved in `backups/v1/models/` and are deliberately not in this folder; the loader refuses to start without the files above.
