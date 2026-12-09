# Voice retraining protocol (written before any candidate model was run)

- **Data:** `data/parkinsons.data` (195 recordings, 32 name-based IDs). Same person split as notebook 8, seed 42.
- **Development set:** notebook training + validation people (25 people). The 3-person validation set alone is too small to choose a model.
- **Locked test set:** the notebook's 7 test people. Not used for any choice. It was already inspected in earlier versions, so it is not a clean holdout.
- **Validation:** nested cross-validation grouped by person. Outer: StratifiedGroupKFold(5), 10 repeats (seeds 42-51). Inner: StratifiedGroupKFold(4). Scaling and feature selection are fitted inside each training fold. Same folds for every model.
- **Metrics:** computed on pooled out-of-fold predictions for each repeat; mean and SD over repeats.
- **Selection rule:** highest mean validation balanced accuracy. If two are within 0.01, the higher ROC-AUC wins.
- **"Genuine improvement" rule:** the 95% interval (bootstrap over people) of the balanced-accuracy difference from the current model must lie above zero.
- **Features:** only subsets of the 13 the app already extracts. F0 features are an exploratory side analysis and cannot be selected.
- **Test use:** evaluated once, for the selected model and the current model only.
- **Fusion rule:** unchanged from notebook 8 (21 weights, highest validation accuracy, first maximum kept). Validation voice scores are out-of-fold development predictions.
