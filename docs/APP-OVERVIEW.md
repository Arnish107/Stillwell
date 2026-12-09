# Stillwell: app overview

**Stillwell is an experimental, research-only web app that looks at two things a person can supply from a phone or laptop: a 10-second sustained "ahhh" and a photograph of a wave they drew with a blue pencil on white paper.** It reports each result separately and also a combined output. It is **not** a medical device, does not diagnose Parkinson's disease, and says so on every result.

## What the participant does

1. Reads the research notice and gives consent.
2. **Voice.** Allows the microphone, sees the instruction *"Take a comfortable breath before the countdown ends. Immediately begin saying 'ahhh' when recording starts and continue at a comfortable, steady pitch until recording stops."*, watches a 3-2-1 countdown, and the recording starts immediately at zero. A live waveform and progress bar show the recording, which **stops automatically after 10 seconds**. They can play it back and record again.
3. **Drawing.** Is told (prominently) to use **plain unlined white paper, a blue colored pencil or crayon, and a phone camera or scanner**, shown a reference wave and five instructions, then takes a photo, uploads an image, or uploads a PDF scan. A preview shows exactly what will be analysed; they can replace it.
4. Reviews and presses *Analyze*.
5. Sees **three outputs**: voice, drawing, and combined, plus what each input actually contributed to the combined output, warnings (for example unusual voice measurements), and disclaimers. They can retry or replace either input.

## What the server does (one request)

| Step | What happens |
|---|---|
| Validate | Real file type checked from the file's first bytes, size limits, no trust in file names. |
| Audio | FFmpeg decodes the recording (first audio stream only) and encodes **one MP3 of the whole recording**; nothing is trimmed. Duration, silence and clipping are checked. |
| Voice model | The notebook's own pipeline: find the steadiest 0.2-second voiced window, measure 13 jitter, shimmer and noise features with Praat, log-transform, standardise with the saved scaler, classify with the saved logistic regression. |
| Drawing | PDF/photo/PNG converted to a lossless RGB PNG (blue and white kept), blank-page check, optional trim of the paper margin, then the notebook's single 224×224 resize and the saved MobileNetV2 classifier. |
| Combine | `combined = w × voice + (1 − w) × drawing`, where **w is read from the saved file produced by notebook 8's validation search** (currently 0.0, so the voice does not change the combined output; the app says this plainly). |
| Clean up | The request's temporary folder is deleted whether the request succeeded or failed. Nothing is stored, and there is no database or outside storage. |

## Technology

React + TypeScript + Vite + Tailwind (browser); FastAPI (server); TensorFlow/Keras, scikit-learn, Praat-Parselmouth, FFmpeg, PyMuPDF; Docker (Debian 13, Python 3.12, TensorFlow 2.20); hosted as a **protected preview** on Vercel's container runtime. All of it is free software and a free plan.

## Where the models come from

Both models come from the supplied notebook `parkinson-s-fusion (8).ipynb`, which is treated as authoritative. The production code (`backend/fusion_core.py`) is a port of the notebook's functions; tests run the notebook's own functions side by side and require the same window choice, the same 13 features (to 1e-12) and the same outputs. The models were trained once by `training/train_fusion.py` and are only **loaded** at start-up; nothing is trained while someone uses the app.

## What it can and cannot claim

- The voice model's accuracy on its 7-person test set (73.8%) is about the same as always answering "Parkinson's" (71.4%). It separates the groups a little (balanced accuracy 79.2% on the test set, 71.6% leave-people-out) but not reliably.
- The drawing model scores 94.8% on its own test split, but 28% of its test drawings have a near-identical picture in the training set, and the training drawings are not blue-on-white. Accuracy on real blue-pencil photographs is **unknown**.
- Combining was only evaluated by pairing recordings and drawings from **different** people. On that simulated test it did **not** beat the drawing alone (+0.00 points).
- Nothing here has been tested on a real patient.

See `MODEL-EVALUATION.md` for the numbers and `APP-TRIALS.csv` for every test that was run.
