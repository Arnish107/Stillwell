# SCIENCE-FAIR folder

| Item | What it is |
|---|---|
| APP-OVERVIEW.md | What the app does and does not claim |
| DEPLOYMENT.md | Real deployment history and final status |
| APP-TRIALS.csv | Every recorded trial: expected vs observed, time, pass/fail |
| PROCESSING-TIMES.md / .csv | Per-stage timings, individual trials, min/mean/max, cold starts |
| PROBLEMS-AND-SOLUTIONS.md | Problems that actually occurred |
| MODEL-EVALUATION.md | Model numbers (simulated pairing vs real paired people is stated) |
| TRIFOLD-CONTENT.md | Formal paragraphs for the board |
| screenshots/ | 2x desktop and emulated-mobile screenshots (results pages labelled DEMONSTRATION; synthetic voice and drawing) |
| figures/ | Diagrams and data charts, PNG + SVG, white background |
| trial-data/ | Raw JSON from each trial run, synthetic fixtures, Trivy output, earlier trial-run screenshots |

Scripts that produced the data: `tests/trials/` (api_trials.py, browser_trials.mjs, cold_start.py, screenshots.mjs, build_outputs.py, make_diagrams.py).
