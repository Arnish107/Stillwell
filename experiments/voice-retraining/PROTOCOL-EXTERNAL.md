# External audio test: rules fixed before any voice measurement was computed

Written 2026-12-07. Data: figshare 10.6084/m9.figshare.23849127 (Prior et al., 2023), 81 telephone "ahh" recordings
(40 Parkinson's, 41 comparison), 8 kHz mono. No license is listed in the record.

Seen before writing this: labels, age, sex, sample rate, duration and peak level. Not seen: any jitter, shimmer, HNR or model score.

Known limits, noted in advance:
- Age differs strongly by group (mean 67 vs 48 years).
- Telephone audio at 8 kHz differs from both the training data and the app's microphone audio.
- Each recording is treated as one person.

## Test A: the deployed app as it is (primary result)
- All 81 recordings. Each is converted to 192 kb/s MP3 and passed through the app's own `load_recording`,
  `best_window` (0.2 s), `praat_features`, scaler and logistic regression. Nothing is retrained.
- Report: ROC-AUC (primary), balanced accuracy, sensitivity, specificity at the 0.5 threshold, rejected recordings,
  with 95% bootstrap intervals over recordings.
- The voice model "carries over" only if the lower end of the AUC interval is above 0.5.
- The linear SVM candidate from the earlier experiment is reported alongside for information.

## Age check (applies to every result)
- ROC-AUC of age and sex alone (logistic regression, same cross-validation).
- Every model result is repeated for participants aged 50 or older.

## Test B: window rules
Three rules, all measured with the app's `praat_features`:
1. `steadiest_0.2s` (the app today)
2. `middle_1s`: the central 1 second
3. `middle_80pct`: the central 80% of the recording

B1. The deployed model scored with each rule (no retraining), on all 81.

B2. Retraining on this audio. Split once, stratified by label, seed 42: 54 development and 27 held out.
For each rule, the same model recipe as deployed (log transform, standardize, logistic regression C = 0.03, balanced)
is scored on the development set by stratified 5-fold cross-validation repeated 20 times.
- The rule with the highest development ROC-AUC is selected.
- Only that rule, and the app's current rule for comparison, are then scored once on the 27 held out.
- A rule is called better only if the paired bootstrap 95% interval of the AUC difference excludes zero.

No other windows, models or settings will be tried and reported as confirmatory. Anything extra is labelled exploratory.
The deployed app, notebook 8 and `models/` are not changed.
